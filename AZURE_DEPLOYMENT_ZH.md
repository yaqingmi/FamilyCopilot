# FamilyCopilot Azure 部署文档

本文档介绍如何将 FamilyCopilot（React 前端 + FastAPI 后端 + PostgreSQL + Redis）部署到 Azure。
推荐采用容器化部署（Azure Container Apps），并使用 Azure 托管数据库与缓存。

---

## 1. 部署架构总览

```
用户浏览器
   │
   ▼
Azure Front Door / Static Web Apps（前端，React 静态资源）
   │  /api 反向代理
   ▼
Azure Container Apps（后端 FastAPI 容器）
   │
   ├── Azure Database for PostgreSQL（业务数据）
   ├── Redis（在 Container Apps 中以容器运行：限流 + 刷新令牌黑名单）
   ├── Azure OpenAI（AI 助手，可选）
   └── Microsoft Entra External ID（身份认证）

机密统一存放在 Azure Key Vault
日志与监控：Application Insights + Azure Monitor
```

认证链路：React → Microsoft Entra External ID → FastAPI → JWT。

---

## 2. 前置条件

- 一个 Azure 订阅（具备资源创建权限）。
- 本地安装 Azure CLI：`az version` 可用。
- 本地安装 Docker（用于构建并推送镜像）。
- 已能在本地通过 `docker compose up` 正常运行项目。

登录并选择订阅：

```powershell
az login
az account set --subscription "<你的订阅ID>"
```

---

## 3. 基础变量（按需修改）

以下变量贯穿全文，建议先在 PowerShell 中设置：

```powershell
$RG       = "familycopilot-rg"
$LOC      = "eastasia"
$ACR      = "familycopilotacr"           # 全局唯一，仅小写字母和数字
$PG       = "familycopilot-pg"           # 全局唯一
$PGADMIN  = "fcadmin"
$PGPWD    = "<设置一个强密码>"
$REDIS    = "familycopilot-redis"        # 全局唯一
$ENV      = "familycopilot-env"          # Container Apps 环境名
$KV       = "familycopilot-kv"           # 全局唯一
```

创建资源组：

```powershell
az group create --name $RG --location $LOC
```

---

## 4. 创建容器镜像仓库（ACR）

```powershell
az acr create --resource-group $RG --name $ACR --sku Basic --admin-enabled true
az acr login --name $ACR
```

构建并推送后端镜像：

```powershell
cd q:\private\FamilyCopilot\backend
az acr build --registry $ACR --image familycopilot-backend:latest .
```

构建并推送前端镜像：

```powershell
cd q:\private\FamilyCopilot\frontend
az acr build --registry $ACR --image familycopilot-frontend:latest .
```

> 说明：`az acr build` 在云端构建，无需本地 Docker 推送，速度更稳定。

---

## 5. 创建 PostgreSQL 数据库

```powershell
az postgres flexible-server create `
  --resource-group $RG `
  --name $PG `
  --location $LOC `
  --admin-user $PGADMIN `
  --admin-password $PGPWD `
  --sku-name Standard_B1ms `
  --tier Burstable `
  --version 16 `
  --storage-size 32 `
  --public-access 0.0.0.0

# 创建业务数据库
az postgres flexible-server db create `
  --resource-group $RG `
  --server-name $PG `
  --database-name familycopilot
```

得到连接串（供后端使用）：

```
postgresql+psycopg://fcadmin:<密码>@<PG>.postgres.database.azure.com:5432/familycopilot?sslmode=require
```

> 生产建议：关闭 `0.0.0.0` 公网放通，改用 VNet 私有连接；上面的放通仅用于初次联调。

---

## 6. 部署 Redis（Container Apps 内部服务）

> 说明：经典版 Azure Cache for Redis 已停止新建（提示 “Azure Cache for Redis is retiring”）。
> 本文档改为在 Container Apps 环境中以容器方式运行 Redis，成本更低，且与本地
> docker-compose 行为一致。如需托管高可用版本，可改用 Azure Managed Redis
> （`Microsoft.Cache/redisEnterprise`，命令为 `az redisenterprise create`）。

> 前置：Redis 容器需要 Container Apps 环境已存在。请先执行第 9 节创建
> `az containerapp env create`，或确保 `$ENV` 环境已就绪后再执行下面命令。

```powershell
az containerapp create `
  --resource-group $RG `
  --name $REDIS `
  --environment $ENV `
  --image redis:7-alpine `
  --ingress internal `
  --transport tcp `
  --target-port 6379 `
  --exposed-port 6379 `
  --min-replicas 1 `
  --max-replicas 1
```

获取内部访问地址：

```powershell
$REDISFQDN = az containerapp show --resource-group $RG --name $REDIS --query "properties.configuration.ingress.fqdn" -o tsv
```

Redis 连接串（环境内部网络，免密、端口 6379）：

```
redis://<REDISFQDN>:6379/0
```

---

## 7. 创建 Key Vault 并写入机密

```powershell
az keyvault create --resource-group $RG --name $KV --location $LOC

az keyvault secret set --vault-name $KV --name "jwt-secret"   --value "<生成一个强随机串>"
az keyvault secret set --vault-name $KV --name "database-url" --value "postgresql+psycopg://fcadmin:<密码>@$PG.postgres.database.azure.com:5432/familycopilot?sslmode=require"
az keyvault secret set --vault-name $KV --name "redis-url"    --value "redis://$REDISFQDN`:6379/0"
```

> JWT 密钥生成示例：`python -c "import secrets; print(secrets.token_urlsafe(48))"`

---

## 8. 配置 Microsoft Entra External ID

1. 在 Azure 门户创建 External ID（CIAM）租户。
2. 注册一个应用（SPA 类型，供前端使用）：
   - 重定向 URI 填前端地址，如 `https://<你的前端域名>`。
3. 配置用户流（注册/登录 + 邮箱验证）。
4. 记录以下值，供后端校验使用：
   - `ENTRA_TENANT_ID`
   - `ENTRA_CLIENT_ID`
   - `ENTRA_OPENID_CONFIG_URL`
     （形如 `https://<tenant>.ciamlogin.com/<tenant-id>/v2.0/.well-known/openid-configuration`）

> 生产环境必须设置 `ENTRA_DEV_BYPASS=false`，启用真实 token 校验。

---

## 9. 部署后端（Azure Container Apps）

创建 Container Apps 环境：

```powershell
az containerapp env create `
  --resource-group $RG `
  --name $ENV `
  --location $LOC
```

获取 ACR 凭据：

```powershell
$ACRPWD = az acr credential show --name $ACR --query "passwords[0].value" -o tsv
```

创建后端容器应用：

```powershell
az containerapp create `
  --resource-group $RG `
  --name familycopilot-backend `
  --environment $ENV `
  --image "$ACR.azurecr.io/familycopilot-backend:latest" `
  --registry-server "$ACR.azurecr.io" `
  --registry-username $ACR `
  --registry-password $ACRPWD `
  --target-port 8000 `
  --ingress external `
  --min-replicas 1 `
  --max-replicas 3 `
  --env-vars `
    APP_ENV=prod `
    "DATABASE_URL=postgresql+psycopg://fcadmin:<密码>@$PG.postgres.database.azure.com:5432/familycopilot?sslmode=require" `
    "REDIS_URL=redis://$REDISFQDN`:6379/0" `
    REDIS_ENABLED=true `
    "JWT_SECRET=<你的JWT密钥>" `
    ENTRA_DEV_BYPASS=false `
    "ENTRA_OPENID_CONFIG_URL=<你的配置URL>" `
    "ENTRA_CLIENT_ID=<你的ClientID>" `
    "ENTRA_TENANT_ID=<你的TenantID>" `
    "CORS_ALLOW_ORIGINS=https://<你的前端域名>"
```

记录后端外网地址：

```powershell
az containerapp show --resource-group $RG --name familycopilot-backend --query "properties.configuration.ingress.fqdn" -o tsv
```

> 数据库迁移：后端镜像入口脚本会在启动时自动执行 `alembic upgrade head`，首次部署即可自动建表。

---

## 10. 部署前端

前端有两种推荐方式，二选一。

### 方式 A：Container Apps（与当前 Nginx 镜像一致，最简单）

```powershell
az containerapp create `
  --resource-group $RG `
  --name familycopilot-frontend `
  --environment $ENV `
  --image "$ACR.azurecr.io/familycopilot-frontend:latest" `
  --registry-server "$ACR.azurecr.io" `
  --registry-username $ACR `
  --registry-password $ACRPWD `
  --target-port 80 `
  --ingress external `
  --min-replicas 1 `
  --max-replicas 2
```

> 注意：前端容器内 Nginx 当前把 `/api` 反代到 `http://backend:8000`（本地 compose 服务名）。
> 在 Azure 上需把 `frontend/nginx.conf` 中的 `proxy_pass` 改为后端的实际 FQDN，例如：
> `proxy_pass https://familycopilot-backend.<region>.azurecontainerapps.io;`
> 修改后重新执行第 4 步的前端 `az acr build` 并更新容器应用。

### 方式 B：Azure Static Web Apps（前端纯静态，推荐用于生产）

1. 本地构建：`npm run build`（产物在 `frontend/dist`）。
2. 设置 `VITE_API_BASE_URL` 为后端 FQDN 后再构建。
3. 通过 Static Web Apps 或 Azure CLI 部署 `dist` 目录。

---

## 11. 更新前端 Nginx 反代后端地址

编辑 [frontend/nginx.conf](../frontend/nginx.conf)，把：

```nginx
location /api/ {
    proxy_pass http://backend:8000;
}
```

改为后端实际地址：

```nginx
location /api/ {
    proxy_pass https://familycopilot-backend.<region>.azurecontainerapps.io;
    proxy_set_header Host $host;
    proxy_ssl_server_name on;
}
```

重新构建并更新：

```powershell
cd q:\private\FamilyCopilot\frontend
az acr build --registry $ACR --image familycopilot-frontend:latest .
az containerapp update --resource-group $RG --name familycopilot-frontend --image "$ACR.azurecr.io/familycopilot-frontend:latest"
```

---

## 12. 监控与日志（Application Insights）

```powershell
az monitor app-insights component create `
  --resource-group $RG `
  --app familycopilot-insights `
  --location $LOC `
  --application-type web
```

将生成的连接串作为环境变量注入后端容器（如 `APPLICATIONINSIGHTS_CONNECTION_STRING`），
并在应用中接入相应的 SDK/Exporter（后续可扩展）。

Container Apps 自带日志可通过以下命令查看：

```powershell
az containerapp logs show --resource-group $RG --name familycopilot-backend --follow
```

---

## 13. 部署后验证

1. 后端健康检查：
   `https://<后端FQDN>/health` 应返回 `{"code":"OK", ...}`
2. 后端 API 文档：
   `https://<后端FQDN>/docs`
3. 打开前端域名，使用 Entra 注册/登录，并验证：
   - 个人信息、作业、考试、日程、家庭协调、AI 助手均可用。

---

## 14. CI/CD 建议（GitHub Actions）

推荐流水线：

1. 推送到 `main` 分支触发。
2. 后端：`pytest` 通过后，`az acr build` 构建后端镜像。
3. 前端：`npm run build` 通过后，`az acr build` 构建前端镜像。
4. `az containerapp update` 滚动更新两个容器应用。

使用 `azure/login` Action + Service Principal 进行认证：

```powershell
az ad sp create-for-rbac --name "familycopilot-deployer" --role contributor `
  --scopes /subscriptions/<订阅ID>/resourceGroups/$RG --sdk-auth
```

将输出的 JSON 存入 GitHub Secrets（如 `AZURE_CREDENTIALS`）。

---

## 15. 安全与生产清单

- [ ] `ENTRA_DEV_BYPASS=false`，启用真实 Entra 校验。
- [ ] `JWT_SECRET` 使用强随机值，并存入 Key Vault。
- [ ] PostgreSQL 关闭公网访问，使用 VNet 私有连接。
- [ ] Redis 仅暴露为 Container Apps 内部服务（`ingress internal`），不对公网开放；如需托管高可用与传输加密，改用 Azure Managed Redis。
- [ ] 全链路 HTTPS。
- [ ] CORS 仅允许前端正式域名。
- [ ] 启用 Application Insights 监控与告警。
- [ ] 数据库开启自动备份与异地冗余。
- [ ] 机密统一由 Key Vault 管理，不写入代码或镜像。

---

## 16. 成本优化提示

- 开发/测试环境可使用 Burstable 数据库（B1ms）与 Basic Redis（c0）。
- Container Apps 支持缩容到 0（按需付费），可降低闲置成本。
- 生产环境再按负载升配，并开启自动伸缩。

---

## 17. 常见问题

- 后端起不来 / 数据库连不上：检查 `DATABASE_URL` 是否带 `?sslmode=require`，以及数据库防火墙是否放通 Container Apps 出口。
- 前端能打开但调用 API 失败：检查 Nginx `proxy_pass` 是否指向正确后端 FQDN，以及后端 `CORS_ALLOW_ORIGINS` 是否包含前端域名。
- 登录失败：确认 Entra 配置正确且 `ENTRA_DEV_BYPASS=false` 时三项 Entra 变量齐全。
- Redis 报错但服务仍可用：项目对 Redis 故障做了降级（fail-open），可临时容忍，但应尽快修复以恢复限流与黑名单加速。
```
