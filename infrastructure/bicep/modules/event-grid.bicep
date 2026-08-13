// ============================================================================
// Event Grid Module — platform-wide event backbone (Blob upload triggers,
// workflow lifecycle events fanned out to Logic Apps / Functions subscribers).
// ============================================================================

@description('Deployment location')
param location string

param eventGridTopicName string
param privateEndpointsSubnetId string
param privateDnsZoneId string
param logAnalyticsId string

@description('Tags applied to Event Grid resources')
param tags object

resource topic 'Microsoft.EventGrid/topics@2023-12-15-preview' = {
  name: eventGridTopicName
  location: location
  tags: tags
  identity: {
    type: 'SystemAssigned'
  }
  properties: {
    inputSchema: 'CloudEventSchemaV1_0'
    publicNetworkAccess: 'Disabled'
    disableLocalAuth: true
  }
}

resource privateEndpoint 'Microsoft.Network/privateEndpoints@2023-11-01' = {
  name: 'pe-${eventGridTopicName}'
  location: location
  tags: tags
  properties: {
    subnet: {
      id: privateEndpointsSubnetId
    }
    privateLinkServiceConnections: [
      {
        name: 'plsc-${eventGridTopicName}'
        properties: {
          privateLinkServiceId: topic.id
          groupIds: ['topic']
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
      { name: 'eventgrid', properties: { privateDnsZoneId: privateDnsZoneId } }
    ]
  }
}

resource diagnostics 'Microsoft.Insights/diagnosticSettings@2021-05-01-preview' = {
  scope: topic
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

output eventGridTopicId string = topic.id
output eventGridTopicEndpoint string = topic.properties.endpoint
output eventGridTopicName string = topic.name
