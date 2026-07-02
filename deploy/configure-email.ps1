<#
.SYNOPSIS
    配置 FamilyCopilot 后端使用 QQ 邮箱发送验证码邮件，并部署到 Azure。

.DESCRIPTION
    运行后只会提示你输入一项：QQ 邮箱授权码（输入时不显示）。
    脚本会把 SMTP 配置注入 Azure 后端容器并使用最新镜像重新部署。
    授权码仅在本进程内存中使用，不写入任何文件，结束后清空。

.EXAMPLE
    ./deploy/configure-email.ps1
#>

[CmdletBinding()]
param(
    [string] $ResourceGroup = "familycopilot-rg",
    [string] $BackendApp = "familycopilot-backend",
    [string] $QQEmail = "283468256@qq.com",
    [string] $BackendImage = "familycopilotacr.azurecr.io/familycopilot-backend@sha256:041ec5f03dd9c1323754ef04937b4d1871577829d84086d4de63d19671747236"
)

$ErrorActionPreference = "Stop"

Write-Host "=== 配置 QQ 邮箱发信并部署后端 ===" -ForegroundColor Cyan
Write-Host "发件邮箱: $QQEmail" -ForegroundColor DarkGray

$secure = Read-Host -AsSecureString "请粘贴 QQ 邮箱授权码（输入时不显示，回车确认）"
$bstr = [Runtime.InteropServices.Marshal]::SecureStringToBSTR($secure)
try {
    $authCode = [Runtime.InteropServices.Marshal]::PtrToStringBSTR($bstr).Trim()
}
finally {
    [Runtime.InteropServices.Marshal]::ZeroFreeBSTR($bstr)
}

if ([string]::IsNullOrWhiteSpace($authCode)) {
    throw "授权码不能为空。"
}

if ([string]::IsNullOrWhiteSpace($authCode)) {
    throw "授权码不能为空。"
}
Write-Host "已读取授权码（长度 $($authCode.Length)）。" -ForegroundColor DarkGray
if ($authCode.Length -lt 6) {
    throw "授权码长度异常（$($authCode.Length)），请确认完整粘贴了 16 位授权码。"
}

Write-Host "步骤 1/2：将授权码写入 Container App Secret ..." -ForegroundColor Yellow
try {
    az containerapp secret set `
        --resource-group $ResourceGroup `
        --name $BackendApp `
        --secrets "smtp-password=$authCode" `
        --only-show-errors | Out-Null

    Write-Host "步骤 2/2：更新镜像与环境变量（SMTP_PASSWORD 引用 Secret）..." -ForegroundColor Yellow
    $status = az containerapp update `
        --resource-group $ResourceGroup `
        --name $BackendApp `
        --image $BackendImage `
        --set-env-vars `
            "SMTP_HOST=smtp.qq.com" `
            "SMTP_PORT=465" `
            "SMTP_USER=$QQEmail" `
            "SMTP_PASSWORD=secretref:smtp-password" `
            "SMTP_FROM=$QQEmail" `
            "SMTP_USE_TLS=false" `
            "AUTH_RETURN_CODE=false" `
        --only-show-errors --query "properties.runningStatus" -o tsv
}
finally {
    # 清空内存中的明文授权码
    $authCode = $null
    [System.GC]::Collect()
}

Write-Host "部署状态: $status" -ForegroundColor Green
Write-Host ""
Write-Host "完成。线上注册时验证码将发送到用户邮箱（不再在页面显示）。" -ForegroundColor Cyan
Write-Host "提示：容器滚动更新需 1-2 分钟生效。" -ForegroundColor DarkGray
