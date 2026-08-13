// ============================================================================
// Azure Cache for Redis — session cache, LangGraph short-term memory cache,
// rate-limiting counters, idempotency keys.
// ============================================================================

@description('Deployment location')
param location string

param redisName string
param privateEndpointsSubnetId string
param privateDnsZoneId string
param logAnalyticsId string

@description('SKU: Basic, Standard, Premium')
param skuName string = 'Premium'

@description('SKU family: C (Basic/Standard) or P (Premium)')
param skuFamily string = 'P'

@description('SKU capacity')
param skuCapacity int = 1

@description('Tags applied to Redis resources')
param tags object

resource redis 'Microsoft.Cache/redis@2024-03-01' = {
  name: redisName
  location: location
  tags: tags
  properties: {
    sku: {
      name: skuName
      family: skuFamily
      capacity: skuCapacity
    }
    minimumTlsVersion: '1.2'
    publicNetworkAccess: 'Disabled'
    redisConfiguration: {
      'aad-enabled': 'true'
    }
    disableAccessKeyAuthentication: true
  }
}

resource privateEndpoint 'Microsoft.Network/privateEndpoints@2023-11-01' = {
  name: 'pe-${redisName}'
  location: location
  tags: tags
  properties: {
    subnet: {
      id: privateEndpointsSubnetId
    }
    privateLinkServiceConnections: [
      {
        name: 'plsc-${redisName}'
        properties: {
          privateLinkServiceId: redis.id
          groupIds: ['redisCache']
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
        name: 'redis'
        properties: {
          privateDnsZoneId: privateDnsZoneId
        }
      }
    ]
  }
}

resource diagnostics 'Microsoft.Insights/diagnosticSettings@2021-05-01-preview' = {
  scope: redis
  name: 'diag-audit-trail'
  properties: {
    workspaceId: logAnalyticsId
    metrics: [
      { category: 'AllMetrics', enabled: true }
    ]
  }
}

output redisId string = redis.id
output redisHostName string = redis.properties.hostName
output redisSslPort int = redis.properties.sslPort
