// ============================================================================
// Azure AI Document Intelligence — OCR / structured extraction for uploaded
// regulatory & clinical source documents (feeds the Retrieval Agent).
// ============================================================================

@description('Deployment location')
param location string

param docIntelName string
param privateEndpointsSubnetId string
param privateDnsZoneId string
param logAnalyticsId string

@description('Tags applied to Document Intelligence resources')
param tags object

@description('RBAC assignments: [{ principalId, roleDefinitionId, principalType }]')
param roleAssignments array = []

resource docIntel 'Microsoft.CognitiveServices/accounts@2024-10-01' = {
  name: docIntelName
  location: location
  tags: tags
  kind: 'FormRecognizer'
  sku: {
    name: 'S0'
  }
  identity: {
    type: 'SystemAssigned'
  }
  properties: {
    customSubDomainName: docIntelName
    publicNetworkAccess: 'Disabled'
    disableLocalAuth: true
    networkAcls: {
      defaultAction: 'Deny'
    }
  }
}

resource privateEndpoint 'Microsoft.Network/privateEndpoints@2023-11-01' = {
  name: 'pe-${docIntelName}'
  location: location
  tags: tags
  properties: {
    subnet: {
      id: privateEndpointsSubnetId
    }
    privateLinkServiceConnections: [
      {
        name: 'plsc-${docIntelName}'
        properties: {
          privateLinkServiceId: docIntel.id
          groupIds: ['account']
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
      { name: 'cognitiveservices', properties: { privateDnsZoneId: privateDnsZoneId } }
    ]
  }
}

resource diagnostics 'Microsoft.Insights/diagnosticSettings@2021-05-01-preview' = {
  scope: docIntel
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

resource docIntelRbac 'Microsoft.Authorization/roleAssignments@2022-04-01' = [
  for ra in roleAssignments: {
    name: guid(docIntel.id, ra.principalId, ra.roleDefinitionId)
    scope: docIntel
    properties: {
      principalId: ra.principalId
      roleDefinitionId: subscriptionResourceId('Microsoft.Authorization/roleDefinitions', ra.roleDefinitionId)
      principalType: ra.principalType
    }
  }
]

output docIntelId string = docIntel.id
output docIntelEndpoint string = docIntel.properties.endpoint
output docIntelName string = docIntel.name
