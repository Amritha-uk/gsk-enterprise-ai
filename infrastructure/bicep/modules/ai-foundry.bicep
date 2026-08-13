// ============================================================================
// Azure AI Foundry Module — AI Hub + Project + Azure OpenAI model deployments
// backing the multi-agent LangGraph workflow (Supervisor, Planner, Drafting,
// Verification, Compliance, Risk agents all call these deployments).
// ============================================================================

@description('Deployment location — must support required OpenAI model SKUs')
param location string

param aiFoundryHubName string
param aiFoundryProjectName string
param openAiAccountName string
param storageAccountId string
param keyVaultId string
param appInsightsId string
param privateEndpointsSubnetId string
param privateDnsZoneIdCognitive string
param privateDnsZoneIdOpenAi string
param logAnalyticsId string

@description('Tags applied to AI resources')
param tags object

@description('RBAC assignments on the OpenAI account: [{ principalId, roleDefinitionId, principalType }]')
param openAiRoleAssignments array = []

@description('Model deployments: [{ name, model, version, skuCapacity }]')
param modelDeployments array = [
  { name: 'gpt-4o', model: 'gpt-4o', version: '2024-11-20', skuName: 'GlobalStandard', skuCapacity: 50 }
  { name: 'gpt-4o-mini', model: 'gpt-4o-mini', version: '2024-07-18', skuName: 'GlobalStandard', skuCapacity: 100 }
  { name: 'text-embedding-3-large', model: 'text-embedding-3-large', version: '1', skuName: 'Standard', skuCapacity: 100 }
]

resource openAi 'Microsoft.CognitiveServices/accounts@2024-10-01' = {
  name: openAiAccountName
  location: location
  tags: tags
  kind: 'OpenAI'
  sku: {
    name: 'S0'
  }
  identity: {
    type: 'SystemAssigned'
  }
  properties: {
    customSubDomainName: openAiAccountName
    publicNetworkAccess: 'Disabled'
    disableLocalAuth: true
    networkAcls: {
      defaultAction: 'Deny'
    }
  }
}

@batchSize(1)
resource deployments 'Microsoft.CognitiveServices/accounts/deployments@2024-10-01' = [
  for d in modelDeployments: {
    parent: openAi
    name: d.name
    sku: {
      name: d.skuName
      capacity: d.skuCapacity
    }
    properties: {
      model: {
        format: 'OpenAI'
        name: d.model
        version: d.version
      }
      versionUpgradeOption: 'OnceCurrentVersionExpired'
      raiPolicyName: 'Microsoft.Default'
    }
  }
]

resource peOpenAi 'Microsoft.Network/privateEndpoints@2023-11-01' = {
  name: 'pe-${openAiAccountName}'
  location: location
  tags: tags
  properties: {
    subnet: {
      id: privateEndpointsSubnetId
    }
    privateLinkServiceConnections: [
      {
        name: 'plsc-${openAiAccountName}'
        properties: {
          privateLinkServiceId: openAi.id
          groupIds: ['account']
        }
      }
    ]
  }
}

resource peOpenAiDnsGroup 'Microsoft.Network/privateEndpoints/privateDnsZoneGroups@2023-11-01' = {
  parent: peOpenAi
  name: 'default'
  properties: {
    privateDnsZoneConfigs: [
      { name: 'openai', properties: { privateDnsZoneId: privateDnsZoneIdOpenAi } }
      { name: 'cognitiveservices', properties: { privateDnsZoneId: privateDnsZoneIdCognitive } }
    ]
  }
}

resource diagnostics 'Microsoft.Insights/diagnosticSettings@2021-05-01-preview' = {
  scope: openAi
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

// AI Foundry Hub (Microsoft.MachineLearningServices workspace, kind Hub)
resource aiHub 'Microsoft.MachineLearningServices/workspaces@2024-10-01' = {
  name: aiFoundryHubName
  location: location
  tags: tags
  kind: 'Hub'
  identity: {
    type: 'SystemAssigned'
  }
  properties: {
    friendlyName: 'GSK Enterprise AI Platform Hub'
    storageAccount: storageAccountId
    keyVault: keyVaultId
    applicationInsights: appInsightsId
    publicNetworkAccess: 'Disabled'
    managedNetwork: {
      isolationMode: 'AllowInternetOutbound'
    }
  }
}

resource aiHubOpenAiConnection 'Microsoft.MachineLearningServices/workspaces/connections@2024-10-01' = {
  parent: aiHub
  name: 'aoai-connection'
  properties: {
    category: 'AzureOpenAI'
    target: openAi.properties.endpoint
    authType: 'AAD'
    isSharedToAll: true
    metadata: {
      ApiType: 'Azure'
      ResourceId: openAi.id
    }
  }
}

resource aiProject 'Microsoft.MachineLearningServices/workspaces@2024-10-01' = {
  name: aiFoundryProjectName
  location: location
  tags: tags
  kind: 'Project'
  identity: {
    type: 'SystemAssigned'
  }
  properties: {
    friendlyName: 'GSK Clinical Regulatory Intelligence'
    hubResourceId: aiHub.id
    publicNetworkAccess: 'Disabled'
  }
}

resource openAiRbac 'Microsoft.Authorization/roleAssignments@2022-04-01' = [
  for ra in openAiRoleAssignments: {
    name: guid(openAi.id, ra.principalId, ra.roleDefinitionId)
    scope: openAi
    properties: {
      principalId: ra.principalId
      roleDefinitionId: subscriptionResourceId('Microsoft.Authorization/roleDefinitions', ra.roleDefinitionId)
      principalType: ra.principalType
    }
  }
]

output openAiAccountId string = openAi.id
output openAiEndpoint string = openAi.properties.endpoint
output openAiAccountName string = openAi.name
output aiHubId string = aiHub.id
output aiProjectId string = aiProject.id
output aiProjectName string = aiProject.name
output deployedModelNames array = [for d in modelDeployments: d.name]
