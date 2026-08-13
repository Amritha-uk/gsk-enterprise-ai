<#
.SYNOPSIS
  One-time admin-consent step for multi-channel document ingestion
  (functions/mailbox_poller.py, functions/sharepoint_poller.py).

.DESCRIPTION
  Grants Microsoft Graph APPLICATION permissions (Mail.Read, Sites.Selected)
  directly to the Functions user-assigned managed identity's own service
  principal — not to a separate app registration with a client secret. This
  is the platform's one necessary exception to "RBAC only, never portal
  clicking": Microsoft Graph application permissions cannot be granted
  through Bicep/ARM (they live in Entra ID's authorization model, which ARM
  does not manage), and granting them requires a directory role Bicep
  deployment identities don't have by design (Application Administrator or
  Global Administrator) — so this is a separate, explicit, human-run step.

  Requires: Microsoft.Graph PowerShell SDK (Install-Module Microsoft.Graph),
  and a signed-in user with Privileged Role Administrator or Global
  Administrator (app role assignment + consent requires one of these).

.PARAMETER FunctionsManagedIdentityClientId
  The Functions app's user-assigned managed identity client ID — the
  `functionsClientId` output from `az deployment sub show --name <deployment>
  --query properties.outputs.functionsAppPrincipalId` (or read directly from
  the identity module's `functionsClientId` output).

.PARAMETER SharePointSiteId
  The Graph site ID of the SharePoint site to grant read access to (only
  needed if enabling the SharePoint poller). Find it with:
    Invoke-MgGraphRequest -Method GET "/v1.0/sites/<tenant>.sharepoint.com:/sites/<site-name>"

.EXAMPLE
  ./grant-graph-permissions-to-functions-identity.ps1 `
    -FunctionsManagedIdentityClientId "11111111-2222-3333-4444-555555555555" `
    -SharePointSiteId "contoso.sharepoint.com,aaaa,bbbb" `
    -EnableMailboxPoller -EnableSharePointPoller
#>

param(
    [Parameter(Mandatory = $true)]
    [string]$FunctionsManagedIdentityClientId,

    [Parameter(Mandatory = $false)]
    [string]$SharePointSiteId,

    [switch]$EnableMailboxPoller,
    [switch]$EnableSharePointPoller
)

$ErrorActionPreference = "Stop"

Import-Module Microsoft.Graph.Applications
Import-Module Microsoft.Graph.Sites

Connect-MgGraph -Scopes "Application.Read.All", "AppRoleAssignment.ReadWrite.All", "Sites.FullControl.All"

# The managed identity has its own service principal in Entra ID — find it
# by the client (app) ID that Bicep generated for it.
$identitySp = Get-MgServicePrincipal -Filter "appId eq '$FunctionsManagedIdentityClientId'"
if (-not $identitySp) {
    throw "No service principal found for client ID $FunctionsManagedIdentityClientId — has the landing zone been deployed yet?"
}
Write-Host "Found managed identity service principal: $($identitySp.DisplayName) ($($identitySp.Id))"

# Microsoft Graph's own service principal — well-known appId, constant across all tenants.
$graphSp = Get-MgServicePrincipal -Filter "appId eq '00000003-0000-0000-c000-000000000000'"

function Grant-AppRole {
    param([string]$AppRoleValue)

    $appRole = $graphSp.AppRoles | Where-Object { $_.Value -eq $AppRoleValue -and $_.AllowedMemberTypes -contains "Application" }
    if (-not $appRole) {
        throw "App role '$AppRoleValue' not found on the Microsoft Graph service principal."
    }

    $existing = Get-MgServicePrincipalAppRoleAssignment -ServicePrincipalId $identitySp.Id |
        Where-Object { $_.AppRoleId -eq $appRole.Id -and $_.ResourceId -eq $graphSp.Id }
    if ($existing) {
        Write-Host "  $AppRoleValue already granted — skipping."
        return
    }

    New-MgServicePrincipalAppRoleAssignment `
        -ServicePrincipalId $identitySp.Id `
        -PrincipalId $identitySp.Id `
        -ResourceId $graphSp.Id `
        -AppRoleId $appRole.Id | Out-Null
    Write-Host "  Granted $AppRoleValue."
}

if ($EnableMailboxPoller) {
    Write-Host "Granting Mail.Read (application) ..."
    Grant-AppRole -AppRoleValue "Mail.Read"
}

if ($EnableSharePointPoller) {
    if (-not $SharePointSiteId) {
        throw "-SharePointSiteId is required when -EnableSharePointPoller is set."
    }

    Write-Host "Granting Sites.Selected (application) ..."
    Grant-AppRole -AppRoleValue "Sites.Selected"

    # Sites.Selected alone grants access to NOTHING until the app is also
    # explicitly given read access to this specific site — the whole point
    # of Sites.Selected over Sites.Read.All is per-site least privilege.
    Write-Host "Granting site-level read access on $SharePointSiteId ..."
    $body = @{
        roles                = @("read")
        grantedToIdentities   = @(
            @{
                application = @{
                    id          = $FunctionsManagedIdentityClientId
                    displayName = $identitySp.DisplayName
                }
            }
        )
    }
    Invoke-MgGraphRequest -Method POST -Uri "/v1.0/sites/$SharePointSiteId/permissions" -Body $body | Out-Null
    Write-Host "  Granted read access on site $SharePointSiteId."
}

Write-Host ""
Write-Host "Done. Set graphMailboxAddress / graphSharepointSiteId / graphSharepointDriveId in the"
Write-Host "environment's .bicepparam file and redeploy to activate the corresponding poller(s)."
