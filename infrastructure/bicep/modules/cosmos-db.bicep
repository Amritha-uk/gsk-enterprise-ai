// ============================================================================
// Cosmos DB Module — NoSQL API. Stores agent execution state, workflow
// checkpoints (LangGraph checkpointer), audit events, document metadata.
// ============================================================================

@description('Deployment location')
param location string

param cosmosAccountName string
param privateEndpointsSubnetId string
param privateDnsZoneId string
param logAnalyticsId string

@description('Enable multi-region write for prod DR')
param enableMultiRegion bool = false

@description('Secondary region for prod DR failover')
param secondaryLocation string = 'ukwest'

@description('Tags applied to Cosmos resources')
param tags object

@description('Principal IDs of managed identities granted Cosmos DB Built-in Data Contributor (data-plane RBAC, not ARM RBAC)')
param dataPlaneContributorPrincipalIds array = []

var locations = enableMultiRegion
  ? [
      { locationName: location, failoverPriority: 0, isZoneRedundant: true }
      { locationName: secondaryLocation, failoverPriority: 1, isZoneRedundant: false }
    ]
  : [
      { locationName: location, failoverPriority: 0, isZoneRedundant: true }
    ]

resource cosmos 'Microsoft.DocumentDB/databaseAccounts@2024-05-15' = {
  name: cosmosAccountName
  location: location
  tags: tags
  kind: 'GlobalDocumentDB'
  properties: {
    databaseAccountOfferType: 'Standard'
    consistencyPolicy: {
      defaultConsistencyLevel: 'Session'
    }
    locations: locations
    enableAutomaticFailover: enableMultiRegion
    enableFreeTier: false
    disableLocalAuth: true
    publicNetworkAccess: 'Disabled'
    backupPolicy: {
      type: 'Continuous'
      continuousModeProperties: {
        tier: 'Continuous30Days'
      }
    }
    capabilities: []
  }
}

resource sqlDatabase 'Microsoft.DocumentDB/databaseAccounts/sqlDatabases@2024-05-15' = {
  parent: cosmos
  name: 'gsk-eaip'
  properties: {
    resource: {
      id: 'gsk-eaip'
    }
  }
}

// Partition key paths are snake_case to match the JSON field names produced
// by Python's dataclasses.asdict() in the repositories that write these
// containers (infrastructure/persistence/cosmos_*.py) — a camelCase path
// here would silently never match any document's actual property.
var containers = [
  { name: 'agent-executions', partitionKey: '/workflow_id', ttl: -1 } // individual AgentStep records
  { name: 'workflow-executions', partitionKey: '/workflow_id', ttl: -1 } // business WorkflowExecution aggregate (backend-owned)
  { name: 'workflow-checkpoints', partitionKey: '/thread_id', ttl: -1 } // LangGraph's own checkpointer state (agents-owned)
  { name: 'document-metadata', partitionKey: '/document_id', ttl: -1 }
  { name: 'audit-events', partitionKey: '/entity_id', ttl: 220752000 } // 7 years, GxP retention
  { name: 'evaluation-results', partitionKey: '/run_id', ttl: -1 }
]

resource sqlContainers 'Microsoft.DocumentDB/databaseAccounts/sqlDatabases/containers@2024-05-15' = [
  for c in containers: {
    parent: sqlDatabase
    name: c.name
    properties: {
      resource: {
        id: c.name
        partitionKey: {
          paths: [c.partitionKey]
          kind: 'Hash'
          version: 2
        }
        defaultTtl: c.ttl
        indexingPolicy: {
          indexingMode: 'consistent'
          automatic: true
          includedPaths: [{ path: '/*' }]
        }
      }
    }
  }
]

resource privateEndpoint 'Microsoft.Network/privateEndpoints@2023-11-01' = {
  name: 'pe-${cosmosAccountName}'
  location: location
  tags: tags
  properties: {
    subnet: {
      id: privateEndpointsSubnetId
    }
    privateLinkServiceConnections: [
      {
        name: 'plsc-${cosmosAccountName}'
        properties: {
          privateLinkServiceId: cosmos.id
          groupIds: ['Sql']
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
      {
        name: 'documents'
        properties: {
          privateDnsZoneId: privateDnsZoneId
        }
      }
    ]
  }
}

resource diagnostics 'Microsoft.Insights/diagnosticSettings@2021-05-01-preview' = {
  scope: cosmos
  name: 'diag-audit-trail'
  properties: {
    workspaceId: logAnalyticsId
    logs: [
      { categoryGroup: 'allLogs', enabled: true }
    ]
    metrics: [
      { category: 'Requests', enabled: true }
    ]
  }
}

resource dataContributorRole 'Microsoft.DocumentDB/databaseAccounts/sqlRoleDefinitions@2024-05-15' existing = {
  parent: cosmos
  name: '00000000-0000-0000-0000-000000000002' // built-in Cosmos DB Built-in Data Contributor
}

resource sqlRoleAssignments 'Microsoft.DocumentDB/databaseAccounts/sqlRoleAssignments@2024-05-15' = [
  for principalId in dataPlaneContributorPrincipalIds: {
    parent: cosmos
    name: guid(cosmos.id, principalId, dataContributorRole.id)
    properties: {
      roleDefinitionId: dataContributorRole.id
      principalId: principalId
      scope: cosmos.id
    }
  }
]

output cosmosAccountId string = cosmos.id
output cosmosAccountName string = cosmos.name
output cosmosEndpoint string = cosmos.properties.documentEndpoint
output databaseName string = sqlDatabase.name
