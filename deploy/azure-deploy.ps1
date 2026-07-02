<#
.SYNOPSIS
    FamilyCopilot 一键部署到 Azure 的脚本。

.DESCRIPTION
    自动创建并配置以下 Azure 资源，并部署前后端容器：
      - 资源组
      - 容器镜像仓库 (ACR) + 构建前后端镜像
      - PostgreSQL Flexible Server + 业务数据库
      - Azure Cache for Redis
      - Container Apps 环境 + 后端 + 前端

    脚本是幂等的：重复运行会复用已存在的资源（依赖 az CLI 的 create 行为），
    出错即停止 (ErrorActionPreference = Stop)。

.PREREQUISITES
    - 已安装 Azure CLI 并执行 `az login`
    - 已选择目标订阅 `az account set --subscription <id>`
    - 已安装 containerapp 扩展（脚本会自动尝试安装）

.EXAMPLE
    ./deploy/azure-deploy.ps1 -PgAdminPassword (Read-Host -AsSecureString "Postgres 密码")

.NOTES
    生产环境请将 -EntraDevBypass 设为 $false 并提供 Entra 参数。
#>

[CmdletBinding()]
param(
    [string] $ResourceGroup = "familycopilot-rg",
    [string] $Location = "eastasia",
    [string] $AcrName = "familycopilotacr",
    [string] $PgServer = "familycopilot-pg",
    [string] $PgAdmin = "fcadmin",
    [Parameter(Mandatory = $true)]
    [securestring] $PgAdminPassword,
    [string] $PgDatabase = "familycopilot",
    [string] $RedisName = "familycopilot-redis",
    [string] $ContainerEnv = "familycopilot-env",
    [string] $BackendApp = "familycopilot-backend",
    [string] $FrontendApp = "familycopilot-frontend",

    # 安全/认证
    [string] $JwtSecret = "",
    [bool]   $EntraDevBypass = $true,
    [string] $EntraOpenIdConfigUrl = "",
    [string] $EntraClientId = "",
    [string] $EntraTenantId = "",

    # AI（可选）
    [string] $AzureOpenAiEndpoint = "",
    [string] $AzureOpenAiApiKey = "",
    [string] $AzureOpenAiDeployment = "",

    # 路径
    [string] $BackendPath = "$PSScriptRoot/../backend",
    [string] $FrontendPath = "$PSScriptRoot/../frontend"
)

$ErrorActionPreference = "Stop"

function Write-Step([string] $message) {
    Write-Host "`n=== $message ===" -ForegroundColor Cyan
}

function ConvertFrom-SecureStringPlain([securestring] $secure) {
    $bstr = [Runtime.InteropServices.Marshal]::SecureStringToBSTR($secure)
    try {
        return [Runtime.InteropServices.Marshal]::PtrToStringBSTR($bstr)
    }
    finally {
        [Runtime.InteropServices.Marshal]::ZeroFreeBSTR($bstr)
    }
}

# ---------------------------------------------------------------------------
# 0. 前置检查
# ---------------------------------------------------------------------------
Write-Step "检查 Azure CLI 登录状态"
$account = az account show 2>$null | ConvertFrom-Json
if (-not $account) {
    throw "未登录 Azure CLI，请先运行 'az login' 并选择订阅。"
}
Write-Host "当前订阅: $($account.name) ($($account.id))"

Write-Step "确保 containerapp 扩展已安装"
az extension add --name containerapp --upgrade --only-show-errors 2>$null

Write-Step "注册所需的资源提供程序 (首次在新订阅上可能耗时数分钟)"
$providers = @(
    "Microsoft.App",
    "Microsoft.OperationalInsights",
    "Microsoft.ContainerRegistry",
    "Microsoft.DBforPostgreSQL"
)
foreach ($ns in $providers) {
    az provider register --namespace $ns --wait
    Write-Host "已注册: $ns"
}

$pgPwdPlain = ConvertFrom-SecureStringPlain $PgAdminPassword
if ([string]::IsNullOrWhiteSpace($JwtSecret)) {
    $JwtSecret = [Convert]::ToBase64String([System.Security.Cryptography.RandomNumberGenerator]::GetBytes(36))
    Write-Host "未提供 JWT 密钥，已自动生成一个随机值。"
}

# ---------------------------------------------------------------------------
# 1. 资源组
# ---------------------------------------------------------------------------
Write-Step "创建资源组 $ResourceGroup"
az group create --name $ResourceGroup --location $Location --only-show-errors | Out-Null

# ---------------------------------------------------------------------------
# 2. 容器镜像仓库 + 构建镜像
# ---------------------------------------------------------------------------
Write-Step "创建容器镜像仓库 (ACR) $AcrName"
az acr create --resource-group $ResourceGroup --name $AcrName --sku Basic --admin-enabled true --only-show-errors | Out-Null

Write-Step "在云端构建后端镜像"
az acr build --registry $AcrName --image "familycopilot-backend:latest" $BackendPath

Write-Step "在云端构建前端镜像"
az acr build --registry $AcrName --image "familycopilot-frontend:latest" $FrontendPath

$acrServer = "$AcrName.azurecr.io"
$acrPwd = az acr credential show --name $AcrName --query "passwords[0].value" -o tsv

# ---------------------------------------------------------------------------
# 3. PostgreSQL
# ---------------------------------------------------------------------------
Write-Step "创建 PostgreSQL Flexible Server $PgServer"
$pgExists = az postgres flexible-server show --resource-group $ResourceGroup --name $PgServer 2>$null
if (-not $pgExists) {
    az postgres flexible-server create `
        --resource-group $ResourceGroup `
        --name $PgServer `
        --location $Location `
        --admin-user $PgAdmin `
        --admin-password $pgPwdPlain `
        --sku-name Standard_B1ms `
        --tier Burstable `
        --version 16 `
        --storage-size 32 `
        --public-access 0.0.0.0 `
        --yes --only-show-errors | Out-Null
}

Write-Step "创建业务数据库 $PgDatabase"
az postgres flexible-server db create `
    --resource-group $ResourceGroup `
    --server-name $PgServer `
    --database-name $PgDatabase --only-show-errors | Out-Null

$databaseUrl = "postgresql+psycopg://$PgAdmin`:$pgPwdPlain@$PgServer.postgres.database.azure.com:5432/$PgDatabase`?sslmode=require"

# ---------------------------------------------------------------------------
# 4. Container Apps 环境（Redis 容器需要先有环境）
# ---------------------------------------------------------------------------
Write-Step "创建 Container Apps 环境 $ContainerEnv"
$envExists = az containerapp env show --resource-group $ResourceGroup --name $ContainerEnv 2>$null
if (-not $envExists) {
    az containerapp env create `
        --resource-group $ResourceGroup `
        --name $ContainerEnv `
        --location $Location --only-show-errors | Out-Null
}

# ---------------------------------------------------------------------------
# 5. Redis（作为 Container Apps 内部 TCP 服务运行）
#    说明：经典版 Azure Cache for Redis 已停止新建，这里改用容器方式部署，
#    成本更低，且与本地 docker-compose 行为一致。如需托管高可用，可改用
#    Azure Managed Redis (Microsoft.Cache/redisEnterprise)。
# ---------------------------------------------------------------------------
Write-Step "部署 Redis 容器 $RedisName (Container Apps 内部服务)"
$redisExists = az containerapp show --resource-group $ResourceGroup --name $RedisName 2>$null
if (-not $redisExists) {
    az containerapp create `
        --resource-group $ResourceGroup `
        --name $RedisName `
        --environment $ContainerEnv `
        --image "redis:7-alpine" `
        --ingress internal `
        --transport tcp `
        --target-port 6379 `
        --exposed-port 6379 `
        --min-replicas 1 `
        --max-replicas 1 --only-show-errors | Out-Null
}
$redisFqdn = az containerapp show --resource-group $ResourceGroup --name $RedisName --query "properties.configuration.ingress.fqdn" -o tsv
$redisUrl = "redis://$redisFqdn`:6379/0"

# ---------------------------------------------------------------------------
# 6. 后端容器应用
# ---------------------------------------------------------------------------
Write-Step "部署后端容器应用 $BackendApp"
$backendExists = az containerapp show --resource-group $ResourceGroup --name $BackendApp 2>$null
$backendEnvVars = @(
    "APP_ENV=prod",
    "DATABASE_URL=$databaseUrl",
    "REDIS_URL=$redisUrl",
    "REDIS_ENABLED=true",
    "JWT_SECRET=$JwtSecret",
    "ENTRA_DEV_BYPASS=$($EntraDevBypass.ToString().ToLower())",
    "ENTRA_OPENID_CONFIG_URL=$EntraOpenIdConfigUrl",
    "ENTRA_CLIENT_ID=$EntraClientId",
    "ENTRA_TENANT_ID=$EntraTenantId",
    "AZURE_OPENAI_ENDPOINT=$AzureOpenAiEndpoint",
    "AZURE_OPENAI_API_KEY=$AzureOpenAiApiKey",
    "AZURE_OPENAI_DEPLOYMENT=$AzureOpenAiDeployment"
)

if (-not $backendExists) {
    az containerapp create `
        --resource-group $ResourceGroup `
        --name $BackendApp `
        --environment $ContainerEnv `
        --image "$acrServer/familycopilot-backend:latest" `
        --registry-server $acrServer `
        --registry-username $AcrName `
        --registry-password $acrPwd `
        --target-port 8000 `
        --ingress external `
        --min-replicas 1 `
        --max-replicas 3 `
        --env-vars $backendEnvVars --only-show-errors | Out-Null
}
else {
    az containerapp update `
        --resource-group $ResourceGroup `
        --name $BackendApp `
        --image "$acrServer/familycopilot-backend:latest" `
        --set-env-vars $backendEnvVars --only-show-errors | Out-Null
}

$backendFqdn = az containerapp show --resource-group $ResourceGroup --name $BackendApp --query "properties.configuration.ingress.fqdn" -o tsv
Write-Host "后端地址: https://$backendFqdn"

# ---------------------------------------------------------------------------
# 7. 前端容器应用
# ---------------------------------------------------------------------------
Write-Step "部署前端容器应用 $FrontendApp"
# 前端 Nginx 通过 BACKEND_URL/BACKEND_HOST 注入后端地址（envsubst 渲染模板），
# 避免把本地 docker-compose 的服务名写死，从而在 Azure 上也能正确反代 /api。
$frontendEnvVars = @(
    "BACKEND_URL=https://$backendFqdn",
    "BACKEND_HOST=$backendFqdn"
)
$frontendExists = az containerapp show --resource-group $ResourceGroup --name $FrontendApp 2>$null
if (-not $frontendExists) {
    az containerapp create `
        --resource-group $ResourceGroup `
        --name $FrontendApp `
        --environment $ContainerEnv `
        --image "$acrServer/familycopilot-frontend:latest" `
        --registry-server $acrServer `
        --registry-username $AcrName `
        --registry-password $acrPwd `
        --target-port 80 `
        --ingress external `
        --min-replicas 1 `
        --max-replicas 2 `
        --env-vars $frontendEnvVars --only-show-errors | Out-Null
}
else {
    az containerapp update `
        --resource-group $ResourceGroup `
        --name $FrontendApp `
        --image "$acrServer/familycopilot-frontend:latest" `
        --set-env-vars $frontendEnvVars --only-show-errors | Out-Null
}

$frontendFqdn = az containerapp show --resource-group $ResourceGroup --name $FrontendApp --query "properties.configuration.ingress.fqdn" -o tsv

# 用真实前端域名回填后端 CORS
az containerapp update `
    --resource-group $ResourceGroup `
    --name $BackendApp `
    --set-env-vars "CORS_ALLOW_ORIGINS=https://$frontendFqdn,https://$backendFqdn" --only-show-errors | Out-Null

# ---------------------------------------------------------------------------
# 完成
# ---------------------------------------------------------------------------
Write-Step "部署完成"
Write-Host "前端地址 : https://$frontendFqdn" -ForegroundColor Green
Write-Host "后端地址 : https://$backendFqdn" -ForegroundColor Green
Write-Host "API 文档 : https://$backendFqdn/docs" -ForegroundColor Green
Write-Host ""
Write-Host "说明:" -ForegroundColor Yellow
Write-Host "1. 前端已通过 BACKEND_URL/BACKEND_HOST 自动指向后端，无需手动修改 Nginx。" -ForegroundColor Yellow
Write-Host "2. 生产环境请使用 -EntraDevBypass `$false 并提供 Entra 参数。" -ForegroundColor Yellow
