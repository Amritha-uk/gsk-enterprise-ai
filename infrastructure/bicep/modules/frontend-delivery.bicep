// ============================================================================
// Frontend Delivery Module — Azure Static Web App (Next.js hybrid rendering)
// behind Azure Front Door Premium + WAF. Front Door also fronts APIM so the
// browser only ever talks to one public hostname.
// ============================================================================

@description('Deployment location for the Static Web App (limited region list)')
param staticWebAppLocation string = 'westeurope'

param staticWebAppName string
param frontDoorName string
param wafPolicyName string
param apimGatewayHostname string
param logAnalyticsId string
param tags object

@description('Entra ID tenant ID for SWA auth config')
param tenantId string

@description('Entra ID SPA application (frontend) client ID')
param frontendClientId string

resource staticWebApp 'Microsoft.Web/staticSites@2023-12-01' = {
  name: staticWebAppName
  location: staticWebAppLocation
  tags: tags
  sku: {
    name: 'Standard'
    tier: 'Standard'
  }
  properties: {
    allowConfigFileUpdates: true
    provider: 'GitHub'
    stagingEnvironmentPolicy: 'Enabled'
    enterpriseGradeCdnStatus: 'Disabled' // Front Door handles global CDN/WAF instead
  }
}

resource swaAppSettings 'Microsoft.Web/staticSites/config@2023-12-01' = {
  parent: staticWebApp
  name: 'appsettings'
  properties: {
    AZURE_AD_TENANT_ID: tenantId
    AZURE_AD_CLIENT_ID: frontendClientId
    NEXT_PUBLIC_API_BASE_URL: 'https://${apimGatewayHostname}'
  }
}

resource wafPolicy 'Microsoft.Network/FrontDoorWebApplicationFirewallPolicies@2024-02-01' = {
  name: wafPolicyName
  location: 'global'
  tags: tags
  sku: {
    name: 'Premium_AzureFrontDoor'
  }
  properties: {
    policySettings: {
      enabledState: 'Enabled'
      mode: 'Prevention'
    }
    managedRules: {
      managedRuleSets: [
        { ruleSetType: 'Microsoft_DefaultRuleSet', ruleSetVersion: '2.1', ruleSetAction: 'Block' }
        { ruleSetType: 'Microsoft_BotManagerRuleSet', ruleSetVersion: '1.0' }
      ]
    }
  }
}

resource frontDoorProfile 'Microsoft.Cdn/profiles@2024-02-01' = {
  name: frontDoorName
  location: 'global'
  tags: tags
  sku: {
    name: 'Premium_AzureFrontDoor'
  }
}

resource frontDoorEndpoint 'Microsoft.Cdn/profiles/afdEndpoints@2024-02-01' = {
  parent: frontDoorProfile
  name: 'endpoint-app'
  location: 'global'
  properties: {
    enabledState: 'Enabled'
  }
}

resource originGroupWeb 'Microsoft.Cdn/profiles/originGroups@2024-02-01' = {
  parent: frontDoorProfile
  name: 'og-web'
  properties: {
    loadBalancingSettings: {
      sampleSize: 4
      successfulSamplesRequired: 3
    }
    healthProbeSettings: {
      probePath: '/'
      probeRequestType: 'HEAD'
      probeProtocol: 'Https'
      probeIntervalInSeconds: 60
    }
  }
}

resource originWeb 'Microsoft.Cdn/profiles/originGroups/origins@2024-02-01' = {
  parent: originGroupWeb
  name: 'origin-swa'
  properties: {
    hostName: staticWebApp.properties.defaultHostname
    originHostHeader: staticWebApp.properties.defaultHostname
    httpsPort: 443
    priority: 1
    weight: 1000
  }
}

resource routeWeb 'Microsoft.Cdn/profiles/afdEndpoints/routes@2024-02-01' = {
  parent: frontDoorEndpoint
  name: 'route-web'
  properties: {
    originGroup: {
      id: originGroupWeb.id
    }
    supportedProtocols: ['Https']
    patternsToMatch: ['/*']
    forwardingProtocol: 'HttpsOnly'
    httpsRedirect: 'Enabled'
    linkToDefaultDomain: 'Enabled'
  }
  dependsOn: [
    originWeb
  ]
}

resource securityPolicy 'Microsoft.Cdn/profiles/securityPolicies@2024-02-01' = {
  parent: frontDoorProfile
  name: 'security-policy-waf'
  properties: {
    parameters: {
      type: 'WebApplicationFirewall'
      wafPolicy: {
        id: wafPolicy.id
      }
      associations: [
        {
          domains: [
            { id: frontDoorEndpoint.id }
          ]
          patternsToMatch: ['/*']
        }
      ]
    }
  }
}

resource diagnostics 'Microsoft.Insights/diagnosticSettings@2021-05-01-preview' = {
  scope: frontDoorProfile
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

output staticWebAppId string = staticWebApp.id
output staticWebAppDefaultHostname string = staticWebApp.properties.defaultHostname
output frontDoorEndpointHostname string = frontDoorEndpoint.properties.hostName
