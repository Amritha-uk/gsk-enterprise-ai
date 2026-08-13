// ============================================================================
// Azure AI Search Module — RAG retrieval index for the Retrieval Agent.
// Semantic ranker + vector search enabled for hybrid retrieval.
// ============================================================================

@description('Deployment location')
param location string

param aiSearchName string
param privateEndpointsSubnetId string
param privateDnsZoneId string
param logAnalyticsId string

@description('SKU: basic, standard, standard2, standard3')
param skuName string = 'standard'

@description('Replica count (query throughput + HA)')
param replicaCount int = 2

@description('Partition count (index storage/throughput)')
param partitionCount int = 1

@description('Tags applied to AI Search resources')
param tags object

@description('RBAC assignments: [{ principalId, roleDefinitionId, principalType }]')
param roleAssignments array = []

resource search 'Microsoft.Search/searchServices@2024-06-01-preview' = {
  name: aiSearchName
  location: location
  tags: tags
  sku: {
    name: skuName
  }
  identity: {
    type: 'SystemAssigned'
  }
  properties: {
    replicaCount: replicaCount
    partitionCount: partitionCount
    hostingMode: 'default'
    publicNetworkAccess: 'disabled'
    disableLocalAuth: true
    authOptions: null
    semanticSearch: 'standard'
    networkRuleSet: {
      bypass: 'AzurePortal'
    }
  }
}

resource privateEndpoint 'Microsoft.Network/privateEndpoints@2023-11-01' = {
  name: 'pe-${aiSearchName}'
  location: location
  tags: tags
  properties: {
    subnet: {
      id: privateEndpointsSubnetId
    }
    privateLinkServiceConnections: [
      {
        name: 'plsc-${aiSearchName}'
        properties: {
          privateLinkServiceId: search.id
          groupIds: ['searchService']
        }
      }
    ]
  }
}

resource peDnsGroup 'Microsoft.Network/privateEndpoints/privateDnsZoneGroups@2023-11-01' = {
  parent: privateEndpoint
  name: 'default'
  properties: {
    privateDnsZoneConfigs: [
      { name: 'search', properties: { privateDnsZoneId: privateDnsZoneId } }
    ]
  }
}

resource diagnostics 'Microsoft.Insights/diagnosticSettings@2021-05-01-preview' = {
  scope: search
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

resource searchRbac 'Microsoft.Authorization/roleAssignments@2022-04-01' = [
  for ra in roleAssignments: {
    name: guid(search.id, ra.principalId, ra.roleDefinitionId)
    scope: search
    properties: {
      principalId: ra.principalId
      roleDefinitionId: subscriptionResourceId('Microsoft.Authorization/roleDefinitions', ra.roleDefinitionId)
      principalType: ra.principalType
    }
  }
]

output searchServiceId string = search.id
output searchServiceName string = search.name
output searchEndpoint string = 'https://${search.name}.search.windows.net'
output searchPrincipalId string = search.identity.principalId
