// ============================================================================
// Identity Module — User-Assigned Managed Identities (one per workload)
// No shared identities: least-privilege, auditable, independently rotatable.
// ============================================================================

@description('Deployment location')
param location string

@description('Tags applied to all identity resources')
param tags object

param uamiBackendName string
param uamiAgentsName string
param uamiFunctionsName string

resource uamiBackend 'Microsoft.ManagedIdentity/userAssignedIdentities@2023-01-31' = {
  name: uamiBackendName
  location: location
  tags: tags
}

resource uamiAgents 'Microsoft.ManagedIdentity/userAssignedIdentities@2023-01-31' = {
  name: uamiAgentsName
  location: location
  tags: tags
}

resource uamiFunctions 'Microsoft.ManagedIdentity/userAssignedIdentities@2023-01-31' = {
  name: uamiFunctionsName
  location: location
  tags: tags
}

output backendPrincipalId string = uamiBackend.properties.principalId
output backendClientId string = uamiBackend.properties.clientId
output backendResourceId string = uamiBackend.id

output agentsPrincipalId string = uamiAgents.properties.principalId
output agentsClientId string = uamiAgents.properties.clientId
output agentsResourceId string = uamiAgents.id

output functionsPrincipalId string = uamiFunctions.properties.principalId
output functionsClientId string = uamiFunctions.properties.clientId
output functionsResourceId string = uamiFunctions.id
