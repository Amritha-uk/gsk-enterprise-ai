// ============================================================================
// Container Apps Module — VNet-integrated Container Apps Environment hosting
// the FastAPI backend and the LangGraph agents worker. Internal ingress only
// (APIM is the sole public entry point). Scales on HTTP concurrency + Service
// Bus queue depth (KEDA).
// ============================================================================

@description('Deployment location')
param location string

param containerAppsEnvName string
param backendAppName string
param agentsAppName string
param containerAppsSubnetId string
param logAnalyticsCustomerId string

@secure()
param logAnalyticsSharedKey string

param appInsightsConnectionString string
param acrLoginServer string
param uamiBackendResourceId string
param uamiBackendClientId string
param uamiAgentsResourceId string
param uamiAgentsClientId string
param keyVaultUri string
param serviceBusNamespace string
param eventGridTopicEndpoint string
param openAiEndpoint string
param aiSearchEndpoint string
param cosmosEndpoint string

@description('Reviewer-notification Logic App HTTP trigger callback URL (workflows/logic-apps/reviewer-notification-workflow.json) — best-effort notification only; the Service Bus queue is the durable record')
@secure()
param reviewerNotificationWebhookUrl string = ''

@description('Placeholder image; CI/CD pipeline pushes real tags on each deploy')
param backendImage string = 'mcr.microsoft.com/k8se/quickstart:latest'

@description('Placeholder image; CI/CD pipeline pushes real tags on each deploy')
param agentsImage string = 'mcr.microsoft.com/k8se/quickstart:latest'

@description('Environment name: dev, test, uat, prod')
param environment string

@description('Tags applied to Container Apps resources')
param tags object

var minReplicasBackend = environment == 'prod' ? 3 : 1
var maxReplicasBackend = environment == 'prod' ? 20 : 5
var minReplicasAgents = environment == 'prod' ? 2 : 1
var maxReplicasAgents = environment == 'prod' ? 30 : 5

resource containerAppsEnv 'Microsoft.App/managedEnvironments@2024-03-01' = {
  name: containerAppsEnvName
  location: location
  tags: tags
  properties: {
    vnetConfiguration: {
      infrastructureSubnetId: containerAppsSubnetId
      internal: true
    }
    appLogsConfiguration: {
      destination: 'log-analytics'
      logAnalyticsConfiguration: {
        customerId: logAnalyticsCustomerId
        sharedKey: logAnalyticsSharedKey
      }
    }
    zoneRedundant: environment == 'prod'
    workloadProfiles: [
      {
        name: 'Consumption'
        workloadProfileType: 'Consumption'
      }
    ]
  }
}

resource backendApp 'Microsoft.App/containerApps@2024-03-01' = {
  name: backendAppName
  location: location
  tags: tags
  identity: {
    type: 'UserAssigned'
    userAssignedIdentities: {
      '${uamiBackendResourceId}': {}
    }
  }
  properties: {
    managedEnvironmentId: containerAppsEnv.id
    configuration: {
      activeRevisionsMode: 'Multiple'
      ingress: {
        external: false
        targetPort: 8000
        transport: 'auto'
        allowInsecure: false
      }
      registries: [
        {
          server: acrLoginServer
          identity: uamiBackendResourceId
        }
      ]
      dapr: {
        enabled: false
      }
    }
    template: {
      containers: [
        {
          name: 'backend'
          image: backendImage
          resources: {
            cpu: json('1.0')
            memory: '2Gi'
          }
          env: [
            { name: 'AZURE_CLIENT_ID', value: uamiBackendClientId }
            { name: 'AZURE_KEY_VAULT_URI', value: keyVaultUri }
            { name: 'AZURE_SERVICE_BUS_NAMESPACE', value: serviceBusNamespace }
            { name: 'AZURE_OPENAI_ENDPOINT', value: openAiEndpoint }
            { name: 'AZURE_AI_SEARCH_ENDPOINT', value: aiSearchEndpoint }
            { name: 'AZURE_COSMOS_ENDPOINT', value: cosmosEndpoint }
            { name: 'APPLICATIONINSIGHTS_CONNECTION_STRING', value: appInsightsConnectionString }
            { name: 'ENVIRONMENT', value: environment }
          ]
          probes: [
            {
              type: 'Liveness'
              httpGet: { path: '/health/live', port: 8000 }
              initialDelaySeconds: 10
              periodSeconds: 15
            }
            {
              type: 'Readiness'
              httpGet: { path: '/health/ready', port: 8000 }
              initialDelaySeconds: 5
              periodSeconds: 10
            }
          ]
        }
      ]
      scale: {
        minReplicas: minReplicasBackend
        maxReplicas: maxReplicasBackend
        rules: [
          {
            name: 'http-concurrency-scale'
            http: {
              metadata: {
                concurrentRequests: '50'
              }
            }
          }
        ]
      }
    }
  }
}

resource agentsApp 'Microsoft.App/containerApps@2024-03-01' = {
  name: agentsAppName
  location: location
  tags: tags
  identity: {
    type: 'UserAssigned'
    userAssignedIdentities: {
      '${uamiAgentsResourceId}': {}
    }
  }
  properties: {
    managedEnvironmentId: containerAppsEnv.id
    configuration: {
      // No ingress: the agents worker is a Service Bus queue consumer with
      // no HTTP server (see agents/src/worker.py) — a documented Container
      // Apps "background processing" topology. KEDA scales it purely off
      // queue depth below; Container Apps monitors the container process
      // itself since there is no listening port for a probe to hit.
      activeRevisionsMode: 'Multiple'
      registries: [
        {
          server: acrLoginServer
          identity: uamiAgentsResourceId
        }
      ]
      secrets: [
        {
          name: 'reviewer-notification-webhook-url'
          value: reviewerNotificationWebhookUrl
        }
      ]
    }
    template: {
      containers: [
        {
          name: 'agents-worker'
          image: agentsImage
          resources: {
            cpu: json('2.0')
            memory: '4Gi'
          }
          env: [
            { name: 'AZURE_CLIENT_ID', value: uamiAgentsClientId }
            { name: 'AZURE_KEY_VAULT_URI', value: keyVaultUri }
            { name: 'AZURE_SERVICE_BUS_NAMESPACE', value: serviceBusNamespace }
            { name: 'AZURE_OPENAI_ENDPOINT', value: openAiEndpoint }
            { name: 'AZURE_AI_SEARCH_ENDPOINT', value: aiSearchEndpoint }
            { name: 'AZURE_COSMOS_ENDPOINT', value: cosmosEndpoint }
            { name: 'APPLICATIONINSIGHTS_CONNECTION_STRING', value: appInsightsConnectionString }
            { name: 'ENVIRONMENT', value: environment }
            { name: 'REVIEWER_NOTIFICATION_WEBHOOK_URL', secretRef: 'reviewer-notification-webhook-url' }
          ]
        }
      ]
      scale: {
        minReplicas: minReplicasAgents
        maxReplicas: maxReplicasAgents
        rules: [
          {
            name: 'servicebus-queue-scale'
            custom: {
              type: 'azure-servicebus'
              metadata: {
                queueName: 'q-agent-workflow-triggered'
                namespace: serviceBusNamespace
                messageCount: '5'
              }
              // `identity` authenticates the KEDA azure-servicebus scaler via this
              // Container App's user-assigned identity (no connection-string secret).
              // Bicep's shipped CustomScaleRule type omits this documented ARM
              // property, so the linter flags it — safe to ignore (see
              // https://aka.ms/bicep-type-issues); confirm with `az bicep build`
              // against the live ARM schema before first deployment.
              identity: uamiAgentsResourceId
            }
          }
        ]
      }
    }
  }
}

output containerAppsEnvId string = containerAppsEnv.id
output backendAppFqdn string = backendApp.properties.configuration.ingress.fqdn
output backendAppId string = backendApp.id
output agentsAppId string = agentsApp.id
