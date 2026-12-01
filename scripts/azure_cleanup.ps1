<#
.SYNOPSIS
    Deletes all provisioned Azure resources to preserve free student credits.
#>

param(
    [string]$ResourceGroup = "rg-hr-assistant-free"
)

Write-Host "==========================================================" -ForegroundColor Red
Write-Host "   Azure Free-Tier Resource Cleanup Script               " -ForegroundColor Red
Write-Host "==========================================================" -ForegroundColor Red

Write-Host "`nDeleting Resource Group '$ResourceGroup' and all associated resources..." -ForegroundColor Yellow
az group delete --name $ResourceGroup --yes --no-wait

Write-Host "✅ Deletion command submitted in background. Free credits are protected!" -ForegroundColor Green

