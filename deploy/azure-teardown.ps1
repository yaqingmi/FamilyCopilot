<#
.SYNOPSIS
    删除 FamilyCopilot 在 Azure 上创建的全部资源（删除整个资源组）。

.DESCRIPTION
    该操作不可逆，会删除资源组内的所有资源（数据库、缓存、容器应用、镜像仓库等）。
    请谨慎使用。

.EXAMPLE
    ./deploy/azure-teardown.ps1 -ResourceGroup familycopilot-rg
#>

[CmdletBinding()]
param(
    [string] $ResourceGroup = "familycopilot-rg"
)

$ErrorActionPreference = "Stop"

$confirm = Read-Host "确认删除资源组 '$ResourceGroup' 及其所有资源？输入 yes 继续"
if ($confirm -ne "yes") {
    Write-Host "已取消。" -ForegroundColor Yellow
    return
}

Write-Host "正在删除资源组 $ResourceGroup ..." -ForegroundColor Cyan
az group delete --name $ResourceGroup --yes --no-wait
Write-Host "删除请求已提交（后台执行）。" -ForegroundColor Green
