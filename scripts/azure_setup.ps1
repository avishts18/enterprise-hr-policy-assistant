<#
.SYNOPSIS
    Automated Azure for Students Free-Tier Provisioning Script
    Provisions Resource Group, Azure Key Vault, and Azure Container App Environment
#>

param(
    [string]$ResourceGroup = "rg-hr-assistant-free",
    [string]$Location = "eastus",
    [string]$AcrName = "crhrassistantfree$((Get-Random -Minimum 1000 -Maximum 9999))",
    [string]$KeyVaultName = "kv-hr-free$((Get-Random -Minimum 1000 -Maximum 9999))",
    [string]$ContainerAppName = "ca-hr-policy-assistant"
)

Write-Host "==========================================================" -ForegroundColor Cyan
Write-Host "   Azure for Students Free-Tier Provisioning Setup        " -ForegroundColor Cyan
Write-Host "==========================================================" -ForegroundColor Cyan

# 1. Login check
Write-Host "`n[STEP 1] Checking Azure CLI Authentication..." -ForegroundColor Yellow
$account = az account show 2>$null
if (-not $account) {
    Write-Host "Not signed in. Launching browser login for Azure for Students..." -ForegroundColor Yellow
    az login
}
$subName = (az account show --query "name" -o tsv)
Write-Host "Authenticated to Subscription: $subName" -ForegroundColor Green

# 2. Create Resource Group
Write-Host "`n[STEP 2] Creating Resource Group: $ResourceGroup in $Location..." -ForegroundColor Yellow
az group create --name $ResourceGroup --location $Location | Out-Null

# 3. Create Azure Key Vault for Secret Storage
Write-Host "`n[STEP 3] Provisioning Azure Key Vault: $KeyVaultName..." -ForegroundColor Yellow
az keyvault create --name $KeyVaultName --resource-group $ResourceGroup --location $Location --sku standard | Out-Null

# 4. Create Service Principal for GitHub Actions OAuth
Write-Host "`n[STEP 4] Generating Service Principal for GitHub Actions CI/CD..." -ForegroundColor Yellow
$subId = (az account show --query "id" -o tsv)
$spJson = az ad sp create-for-rbac --name "sp-hr-assistant-deploy" --role contributor --scopes "/subscriptions/$subId/resourceGroups/$ResourceGroup" --json-auth

Write-Host "`n==========================================================" -ForegroundColor Green
Write-Host "SUCCESS! Copy the JSON block below into your GitHub Repo Secrets as 'AZURE_CREDENTIALS':" -ForegroundColor Green
Write-Host "==========================================================" -ForegroundColor Green
Write-Host $spJson -ForegroundColor White
Write-Host "`nAzure Key Vault Name: $KeyVaultName" -ForegroundColor Cyan
Write-Host "Resource Group: $ResourceGroup" -ForegroundColor Cyan

