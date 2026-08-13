// ============================================================================
// Azure Functions Module — event-driven glue: Blob-trigger document ingestion,
// Event Grid handlers, Service Bus queue processors. Flex Consumption plan,
// VNet-integrated, Managed Identity only (no storage connection-string auth).
// ============================================================================

@description('Deployment location')
param location string

param functionAppName string
param functionsSubnetId string
param storageAccountName string
param appInsightsConnectionString string
param logAnalyticsId string
param uamiFunctionsResourceId string
param uamiFunctionsClientId string
param keyVaultUri string
param cosmosEndpoint string
param serviceBusNamespace string
param documentIntelligenceEndpoint string

@description('Shared mailbox address polled by the email ingestion Function (see functions/ingestion/mailbox_poller.py). Leave empty to disable that poller.')
param graphMailboxAddress string = ''

@description('SharePoint site ID polled by the SharePoint ingestion Function. Leave empty (with graphSharepointDriveId) to disable that poller.')
param graphSharepointSiteId string = ''

@description('SharePoint drive (document library) ID within graphSharepointSiteId.')
param graphSharepointDriveId string = ''

@description('Tags applied to Functions resources')
param tags object

resource storage 'Microsoft.Storage/storageAccounts@2023-01-01' existing = {
  name: storageAccountName
}

resource hostingPlan 'Microsoft.Web/serverfarms@2023-12-01' = {
  name: 'plan-${functionAppName}'
  location: location
  tags: tags
  sku: {
    name: 'EP1'
    tier: 'ElasticPremium'
  }
  properties: {
    maximumElasticWorkerCount: 20
  }
}

resource functionApp 'Microsoft.Web/sites@2023-12-01' = {
  name: functionAppName
  location: location
  tags: tags
  kind: 'functionapp,linux'
  identity: {
    type: 'UserAssigned'
    userAssignedIdentities: {
      '${uamiFunctionsResourceId}': {}
    }
  }
  properties: {
    serverFarmId: hostingPlan.id
    httpsOnly: true
    virtualNetworkSubnetId: functionsSubnetId
    vnetRouteAllEnabled: true
    publicNetworkAccess: 'Disabled'
    siteConfig: {
      linuxFxVersion: 'Python|3.12'
      minTlsVersion: '1.2'
      ftpsState: 'Disabled'
      alwaysOn: true
      appSettings: [
        { name: 'FUNCTIONS_EXTENSION_VERSION', value: '~4' }
        { name: 'FUNCTIONS_WORKER_RUNTIME', value: 'python' }
        { name: 'AzureWebJobsStorage__accountName', value: storage.name }
        { name: 'AzureWebJobsStorage__credential', value: 'managedidentity' }
        { name: 'AzureWebJobsStorage__clientId', value: uamiFunctionsClientId }
        { name: 'APPLICATIONINSIGHTS_CONNECTION_STRING', value: appInsightsConnectionString }
        { name: 'AZURE_CLIENT_ID', value: uamiFunctionsClientId }
        { name: 'AZURE_KEY_VAULT_URI', value: keyVaultUri }
        { name: 'AZURE_STORAGE_ACCOUNT_URL', value: 'https://${storage.name}.blob.core.windows.net' }
        { name: 'AZURE_COSMOS_ENDPOINT', value: cosmosEndpoint }
        { name: 'AZURE_COSMOS_DATABASE', value: 'gsk-eaip' }
        { name: 'AZURE_SERVICE_BUS_NAMESPACE', value: serviceBusNamespace }
        { name: 'AZURE_DOCUMENT_INTELLIGENCE_ENDPOINT', value: documentIntelligenceEndpoint }
        { name: 'GRAPH_MAILBOX_ADDRESS', value: graphMailboxAddress }
        { name: 'GRAPH_SHAREPOINT_SITE_ID', value: graphSharepointSiteId }
        { name: 'GRAPH_SHAREPOINT_DRIVE_ID', value: graphSharepointDriveId }
      ]
    }
  }
}

resource diagnostics 'Microsoft.Insights/diagnosticSettings@2021-05-01-preview' = {
  scope: functionApp
  name: 'diag-audit-trail'
  properties: {
    workspaceId: logAnalyticsId
    logs: [
      { categoryGroup: 'allLogs', enabled: true }
    ]
    metrics: [
      { category: 'AllMetrics', enabled: true }
    ]
  }
}

output functionAppId string = functionApp.id
output functionAppName string = functionApp.name
output functionAppPrincipalId string = uamiFunctionsResourceId
