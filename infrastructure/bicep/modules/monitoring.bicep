// ============================================================================
// Monitoring Module — Log Analytics Workspace + Application Insights
// Central sink for all diagnostic settings; GxP audit trail depends on
// immutable, long-retention logs (retentionInDays configurable per env).
// ============================================================================

@description('Deployment location')
param location string

@description('Log Analytics workspace name')
param logAnalyticsName string

@description('Application Insights name')
param appInsightsName string

@description('Log retention in days (prod should be >= 365 for GxP audit trail)')
param retentionInDays int = 90

@description('Tags applied to monitoring resources')
param tags object

resource logAnalytics 'Microsoft.OperationalInsights/workspaces@2023-09-01' = {
  name: logAnalyticsName
  location: location
  tags: tags
  properties: {
    sku: {
      name: 'PerGB2018'
    }
    retentionInDays: retentionInDays
    features: {
      immediatePurgeDataOn30Days: false
    }
  }
}

resource appInsights 'Microsoft.Insights/components@2020-02-02' = {
  name: appInsightsName
  location: location
  tags: tags
  kind: 'web'
  properties: {
    Application_Type: 'web'
    WorkspaceResourceId: logAnalytics.id
    IngestionMode: 'LogAnalytics'
    publicNetworkAccessForIngestion: 'Enabled'
    publicNetworkAccessForQuery: 'Disabled'
  }
}

resource actionGroup 'Microsoft.Insights/actionGroups@2023-01-01' = {
  name: 'ag-platform-oncall'
  location: 'global'
  tags: tags
  properties: {
    groupShortName: 'gskeaip'
    enabled: true
    emailReceivers: [
      {
        name: 'PlatformOnCall'
        emailAddress: 'placeholder-oncall@gsk.com'
        useCommonAlertSchema: true
      }
    ]
  }
}

resource alertHighErrorRate 'Microsoft.Insights/metricAlerts@2018-03-01' = {
  name: 'alert-backend-high-error-rate'
  location: 'global'
  tags: tags
  properties: {
    severity: 1
    enabled: true
    scopes: [appInsights.id]
    evaluationFrequency: 'PT5M'
    windowSize: 'PT15M'
    criteria: {
      'odata.type': 'Microsoft.Azure.Monitor.SingleResourceMultipleMetricCriteria'
      allOf: [
        {
          name: 'FailedRequestsHigh'
          metricName: 'requests/failed'
          operator: 'GreaterThan'
          threshold: 10
          timeAggregation: 'Total'
          criterionType: 'StaticThresholdCriterion'
        }
      ]
    }
    actions: [
      {
        actionGroupId: actionGroup.id
      }
    ]
  }
}

resource alertAgentWorkflowFailure 'Microsoft.Insights/scheduledQueryRules@2023-03-15-preview' = {
  name: 'alert-agent-workflow-failure'
  location: location
  tags: tags
  properties: {
    displayName: 'Agent Workflow Failure Rate'
    description: 'Fires when LangGraph agent workflows fail above threshold — flags compliance/regulatory pipeline risk'
    severity: 1
    enabled: true
    evaluationFrequency: 'PT5M'
    windowSize: 'PT15M'
    scopes: [logAnalytics.id]
    criteria: {
      allOf: [
        {
          query: 'AppTraces | where Message has "agent_workflow_failed" | summarize count() by bin(TimeGenerated, 5m)'
          timeAggregation: 'Total'
          operator: 'GreaterThan'
          threshold: 3
          failingPeriods: {
            numberOfEvaluationPeriods: 1
            minFailingPeriodsToAlert: 1
          }
        }
      ]
    }
    actions: {
      actionGroups: [actionGroup.id]
    }
  }
}

output logAnalyticsId string = logAnalytics.id
output logAnalyticsCustomerId string = logAnalytics.properties.customerId
@secure()
output logAnalyticsPrimarySharedKey string = logAnalytics.listKeys().primarySharedKey
output appInsightsId string = appInsights.id
output appInsightsConnectionString string = appInsights.properties.ConnectionString
output appInsightsInstrumentationKey string = appInsights.properties.InstrumentationKey
output actionGroupId string = actionGroup.id
