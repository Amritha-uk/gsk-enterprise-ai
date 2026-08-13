// ============================================================================
// API Management Module — sole public entry point for backend APIs.
// Premium tier (VNet-injected, internal mode) fronted by Front Door + WAF.
// Enforces Entra ID JWT validation, rate limiting, and request/response
// audit logging at the gateway before traffic reaches Container Apps.
// ============================================================================

@description('Deployment location')
param location string

param apimName string
param apimSubnetId string
param logAnalyticsId string
param appInsightsId string
param appInsightsInstrumentationKey string

@description('Publisher email for APIM')
param publisherEmail string = 'platform-team@gsk.com'

@description('Publisher name for APIM')
param publisherName string = 'GSK Enterprise AI Platform'

@description('SKU: Developer (non-prod) or Premium (prod, VNet + multi-region)')
param skuName string = 'Premium'

@description('SKU capacity (scale units)')
param skuCapacity int = 1

@description('Tenant ID for Entra ID JWT validation policy')
param tenantId string

@description('Entra ID API application (audience) client ID')
param apiAudienceClientId string

@description('Tags applied to APIM')
param tags object

resource apim 'Microsoft.ApiManagement/service@2024-05-01' = {
  name: apimName
  location: location
  tags: tags
  sku: {
    name: skuName
    capacity: skuCapacity
  }
  identity: {
    type: 'SystemAssigned'
  }
  properties: {
    publisherEmail: publisherEmail
    publisherName: publisherName
    virtualNetworkType: 'Internal'
    virtualNetworkConfiguration: {
      subnetResourceId: apimSubnetId
    }
    publicNetworkAccess: 'Enabled'
    customProperties: {
      'Microsoft.WindowsAzure.ApiManagement.Gateway.Security.Protocols.Tls10': 'False'
      'Microsoft.WindowsAzure.ApiManagement.Gateway.Security.Protocols.Tls11': 'False'
      'Microsoft.WindowsAzure.ApiManagement.Gateway.Security.Ciphers.TripleDes168': 'False'
    }
  }
}

resource loggerAppInsights 'Microsoft.ApiManagement/service/loggers@2024-05-01' = {
  parent: apim
  name: 'appinsights-logger'
  properties: {
    loggerType: 'applicationInsights'
    resourceId: appInsightsId
    credentials: {
      instrumentationKey: appInsightsInstrumentationKey
    }
  }
}

resource diagnosticSettingsApim 'Microsoft.ApiManagement/service/diagnostics@2024-05-01' = {
  parent: apim
  name: 'applicationinsights'
  properties: {
    alwaysLog: 'allErrors'
    loggerId: loggerAppInsights.id
    sampling: {
      samplingType: 'fixed'
      percentage: 100
    }
    logClientIp: true
    verbosity: 'information'
    httpCorrelationProtocol: 'W3C'
  }
}

resource apiProductBackend 'Microsoft.ApiManagement/service/products@2024-05-01' = {
  parent: apim
  name: 'gsk-eaip-backend'
  properties: {
    displayName: 'GSK EAIP Backend API'
    description: 'Clinical Regulatory Intelligence backend API — requires Entra ID OAuth2 token'
    subscriptionRequired: true
    approvalRequired: true
    state: 'published'
  }
}

resource globalJwtValidationPolicy 'Microsoft.ApiManagement/service/policies@2024-05-01' = {
  parent: apim
  name: 'policy'
  properties: {
    format: 'xml'
    value: '''
<policies>
  <inbound>
    <validate-jwt header-name="Authorization" failed-validation-httpcode="401" require-scheme="Bearer">
      <openid-config url="https://login.microsoftonline.com/${tenantId}/v2.0/.well-known/openid-configuration" />
      <audiences>
        <audience>${apiAudienceClientId}</audience>
      </audiences>
      <issuers>
        <issuer>https://login.microsoftonline.com/${tenantId}/v2.0</issuer>
      </issuers>
    </validate-jwt>
    <rate-limit-by-key calls="300" renewal-period="60" counter-key="@(context.Request.IpAddress)" />
    <set-header name="X-Correlation-Id" exists-action="skip">
      <value>@(context.RequestId.ToString())</value>
    </set-header>
    <base />
  </inbound>
  <backend>
    <base />
  </backend>
  <outbound>
    <base />
  </outbound>
  <on-error>
    <base />
  </on-error>
</policies>
'''
  }
}

resource diagnostics 'Microsoft.Insights/diagnosticSettings@2021-05-01-preview' = {
  scope: apim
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

output apimId string = apim.id
output apimName string = apim.name
output apimGatewayUrl string = apim.properties.gatewayUrl
output apimPrincipalId string = apim.identity.principalId
