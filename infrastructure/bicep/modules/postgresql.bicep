// ============================================================================
// PostgreSQL Flexible Server Module — relational store for transactional
// domain data (users, roles, review assignments, structured regulatory
// records). VNet-integrated (no public endpoint), Entra ID auth only.
// ============================================================================

@description('Deployment location')
param location string

param postgresServerName string
param postgresSubnetId string
param privateDnsZoneId string
param logAnalyticsId string

@description('Administrator Entra ID group object ID (for AAD-only auth)')
param entraAdminObjectId string

@description('Administrator Entra ID group display name')
param entraAdminPrincipalName string = 'gsk-eaip-db-admins'

@description('SKU name, e.g. Standard_D2ds_v5')
param skuName string = 'Standard_D2ds_v5'

@description('SKU tier')
param skuTier string = 'GeneralPurpose'

@description('Storage size in GB')
param storageSizeGb int = 128

@description('Enable zone-redundant HA (prod only)')
param highAvailability bool = false

@description('PostgreSQL version')
param postgresVersion string = '16'

@description('Tags applied to Postgres resources')
param tags object

resource postgres 'Microsoft.DBforPostgreSQL/flexibleServers@2024-08-01' = {
  name: postgresServerName
  location: location
  tags: tags
  sku: {
    name: skuName
    tier: skuTier
  }
  properties: {
    version: postgresVersion
    network: {
      delegatedSubnetResourceId: postgresSubnetId
      privateDnsZoneArmResourceId: privateDnsZoneId
      publicNetworkAccess: 'Disabled'
    }
    authConfig: {
      activeDirectoryAuth: 'Enabled'
      passwordAuth: 'Disabled'
      tenantId: subscription().tenantId
    }
    storage: {
      storageSizeGB: storageSizeGb
      autoGrow: 'Enabled'
    }
    backup: {
      backupRetentionDays: 35
      geoRedundantBackup: 'Enabled'
    }
    highAvailability: {
      mode: highAvailability ? 'ZoneRedundant' : 'Disabled'
    }
  }
}

resource postgresAadAdmin 'Microsoft.DBforPostgreSQL/flexibleServers/administrators@2024-08-01' = {
  parent: postgres
  name: entraAdminObjectId
  properties: {
    principalName: entraAdminPrincipalName
    principalType: 'Group'
    tenantId: subscription().tenantId
  }
}

resource database 'Microsoft.DBforPostgreSQL/flexibleServers/databases@2024-08-01' = {
  parent: postgres
  name: 'gsk_eaip'
  properties: {
    charset: 'UTF8'
    collation: 'en_US.utf8'
  }
}

resource diagnostics 'Microsoft.Insights/diagnosticSettings@2021-05-01-preview' = {
  scope: postgres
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

output postgresServerId string = postgres.id
output postgresServerName string = postgres.name
output postgresFqdn string = postgres.properties.fullyQualifiedDomainName
output databaseName string = database.name
