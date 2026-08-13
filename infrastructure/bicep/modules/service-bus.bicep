// ============================================================================
// Service Bus Module — durable messaging backbone for agent-to-agent handoff
// events and the event-driven ingestion pipeline (decouples producers from
// the LangGraph orchestrator; guarantees at-least-once delivery + DLQ).
// ============================================================================

@description('Deployment location')
param location string

param serviceBusName string
param privateEndpointsSubnetId string
param privateDnsZoneId string
param logAnalyticsId string

@description('Tags applied to Service Bus resources')
param tags object

@description('RBAC assignments: [{ principalId, roleDefinitionId, principalType }]')
param roleAssignments array = []

// Each queue has both a producer and a consumer wired in application code —
// see backend/src/application/handlers/*.py (producers) and
// agents/src/worker.py (consumer of q-agent-workflow-triggered). Fan-out
// pub-sub notifications (audit log, compliance escalation) go through the
// Event Grid custom topic instead (infrastructure/bicep/modules/event-grid.bicep
// + workflows/logic-apps/) — Service Bus Topics were considered here but
// dropped as redundant with that path rather than left unwired.
var queues = [
  { name: 'q-document-ingested', maxDeliveryCount: 5, lockDuration: 'PT5M' }
  { name: 'q-agent-workflow-triggered', maxDeliveryCount: 5, lockDuration: 'PT5M' }
  { name: 'q-human-review-required', maxDeliveryCount: 10, lockDuration: 'PT10M' }
  { name: 'q-publish-approved', maxDeliveryCount: 5, lockDuration: 'PT5M' }
]

resource serviceBus 'Microsoft.ServiceBus/namespaces@2024-01-01' = {
  name: serviceBusName
  location: location
  tags: tags
  sku: {
    name: 'Premium'
    tier: 'Premium'
    capacity: 1
  }
  identity: {
    type: 'SystemAssigned'
  }
  properties: {
    disableLocalAuth: true
    publicNetworkAccess: 'Disabled'
    minimumTlsVersion: '1.2'
    zoneRedundant: true
  }
}

resource serviceBusQueues 'Microsoft.ServiceBus/namespaces/queues@2024-01-01' = [
  for q in queues: {
    parent: serviceBus
    name: q.name
    properties: {
      maxDeliveryCount: q.maxDeliveryCount
      lockDuration: q.lockDuration
      deadLetteringOnMessageExpiration: true
      enablePartitioning: false
      defaultMessageTimeToLive: 'P14D'
    }
  }
]

resource privateEndpoint 'Microsoft.Network/privateEndpoints@2023-11-01' = {
  name: 'pe-${serviceBusName}'
  location: location
  tags: tags
  properties: {
    subnet: {
      id: privateEndpointsSubnetId
    }
    privateLinkServiceConnections: [
      {
        name: 'plsc-${serviceBusName}'
        properties: {
          privateLinkServiceId: serviceBus.id
          groupIds: ['namespace']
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
      { name: 'servicebus', properties: { privateDnsZoneId: privateDnsZoneId } }
    ]
  }
}

resource diagnostics 'Microsoft.Insights/diagnosticSettings@2021-05-01-preview' = {
  scope: serviceBus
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

resource serviceBusRbac 'Microsoft.Authorization/roleAssignments@2022-04-01' = [
  for ra in roleAssignments: {
    name: guid(serviceBus.id, ra.principalId, ra.roleDefinitionId)
    scope: serviceBus
    properties: {
      principalId: ra.principalId
      roleDefinitionId: subscriptionResourceId('Microsoft.Authorization/roleDefinitions', ra.roleDefinitionId)
      principalType: ra.principalType
    }
  }
]

output serviceBusId string = serviceBus.id
output serviceBusName string = serviceBus.name
output serviceBusEndpoint string = serviceBus.properties.serviceBusEndpoint
