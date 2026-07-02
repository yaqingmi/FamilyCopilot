<#
.SYNOPSIS
    FamilyCopilot Azure 资源成本控制脚本（按需开关，省钱用）。

.DESCRIPTION
    在不删除资源的前提下，灵活停止/启动/缩容资源以降低费用。
    主要成本来自 PostgreSQL（常驻按小时计费）和 3 个 Container App 的常驻副本。

    支持的操作 (-Action)：
      status   查看所有资源当前状态与计费相关信息（默认）
      stop     省钱模式：停止 PostgreSQL，并把前端/后端/Redis 容器缩容到 0 副本
      start    恢复模式：启动 PostgreSQL，并把容器恢复到最小 1 副本
      scale0   仅把三个 Container App 缩容到 0（保留数据库运行）
      pgstop   仅停止 PostgreSQL（省最大头，保留数据）
      pgstart  仅启动 PostgreSQL

.EXAMPLE
    ./deploy/azure-cost-control.ps1 -Action status
    ./deploy/azure-cost-control.ps1 -Action stop
    ./deploy/azure-cost-control.ps1 -Action start

.NOTES
    停止/缩容不会删除任何资源，也不会丢失数据库数据。
    Redis 是内存缓存，缩容到 0 会清空缓存（本应用对 Redis 故障已做降级，安全）。
    彻底归零费用请使用 azure-teardown.ps1 删除整个资源组。
#>

[CmdletBinding()]
param(
    [ValidateSet("status", "stop", "start", "scale0", "pgstop", "pgstart")]
    [string] $Action = "status",

    [string] $ResourceGroup = "familycopilot-rg",
    [string] $PgServer = "familycopilot-pg",
    [string[]] $ContainerApps = @("familycopilot-backend", "familycopilot-frontend", "familycopilot-redis")
)

$ErrorActionPreference = "Stop"

function Write-Step([string] $message) {
    Write-Host "`n=== $message ===" -ForegroundColor Cyan
}

function Test-LoggedIn {
    $account = az account show 2>$null | ConvertFrom-Json
    if (-not $account) {
        throw "未登录 Azure CLI，请先运行 'az login'。"
    }
    Write-Host "订阅: $($account.name)" -ForegroundColor DarkGray
}

function Set-ContainerScale([string] $name, [int] $min, [int] $max) {
    az containerapp update `
        --resource-group $ResourceGroup `
        --name $name `
        --min-replicas $min `
        --max-replicas $max --only-show-errors | Out-Null
    Write-Host "  $name -> min=$min, max=$max" -ForegroundColor Green
}

function Stop-Postgres {
    Write-Host "停止 PostgreSQL $PgServer ..." -ForegroundColor Yellow
    az postgres flexible-server stop --resource-group $ResourceGroup --name $PgServer --only-show-errors | Out-Null
    Write-Host "  已停止（不再按计算计费，仅保留少量存储费）。" -ForegroundColor Green
}

function Start-Postgres {
    Write-Host "启动 PostgreSQL $PgServer ..." -ForegroundColor Yellow
    az postgres flexible-server start --resource-group $ResourceGroup --name $PgServer --only-show-errors | Out-Null
    Write-Host "  已启动。" -ForegroundColor Green
}

function Show-Status {
    Write-Step "Container Apps 状态"
    az containerapp list --resource-group $ResourceGroup `
        --query "[].{name:name, running:properties.runningStatus, min:properties.template.scale.minReplicas, max:properties.template.scale.maxReplicas}" `
        -o table

    Write-Step "PostgreSQL 状态"
    az postgres flexible-server show --resource-group $ResourceGroup --name $PgServer `
        --query "{name:name, state:state, sku:sku.name, version:version}" -o table
}

# ---------------------------------------------------------------------------
Test-LoggedIn

switch ($Action) {
    "status" {
        Show-Status
    }
    "stop" {
        Write-Step "省钱模式：停止数据库并缩容容器到 0"
        foreach ($app in $ContainerApps) { Set-ContainerScale -name $app -min 0 -max 1 }
        Stop-Postgres
        Write-Host "`n完成。需要时运行 -Action start 恢复。" -ForegroundColor Cyan
    }
    "start" {
        Write-Step "恢复模式：启动数据库并恢复容器副本"
        Start-Postgres
        foreach ($app in $ContainerApps) {
            $max = if ($app -eq "familycopilot-backend") { 3 } elseif ($app -eq "familycopilot-redis") { 1 } else { 2 }
            Set-ContainerScale -name $app -min 1 -max $max
        }
        Write-Host "`n完成。容器冷启动可能需要 1-2 分钟。" -ForegroundColor Cyan
    }
    "scale0" {
        Write-Step "仅缩容容器到 0（数据库保持运行）"
        foreach ($app in $ContainerApps) { Set-ContainerScale -name $app -min 0 -max 1 }
    }
    "pgstop" {
        Write-Step "仅停止 PostgreSQL"
        Stop-Postgres
    }
    "pgstart" {
        Write-Step "仅启动 PostgreSQL"
        Start-Postgres
    }
}
