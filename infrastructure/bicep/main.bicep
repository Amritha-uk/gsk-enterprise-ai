// ============================================================================
// GSK Enterprise AI Platform — Landing Zone Entry Point
// Scope: Subscription (creates resource groups + deploys all modules)
//
// Deploy:
//   az deployment sub create \
//     --name gsk-eaip-<env>-<date> \
//     --location uksouth \
//     --template-file main.bicep \
//     --parameters environments/<env>.bicepparam
//
// Prerequisite: run policies/management-group-policies.bicep once against
// the parent management group (f925cb5d-7c65-4b54-a7b0-b29866a47797).
// ============================================================================
targetScope = 'subscription'

@description('Environment name')
@allowed(['dev', 'test', 'uat', 'prod'])
param environment string

@description('Primary Azure region')
param location string = 'uksouth'

@description('Platform short name prefix')
param namePrefix string = 'gsk-eaip'

@description('Microsoft Entra ID tenant ID')
param tenantId string

@description('Entra ID group object ID granted PostgreSQL AAD admin (e.g. "gsk-eaip-db-admins")')
param entraPostgresAdminGroupObjectId string

@description('Entra ID App Registration (API) client ID — APIM validates JWT audience against this')
param apiAudienceClientId string

@description('Entra ID App Registration (SPA/frontend) client ID')
param frontendClientId string

@description('Teams incoming webhook URL for reviewer SLA notifications (workflows/logic-apps/reviewer-notification-workflow.json)')
@secure()
param reviewerNotificationsTeamsWebhookUrl string = ''

@description('Compliance team distribution email for the rejection-escalation Logic App')
param complianceTeamEmailAddress string = 'placeholder-compliance@gsk.com'

@description('Shared mailbox address polled by the email ingestion Function (functions/ingestion/mailbox_poller.py). Leave empty to disable that poller — see infrastructure/scripts/grant-graph-permissions-to-functions-identity.ps1 for the one-time Graph permission grant this requires.')
param graphMailboxAddress string = ''

@description('SharePoint site ID polled by the SharePoint ingestion Function. Leave empty (with graphSharepointDriveId) to disable that poller.')
param graphSharepointSiteId string = ''

@description('SharePoint drive (document library) ID within graphSharepointSiteId.')
param graphSharepointDriveId string = ''

@description('Enable Cosmos DB multi-region write + Postgres zone-redundant HA (prod DR posture)')
param enableHighAvailability bool = environment == 'prod'

@description('Common resource tags — GxP/audit metadata included')
param tags object = {
  platform: 'gsk-enterprise-ai'
  environment: environment
  costCenter: 'platform-engineering'
  dataClassification: 'confidential-gxp'
  managedBy: 'bicep'
}

// ---------------------------------------------------------------------------
// Well-known built-in Azure role definition IDs (RBAC least-privilege wiring)
// ---------------------------------------------------------------------------
var roles = {
  keyVaultSecretsUser: '4633458b-17de-408a-b874-0445c86b69e6'
  storageBlobDataContributor: 'ba92f5b4-2d11-453d-a403-e96b0029c9fe'
  storageBlobDataReader: '2a2b9908-6ea1-4ae2-8e65-a410df84e7d1'
  cognitiveServicesOpenAiUser: '5e0bd9bd-7b93-4f28-af87-19fc36ad61bd'
  cognitiveServicesUser: 'a97b65f3-24c7-4388-baec-2e87135dc908'
  searchIndexDataContributor: '8ebe5a00-799e-43f5-93ac-243d3dce84a7'
  serviceBusDataOwner: '090c5cfd-751d-490a-894a-3ce6f1109419'
  acrPull: '7f951dda-4ed3-4680-a7ca-43fe172d538d'
}

// ---------------------------------------------------------------------------
// Resource Groups — one per functional boundary (independent RBAC/lifecycle)
// ---------------------------------------------------------------------------
var rgBase = '${namePrefix}-${environment}-uks'

resource rgNetwork 'Microsoft.Resources/resourceGroups@2024-03-01' = {
  name: 'rg-${rgBase}-network'
  location: location
  tags: tags
}

resource rgMonitoring 'Microsoft.Resources/resourceGroups@2024-03-01' = {
  name: 'rg-${rgBase}-monitoring'
  location: location
  tags: tags
}

resource rgSecurity 'Microsoft.Resources/resourceGroups@2024-03-01' = {
  name: 'rg-${rgBase}-security'
  location: location
  tags: tags
}

resource rgData 'Microsoft.Resources/resourceGroups@2024-03-01' = {
  name: 'rg-${rgBase}-data'
  location: location
  tags: tags
}

resource rgAi 'Microsoft.Resources/resourceGroups@2024-03-01' = {
  name: 'rg-${rgBase}-ai'
  location: location
  tags: tags
}

resource rgIntegration 'Microsoft.Resources/resourceGroups@2024-03-01' = {
  name: 'rg-${rgBase}-integration'
  location: location
  tags: tags
}

resource rgGateway 'Microsoft.Resources/resourceGroups@2024-03-01' = {
  name: 'rg-${rgBase}-gateway'
  location: location
  tags: tags
}

resource rgCompute 'Microsoft.Resources/resourceGroups@2024-03-01' = {
  name: 'rg-${rgBase}-compute'
  location: location
  tags: tags
}

resource rgFrontend 'Microsoft.Resources/resourceGroups@2024-03-01' = {
  name: 'rg-${rgBase}-frontend'
  location: location
  tags: tags
}

// ---------------------------------------------------------------------------
// Naming
// ---------------------------------------------------------------------------
module naming 'modules/naming.bicep' = {
  name: 'deploy-naming'
  scope: rgNetwork
  params: {
    namePrefix: namePrefix
    environment: environment
  }
}

// ---------------------------------------------------------------------------
// Network
// ---------------------------------------------------------------------------
module network 'modules/network.bicep' = {
  name: 'deploy-network'
  scope: rgNetwork
  params: {
    location: location
    vnetName: naming.outputs.vnetName
    environment: environment
    tags: tags
  }
}

// ---------------------------------------------------------------------------
// Monitoring
// ---------------------------------------------------------------------------
module monitoring 'modules/monitoring.bicep' = {
  name: 'deploy-monitoring'
  scope: rgMonitoring
  params: {
    location: location
    logAnalyticsName: naming.outputs.logAnalyticsName
    appInsightsName: naming.outputs.appInsightsName
    retentionInDays: environment == 'prod' ? 365 : 90
    tags: tags
  }
}

// ---------------------------------------------------------------------------
// Identity (Managed Identities — one per workload)
// ---------------------------------------------------------------------------
module identity 'modules/identity.bicep' = {
  name: 'deploy-identity'
  scope: rgSecurity
  params: {
    location: location
    tags: tags
    uamiBackendName: naming.outputs.uamiBackendName
    uamiAgentsName: naming.outputs.uamiAgentsName
    uamiFunctionsName: naming.outputs.uamiFunctionsName
  }
}

// ---------------------------------------------------------------------------
// Key Vault
// ---------------------------------------------------------------------------
module keyVault 'modules/key-vault.bicep' = {
  name: 'deploy-key-vault'
  scope: rgSecurity
  params: {
    location: location
    keyVaultName: naming.outputs.keyVaultName
    tenantId: tenantId
    softDeleteRetentionInDays: environment == 'prod' ? 90 : 30
    privateEndpointsSubnetId: network.outputs.privateEndpointsSubnetId
    privateDnsZoneId: network.outputs.zoneIds.keyVault
    logAnalyticsId: monitoring.outputs.logAnalyticsId
    tags: tags
    roleAssignments: [
      { principalId: identity.outputs.backendPrincipalId, roleDefinitionId: roles.keyVaultSecretsUser, principalType: 'ServicePrincipal' }
      { principalId: identity.outputs.agentsPrincipalId, roleDefinitionId: roles.keyVaultSecretsUser, principalType: 'ServicePrincipal' }
      { principalId: identity.outputs.functionsPrincipalId, roleDefinitionId: roles.keyVaultSecretsUser, principalType: 'ServicePrincipal' }
    ]
  }
}

// ---------------------------------------------------------------------------
// AI Search (declared early — Storage RBAC references its identity)
// ---------------------------------------------------------------------------
module aiSearch 'modules/ai-search.bicep' = {
  name: 'deploy-ai-search'
  scope: rgAi
  params: {
    location: location
    aiSearchName: naming.outputs.aiSearchName
    skuName: environment == 'prod' ? 'standard2' : 'basic'
    replicaCount: environment == 'prod' ? 3 : 1
    privateEndpointsSubnetId: network.outputs.privateEndpointsSubnetId
    privateDnsZoneId: network.outputs.zoneIds.search
    logAnalyticsId: monitoring.outputs.logAnalyticsId
    tags: tags
    roleAssignments: [
      { principalId: identity.outputs.backendPrincipalId, roleDefinitionId: roles.searchIndexDataContributor, principalType: 'ServicePrincipal' }
      { principalId: identity.outputs.agentsPrincipalId, roleDefinitionId: roles.searchIndexDataContributor, principalType: 'ServicePrincipal' }
    ]
  }
}

// ---------------------------------------------------------------------------
// Data services
// ---------------------------------------------------------------------------
module storage 'modules/storage.bicep' = {
  name: 'deploy-storage'
  scope: rgData
  params: {
    location: location
    storageAccountName: naming.outputs.storageAccountName
    privateEndpointsSubnetId: network.outputs.privateEndpointsSubnetId
    privateDnsZoneId: network.outputs.zoneIds.blob
    logAnalyticsId: monitoring.outputs.logAnalyticsId
    tags: tags
    roleAssignments: [
      { principalId: identity.outputs.backendPrincipalId, roleDefinitionId: roles.storageBlobDataContributor, principalType: 'ServicePrincipal' }
      { principalId: identity.outputs.agentsPrincipalId, roleDefinitionId: roles.storageBlobDataContributor, principalType: 'ServicePrincipal' }
      { principalId: identity.outputs.functionsPrincipalId, roleDefinitionId: roles.storageBlobDataContributor, principalType: 'ServicePrincipal' }
      { principalId: aiSearch.outputs.searchPrincipalId, roleDefinitionId: roles.storageBlobDataReader, principalType: 'ServicePrincipal' }
    ]
  }
}

module cosmos 'modules/cosmos-db.bicep' = {
  name: 'deploy-cosmos'
  scope: rgData
  params: {
    location: location
    cosmosAccountName: naming.outputs.cosmosAccountName
    enableMultiRegion: enableHighAvailability
    privateEndpointsSubnetId: network.outputs.privateEndpointsSubnetId
    privateDnsZoneId: network.outputs.zoneIds.cosmos
    logAnalyticsId: monitoring.outputs.logAnalyticsId
    tags: tags
    dataPlaneContributorPrincipalIds: [
      identity.outputs.backendPrincipalId
      identity.outputs.agentsPrincipalId
      identity.outputs.functionsPrincipalId
    ]
  }
}

module postgres 'modules/postgresql.bicep' = {
  name: 'deploy-postgres'
  scope: rgData
  params: {
    location: location
    postgresServerName: naming.outputs.postgresServerName
    postgresSubnetId: network.outputs.postgresSubnetId
    privateDnsZoneId: network.outputs.zoneIds.postgres
    logAnalyticsId: monitoring.outputs.logAnalyticsId
    entraAdminObjectId: entraPostgresAdminGroupObjectId
    highAvailability: enableHighAvailability
    skuName: environment == 'prod' ? 'Standard_D4ds_v5' : 'Standard_D2ds_v5'
    storageSizeGb: environment == 'prod' ? 512 : 128
    tags: tags
  }
}

module redis 'modules/redis.bicep' = {
  name: 'deploy-redis'
  scope: rgData
  params: {
    location: location
    redisName: naming.outputs.redisName
    skuName: environment == 'prod' ? 'Premium' : 'Standard'
    skuFamily: environment == 'prod' ? 'P' : 'C'
    skuCapacity: environment == 'prod' ? 1 : 1
    privateEndpointsSubnetId: network.outputs.privateEndpointsSubnetId
    privateDnsZoneId: network.outputs.zoneIds.redis
    logAnalyticsId: monitoring.outputs.logAnalyticsId
    tags: tags
  }
}

// ---------------------------------------------------------------------------
// AI services
// ---------------------------------------------------------------------------
module aiFoundry 'modules/ai-foundry.bicep' = {
  name: 'deploy-ai-foundry'
  scope: rgAi
  params: {
    location: location
    aiFoundryHubName: naming.outputs.aiFoundryHubName
    aiFoundryProjectName: naming.outputs.aiFoundryProjectName
    openAiAccountName: naming.outputs.openAiAccountName
    storageAccountId: storage.outputs.storageAccountId
    keyVaultId: keyVault.outputs.keyVaultId
    appInsightsId: monitoring.outputs.appInsightsId
    privateEndpointsSubnetId: network.outputs.privateEndpointsSubnetId
    privateDnsZoneIdCognitive: network.outputs.zoneIds.cognitiveServices
    privateDnsZoneIdOpenAi: network.outputs.zoneIds.openAi
    logAnalyticsId: monitoring.outputs.logAnalyticsId
    tags: tags
    openAiRoleAssignments: [
      { principalId: identity.outputs.backendPrincipalId, roleDefinitionId: roles.cognitiveServicesOpenAiUser, principalType: 'ServicePrincipal' }
      { principalId: identity.outputs.agentsPrincipalId, roleDefinitionId: roles.cognitiveServicesOpenAiUser, principalType: 'ServicePrincipal' }
    ]
  }
}

module docIntelligence 'modules/document-intelligence.bicep' = {
  name: 'deploy-doc-intelligence'
  scope: rgAi
  params: {
    location: location
    docIntelName: naming.outputs.docIntelName
    privateEndpointsSubnetId: network.outputs.privateEndpointsSubnetId
    privateDnsZoneId: network.outputs.zoneIds.cognitiveServices
    logAnalyticsId: monitoring.outputs.logAnalyticsId
    tags: tags
    roleAssignments: [
      { principalId: identity.outputs.agentsPrincipalId, roleDefinitionId: roles.cognitiveServicesUser, principalType: 'ServicePrincipal' }
      { principalId: identity.outputs.functionsPrincipalId, roleDefinitionId: roles.cognitiveServicesUser, principalType: 'ServicePrincipal' }
    ]
  }
}

// ---------------------------------------------------------------------------
// Integration
// ---------------------------------------------------------------------------
module serviceBus 'modules/service-bus.bicep' = {
  name: 'deploy-service-bus'
  scope: rgIntegration
  params: {
    location: location
    serviceBusName: naming.outputs.serviceBusName
    privateEndpointsSubnetId: network.outputs.privateEndpointsSubnetId
    privateDnsZoneId: network.outputs.zoneIds.serviceBus
    logAnalyticsId: monitoring.outputs.logAnalyticsId
    tags: tags
    roleAssignments: [
      { principalId: identity.outputs.backendPrincipalId, roleDefinitionId: roles.serviceBusDataOwner, principalType: 'ServicePrincipal' }
      { principalId: identity.outputs.agentsPrincipalId, roleDefinitionId: roles.serviceBusDataOwner, principalType: 'ServicePrincipal' }
      { principalId: identity.outputs.functionsPrincipalId, roleDefinitionId: roles.serviceBusDataOwner, principalType: 'ServicePrincipal' }
    ]
  }
}

module eventGrid 'modules/event-grid.bicep' = {
  name: 'deploy-event-grid'
  scope: rgIntegration
  params: {
    location: location
    eventGridTopicName: naming.outputs.eventGridTopicName
    privateEndpointsSubnetId: network.outputs.privateEndpointsSubnetId
    privateDnsZoneId: network.outputs.zoneIds.eventGrid
    logAnalyticsId: monitoring.outputs.logAnalyticsId
    tags: tags
  }
}

module logicApps 'modules/logic-apps.bicep' = {
  name: 'deploy-logic-apps'
  scope: rgIntegration
  params: {
    location: location
    tags: tags
    reviewerNotificationsTeamsWebhookUrl: reviewerNotificationsTeamsWebhookUrl
    complianceTeamEmailAddress: complianceTeamEmailAddress
    eventGridTopicId: eventGrid.outputs.eventGridTopicId
  }
}

module acr 'modules/container-registry.bicep' = {
  name: 'deploy-acr'
  scope: rgIntegration
  params: {
    location: location
    acrName: naming.outputs.acrName
    privateEndpointsSubnetId: network.outputs.privateEndpointsSubnetId
    privateDnsZoneId: network.outputs.zoneIds.acr
    logAnalyticsId: monitoring.outputs.logAnalyticsId
    tags: tags
    roleAssignments: [
      { principalId: identity.outputs.backendPrincipalId, roleDefinitionId: roles.acrPull, principalType: 'ServicePrincipal' }
      { principalId: identity.outputs.agentsPrincipalId, roleDefinitionId: roles.acrPull, principalType: 'ServicePrincipal' }
    ]
  }
}

// ---------------------------------------------------------------------------
// Gateway (API Management — sole public API entry point)
// ---------------------------------------------------------------------------
module apim 'modules/apim.bicep' = {
  name: 'deploy-apim'
  scope: rgGateway
  params: {
    location: location
    apimName: naming.outputs.apimName
    apimSubnetId: network.outputs.apimSubnetId
    skuName: environment == 'prod' ? 'Premium' : 'Developer'
    logAnalyticsId: monitoring.outputs.logAnalyticsId
    appInsightsId: monitoring.outputs.appInsightsId
    appInsightsInstrumentationKey: monitoring.outputs.appInsightsInstrumentationKey
    tenantId: tenantId
    apiAudienceClientId: apiAudienceClientId
    tags: tags
  }
}

// ---------------------------------------------------------------------------
// Compute
// ---------------------------------------------------------------------------
module containerApps 'modules/container-apps.bicep' = {
  name: 'deploy-container-apps'
  scope: rgCompute
  params: {
    location: location
    containerAppsEnvName: naming.outputs.containerAppsEnvName
    backendAppName: naming.outputs.backendAppName
    agentsAppName: naming.outputs.agentsAppName
    containerAppsSubnetId: network.outputs.containerAppsSubnetId
    logAnalyticsCustomerId: monitoring.outputs.logAnalyticsCustomerId
    logAnalyticsSharedKey: monitoring.outputs.logAnalyticsPrimarySharedKey
    appInsightsConnectionString: monitoring.outputs.appInsightsConnectionString
    acrLoginServer: acr.outputs.acrLoginServer
    uamiBackendResourceId: identity.outputs.backendResourceId
    uamiBackendClientId: identity.outputs.backendClientId
    uamiAgentsResourceId: identity.outputs.agentsResourceId
    uamiAgentsClientId: identity.outputs.agentsClientId
    keyVaultUri: keyVault.outputs.keyVaultUri
    serviceBusNamespace: '${serviceBus.outputs.serviceBusName}.servicebus.windows.net'
    eventGridTopicEndpoint: eventGrid.outputs.eventGridTopicEndpoint
    openAiEndpoint: aiFoundry.outputs.openAiEndpoint
    aiSearchEndpoint: aiSearch.outputs.searchEndpoint
    cosmosEndpoint: cosmos.outputs.cosmosEndpoint
    reviewerNotificationWebhookUrl: logicApps.outputs.reviewerNotificationCallbackUrl
    environment: environment
    tags: tags
  }
}

module functions 'modules/functions.bicep' = {
  name: 'deploy-functions'
  scope: rgCompute
  params: {
    location: location
    functionAppName: naming.outputs.functionAppName
    functionsSubnetId: network.outputs.functionsSubnetId
    storageAccountName: storage.outputs.storageAccountName
    appInsightsConnectionString: monitoring.outputs.appInsightsConnectionString
    logAnalyticsId: monitoring.outputs.logAnalyticsId
    uamiFunctionsResourceId: identity.outputs.functionsResourceId
    uamiFunctionsClientId: identity.outputs.functionsClientId
    keyVaultUri: keyVault.outputs.keyVaultUri
    cosmosEndpoint: cosmos.outputs.cosmosEndpoint
    serviceBusNamespace: '${serviceBus.outputs.serviceBusName}.servicebus.windows.net'
    documentIntelligenceEndpoint: docIntelligence.outputs.docIntelEndpoint
    graphMailboxAddress: graphMailboxAddress
    graphSharepointSiteId: graphSharepointSiteId
    graphSharepointDriveId: graphSharepointDriveId
    tags: tags
  }
}

// ---------------------------------------------------------------------------
// Frontend delivery
// ---------------------------------------------------------------------------
module frontendDelivery 'modules/frontend-delivery.bicep' = {
  name: 'deploy-frontend-delivery'
  scope: rgFrontend
  params: {
    staticWebAppName: naming.outputs.staticWebAppName
    frontDoorName: naming.outputs.frontDoorName
    wafPolicyName: naming.outputs.wafPolicyName
    apimGatewayHostname: replace(replace(apim.outputs.apimGatewayUrl, 'https://', ''), '/', '')
    logAnalyticsId: monitoring.outputs.logAnalyticsId
    tenantId: tenantId
    frontendClientId: frontendClientId
    tags: tags
  }
}

// ---------------------------------------------------------------------------
// Outputs
// ---------------------------------------------------------------------------
output resourceGroups object = {
  network: rgNetwork.name
  monitoring: rgMonitoring.name
  security: rgSecurity.name
  data: rgData.name
  ai: rgAi.name
  integration: rgIntegration.name
  gateway: rgGateway.name
  compute: rgCompute.name
  frontend: rgFrontend.name
}

output apimGatewayUrl string = apim.outputs.apimGatewayUrl
output frontDoorHostname string = frontendDelivery.outputs.frontDoorEndpointHostname
output backendAppFqdn string = containerApps.outputs.backendAppFqdn
output openAiEndpoint string = aiFoundry.outputs.openAiEndpoint
output aiSearchEndpoint string = aiSearch.outputs.searchEndpoint
output cosmosEndpoint string = cosmos.outputs.cosmosEndpoint
output keyVaultUri string = keyVault.outputs.keyVaultUri
output acrLoginServer string = acr.outputs.acrLoginServer
