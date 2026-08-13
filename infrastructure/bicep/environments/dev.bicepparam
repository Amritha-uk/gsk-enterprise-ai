using '../main.bicep'

// Deploy with:
//   az account set --subscription 60640afb-b98e-4a20-a585-c43527289a71
//   az deployment sub create --name gsk-eaip-dev --location uksouth \
//     --template-file ../main.bicep --parameters dev.bicepparam

param environment = 'dev'
param location = 'uksouth'
param namePrefix = 'gsk-eaip'

// Tenant "Default Directory" (AmithraKalainformationtechc.onmicrosoft.com) —
// same GUID as the root management group ID, which is expected (Azure's
// tenant-root management group ID equals the tenant ID by default).
param tenantId = 'f925cb5d-7c65-4b54-a7b0-b29866a47797'

// Entra ID group "gsk-eaip-db-admins"
param entraPostgresAdminGroupObjectId = 'cfce2081-dd90-4278-86bf-28eb079d9df9'

// App Registration "gsk-eaip-backend-api"
param apiAudienceClientId = 'edf6be01-2822-4e6c-8c9f-35eeafdb0d79'

// App Registration "frontend-spa"
param frontendClientId = 'a99a68dd-2dba-415e-8306-6545d3b7e5ec'

param enableHighAvailability = false

// Multi-channel document ingestion (functions/) — both pollers disabled
// until these are set. See infrastructure/scripts/grant-graph-permissions-to-functions-identity.ps1
// for the one-time Graph permission grant each requires before enabling.
param graphMailboxAddress = ''
param graphSharepointSiteId = ''
param graphSharepointDriveId = ''

param tags = {
  platform: 'gsk-enterprise-ai'
  environment: 'dev'
  costCenter: 'platform-engineering'
  dataClassification: 'confidential-gxp'
  managedBy: 'bicep'
}
