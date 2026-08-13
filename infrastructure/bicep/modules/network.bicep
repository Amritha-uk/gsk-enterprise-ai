// ============================================================================
// Network Module — Hub-spoke aligned VNet, subnets, NSGs, Private DNS Zones
// All PaaS ingress goes through Private Endpoints (Zero Trust, no public data plane).
// ============================================================================

@description('Deployment location')
param location string

@description('VNet name')
param vnetName string

@description('Environment tag value')
param environment string

@description('Address space for the VNet')
param addressPrefix string = '10.20.0.0/16'

@description('Tags applied to all network resources')
param tags object

var subnets = [
  {
    name: 'snet-container-apps'
    addressPrefix: '10.20.0.0/23'
    delegation: 'Microsoft.App/environments'
  }
  {
    name: 'snet-functions'
    addressPrefix: '10.20.2.0/24'
    delegation: 'Microsoft.Web/serverFarms'
  }
  {
    name: 'snet-apim'
    addressPrefix: '10.20.3.0/24'
    delegation: ''
  }
  {
    name: 'snet-private-endpoints'
    addressPrefix: '10.20.4.0/23'
    delegation: ''
  }
  {
    name: 'snet-postgres'
    addressPrefix: '10.20.6.0/24'
    delegation: 'Microsoft.DBforPostgreSQL/flexibleServers'
  }
]

resource nsgPrivateEndpoints 'Microsoft.Network/networkSecurityGroups@2023-11-01' = {
  name: 'nsg-private-endpoints-${environment}'
  location: location
  tags: tags
  properties: {
    securityRules: [
      {
        name: 'DenyAllInboundInternet'
        properties: {
          priority: 4096
          direction: 'Inbound'
          access: 'Deny'
          protocol: '*'
          sourcePortRange: '*'
          destinationPortRange: '*'
          sourceAddressPrefix: 'Internet'
          destinationAddressPrefix: '*'
        }
      }
    ]
  }
}

resource nsgApim 'Microsoft.Network/networkSecurityGroups@2023-11-01' = {
  name: 'nsg-apim-${environment}'
  location: location
  tags: tags
  properties: {
    securityRules: [
      {
        name: 'AllowApimManagementEndpoint'
        properties: {
          priority: 100
          direction: 'Inbound'
          access: 'Allow'
          protocol: 'Tcp'
          sourcePortRange: '*'
          destinationPortRange: '3443'
          sourceAddressPrefix: 'ApiManagement'
          destinationAddressPrefix: 'VirtualNetwork'
        }
      }
      {
        name: 'AllowAzureLoadBalancer'
        properties: {
          priority: 110
          direction: 'Inbound'
          access: 'Allow'
          protocol: 'Tcp'
          sourcePortRange: '*'
          destinationPortRange: '6390'
          sourceAddressPrefix: 'AzureLoadBalancer'
          destinationAddressPrefix: 'VirtualNetwork'
        }
      }
    ]
  }
}

resource vnet 'Microsoft.Network/virtualNetworks@2023-11-01' = {
  name: vnetName
  location: location
  tags: tags
  properties: {
    addressSpace: {
      addressPrefixes: [addressPrefix]
    }
    subnets: [
      for s in subnets: {
        name: s.name
        properties: union(
          {
            addressPrefix: s.addressPrefix
            networkSecurityGroup: s.name == 'snet-private-endpoints'
              ? { id: nsgPrivateEndpoints.id }
              : (s.name == 'snet-apim' ? { id: nsgApim.id } : null)
            privateEndpointNetworkPolicies: s.name == 'snet-private-endpoints' ? 'Disabled' : 'Enabled'
          },
          empty(s.delegation)
            ? {}
            : {
                delegations: [
                  {
                    name: 'delegation-${s.name}'
                    properties: {
                      serviceName: s.delegation
                    }
                  }
                ]
              }
        )
      }
    ]
  }
}

var privateDnsZoneNames = [
  'privatelink.vaultcore.azure.net'
  'privatelink.blob.core.windows.net'
  'privatelink.documents.azure.com'
  'privatelink.postgres.database.azure.com'
  'privatelink.redis.cache.windows.net'
  'privatelink.cognitiveservices.azure.com'
  'privatelink.openai.azure.com'
  'privatelink.search.windows.net'
  'privatelink.servicebus.windows.net'
  'privatelink.azurecr.io'
  'privatelink.azconfig.io'
  'privatelink.eventgrid.azure.net'
]

resource privateDnsZones 'Microsoft.Network/privateDnsZones@2020-06-01' = [
  for zoneName in privateDnsZoneNames: {
    name: zoneName
    location: 'global'
    tags: tags
  }
]

resource privateDnsZoneLinks 'Microsoft.Network/privateDnsZones/virtualNetworkLinks@2020-06-01' = [
  for (zoneName, i) in privateDnsZoneNames: {
    parent: privateDnsZones[i]
    name: '${vnetName}-link'
    location: 'global'
    properties: {
      registrationEnabled: false
      virtualNetwork: {
        id: vnet.id
      }
    }
  }
]

output vnetId string = vnet.id
output vnetName string = vnet.name
output containerAppsSubnetId string = '${vnet.id}/subnets/snet-container-apps'
output functionsSubnetId string = '${vnet.id}/subnets/snet-functions'
output apimSubnetId string = '${vnet.id}/subnets/snet-apim'
output privateEndpointsSubnetId string = '${vnet.id}/subnets/snet-private-endpoints'
output postgresSubnetId string = '${vnet.id}/subnets/snet-postgres'

@description('Keyed lookup of private DNS zone resource IDs — use zoneIds.<key> instead of positional array indexing')
output zoneIds object = {
  keyVault: privateDnsZones[0].id
  blob: privateDnsZones[1].id
  cosmos: privateDnsZones[2].id
  postgres: privateDnsZones[3].id
  redis: privateDnsZones[4].id
  cognitiveServices: privateDnsZones[5].id
  openAi: privateDnsZones[6].id
  search: privateDnsZones[7].id
  serviceBus: privateDnsZones[8].id
  acr: privateDnsZones[9].id
  appConfig: privateDnsZones[10].id
  eventGrid: privateDnsZones[11].id
}
