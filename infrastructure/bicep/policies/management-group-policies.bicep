// ============================================================================
// Management Group Governance — GSK Enterprise AI Platform
// Scope: Management Group (parentMgmtGroupId provided by platform team)
// Enforces the Zero-Trust / GxP guardrails required before any subscription
// under this management group may host platform workloads.
// Deploy with:
//   az deployment mg create --management-group-id <mgId> --location uksouth \
//     --template-file management-group-policies.bicep
// ============================================================================
targetScope = 'managementGroup'

@description('Management group ID this policy set is assigned to')
param managementGroupId string = 'f925cb5d-7c65-4b54-a7b0-b29866a47797'

@description('Allowed Azure regions for all resources under this management group')
param allowedLocations array = [
  'uksouth'
  'ukwest'
]

var builtInPolicies = {
  allowedLocations: '/providers/Microsoft.Authorization/policyDefinitions/e56962a6-4747-49cd-b67b-bf8b01975c4c'
  denyPublicIpOnNic: '/providers/Microsoft.Authorization/policyDefinitions/83a86a26-fd1f-447c-b59d-e51f44264114'
  requireStorageHttps: '/providers/Microsoft.Authorization/policyDefinitions/404c3081-a854-4457-ae30-26a93ef643f9'
  denyStoragePublicAccess: '/providers/Microsoft.Authorization/policyDefinitions/34c877ad-507e-4c82-993e-3452a6e0ad3c'
  requireSqlAdEntraOnly: '/providers/Microsoft.Authorization/policyDefinitions/abda6d70-9778-44e7-84a8-06713e6db027'
  auditKeyVaultPrivateEndpoint: '/providers/Microsoft.Authorization/policyDefinitions/ac673a9a-f77d-4846-b2d8-a57f8e1c01d4'
  requireTlsWebApp: '/providers/Microsoft.Authorization/policyDefinitions/f0e6e85b-9b9f-4a4b-b67b-f730d42f1b0c'
  cognitiveServicesDisablePublicNetwork: '/providers/Microsoft.Authorization/policyDefinitions/0725b4dd-7e76-479c-a735-68e7ee23d5ca'
  requireManagedIdentity: '/providers/Microsoft.Authorization/policyDefinitions/0da106f2-4ca3-48e8-bc85-c638fe6aea8f'
  appInsightsAudit: '/providers/Microsoft.Authorization/policyDefinitions/34f95f76-5386-4de7-b824-0d8478470c9d'
  requireResourceLogsKeyVault: '/providers/Microsoft.Authorization/policyDefinitions/951af2fa-529b-416e-ab6e-066fd85ac457'
}

resource paAllowedLocations 'Microsoft.Authorization/policyAssignments@2022-06-01' = {
  name: 'pa-allowed-locations'
  properties: {
    displayName: 'GSK EAIP - Allowed regions (UK South / UK West only)'
    policyDefinitionId: builtInPolicies.allowedLocations
    parameters: {
      listOfAllowedLocations: {
        value: allowedLocations
      }
    }
    enforcementMode: 'Default'
  }
}

resource paDenyPublicIp 'Microsoft.Authorization/policyAssignments@2022-06-01' = {
  name: 'pa-deny-public-ip-nic'
  properties: {
    displayName: 'GSK EAIP - Deny public IP addresses on NICs (Zero Trust)'
    policyDefinitionId: builtInPolicies.denyPublicIpOnNic
    enforcementMode: 'Default'
  }
}

resource paStorageHttps 'Microsoft.Authorization/policyAssignments@2022-06-01' = {
  name: 'pa-storage-https-only'
  properties: {
    displayName: 'GSK EAIP - Storage accounts must require secure transfer'
    policyDefinitionId: builtInPolicies.requireStorageHttps
    enforcementMode: 'Default'
  }
}

resource paDenyStoragePublic 'Microsoft.Authorization/policyAssignments@2022-06-01' = {
  name: 'pa-deny-storage-public'
  properties: {
    displayName: 'GSK EAIP - Deny public network access on Storage'
    policyDefinitionId: builtInPolicies.denyStoragePublicAccess
    enforcementMode: 'Default'
  }
}

resource paCognitiveNoPublic 'Microsoft.Authorization/policyAssignments@2022-06-01' = {
  name: 'pa-cognitive-no-public'
  properties: {
    displayName: 'GSK EAIP - Cognitive Services (AI Foundry/OpenAI) disable public network access'
    policyDefinitionId: builtInPolicies.cognitiveServicesDisablePublicNetwork
    enforcementMode: 'Default'
  }
}

resource paRequireManagedIdentity 'Microsoft.Authorization/policyAssignments@2022-06-01' = {
  name: 'pa-require-managed-identity'
  properties: {
    displayName: 'GSK EAIP - Require Managed Identity on compute resources'
    policyDefinitionId: builtInPolicies.requireManagedIdentity
    enforcementMode: 'Default'
  }
}

resource paKeyVaultLogs 'Microsoft.Authorization/policyAssignments@2022-06-01' = {
  name: 'pa-keyvault-resource-logs'
  properties: {
    displayName: 'GSK EAIP - Key Vault must have diagnostic/resource logs enabled (21 CFR Part 11 audit trail)'
    policyDefinitionId: builtInPolicies.requireResourceLogsKeyVault
    enforcementMode: 'Default'
  }
}

resource paAppInsightsAudit 'Microsoft.Authorization/policyAssignments@2022-06-01' = {
  name: 'pa-app-insights-audit'
  properties: {
    displayName: 'GSK EAIP - Audit App Insights configured for App Services / Container Apps'
    policyDefinitionId: builtInPolicies.appInsightsAudit
    enforcementMode: 'DoNotEnforce'
  }
}

output policyAssignmentIds array = [
  paAllowedLocations.id
  paDenyPublicIp.id
  paStorageHttps.id
  paDenyStoragePublic.id
  paCognitiveNoPublic.id
  paRequireManagedIdentity.id
  paKeyVaultLogs.id
  paAppInsightsAudit.id
]
