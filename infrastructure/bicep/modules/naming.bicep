// ============================================================================
// Naming Module — GSK Enterprise AI Platform
// Centralized resource naming so every module derives names the same way.
// Convention: {resourceTypeAbbr}-{namePrefix}-{workload}-{environment}-{region}[-{instance}]
// ============================================================================

@description('Short platform prefix, e.g. gsk-eaip')
param namePrefix string

@description('Environment short code: dev, test, uat, prod')
param environment string

@description('Azure region short code, e.g. uks for UK South')
param regionCode string = 'uks'

var base = '${namePrefix}-${environment}-${regionCode}'
var baseNoDashes = replace(base, '-', '')

output resourceGroupName string = 'rg-${base}'
output vnetName string = 'vnet-${base}'
output logAnalyticsName string = 'log-${base}'
output appInsightsName string = 'appi-${base}'
output keyVaultName string = take('kv-${baseNoDashes}', 24)
output storageAccountName string = take('st${baseNoDashes}', 24)
output cosmosAccountName string = 'cosmos-${base}'
output postgresServerName string = 'psql-${base}'
output redisName string = 'redis-${base}'
output aiFoundryHubName string = 'aih-${base}'
output aiFoundryProjectName string = 'aip-${base}'
output openAiAccountName string = 'oai-${base}'
output aiSearchName string = 'srch-${base}'
output docIntelName string = 'di-${base}'
output serviceBusName string = 'sb-${base}'
output eventGridTopicName string = 'evgt-${base}'
output apimName string = 'apim-${base}'
output containerAppsEnvName string = 'cae-${base}'
output backendAppName string = 'ca-backend-${base}'
output agentsAppName string = 'ca-agents-${base}'
output functionAppName string = 'func-${base}'
output frontDoorName string = 'afd-${base}'
output wafPolicyName string = replace('waf-${base}', '-', '')
output staticWebAppName string = 'swa-${base}'
output uamiBackendName string = 'id-backend-${base}'
output uamiAgentsName string = 'id-agents-${base}'
output uamiFunctionsName string = 'id-functions-${base}'
output acrName string = take('acr${baseNoDashes}', 24)
