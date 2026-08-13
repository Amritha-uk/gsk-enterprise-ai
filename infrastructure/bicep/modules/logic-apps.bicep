// ============================================================================
// Logic Apps Module — deploys the workflow definitions authored in
// workflows/logic-apps/*.json (kept there, not here, so they stay portable
// and reviewable independent of the IaC that deploys them).
//
// - reviewer-notification-workflow: Service Bus-triggered, notifies reviewers
//   and escalates on SLA breach (GxP timeliness requirement).
// - compliance-escalation-workflow: Event Grid-triggered (HTTP request
//   trigger receiving the Event Grid webhook), alerts compliance on rejection.
// ============================================================================

@description('Deployment location')
param location string

@description('Tags applied to Logic Apps resources')
param tags object

@description('Teams incoming webhook URL for reviewer notifications (store the real value in Key Vault and reference it via a deployment script / manual app setting update post-deploy)')
@secure()
param reviewerNotificationsTeamsWebhookUrl string = ''

@description('Compliance team distribution email address')
param complianceTeamEmailAddress string = 'placeholder-compliance@gsk.com'

@description('Resource ID of the Event Grid custom topic that publishes compliance domain events')
param eventGridTopicId string

var reviewerWorkflowDefinition = loadJsonContent('../../../workflows/logic-apps/reviewer-notification-workflow.json')
var complianceWorkflowDefinition = loadJsonContent('../../../workflows/logic-apps/compliance-escalation-workflow.json')

resource reviewerNotificationWorkflow 'Microsoft.Logic/workflows@2019-05-01' = {
  name: 'logic-reviewer-notification'
  location: location
  tags: tags
  identity: {
    type: 'SystemAssigned'
  }
  properties: {
    state: 'Enabled'
    definition: reviewerWorkflowDefinition
    parameters: {
      reviewerNotificationsTeamsWebhookUrl: {
        value: reviewerNotificationsTeamsWebhookUrl
      }
    }
  }
}

resource complianceEscalationWorkflow 'Microsoft.Logic/workflows@2019-05-01' = {
  name: 'logic-compliance-escalation'
  location: location
  tags: tags
  identity: {
    type: 'SystemAssigned'
  }
  properties: {
    state: 'Enabled'
    definition: complianceWorkflowDefinition
    parameters: {
      complianceTeamEmailAddress: {
        value: complianceTeamEmailAddress
      }
    }
  }
}

// Event Grid subscription — routes GSK.EAIP.WorkflowRejected (and any other
// compliance-relevant custom event) to the escalation Logic App's HTTP
// trigger. Co-located here (not in event-grid.bicep) because it needs
// listCallbackUrl() on the *resource*, not just a resourceId.
resource complianceEventSubscription 'Microsoft.EventGrid/topics/eventSubscriptions@2023-12-15-preview' = {
  name: '${last(split(eventGridTopicId, '/'))}/es-compliance-escalation'
  properties: {
    destination: {
      endpointType: 'WebHook'
      properties: {
        endpointUrl: complianceEscalationWorkflow.listCallbackUrl().value
      }
    }
    filter: {
      includedEventTypes: [
        'GSK.EAIP.WorkflowRejected'
      ]
    }
    eventDeliverySchema: 'CloudEventSchemaV1_0'
    retryPolicy: {
      maxDeliveryAttempts: 10
      eventTimeToLiveInMinutes: 1440
    }
  }
}

output reviewerNotificationWorkflowId string = reviewerNotificationWorkflow.id
output complianceEscalationWorkflowId string = complianceEscalationWorkflow.id
@secure()
output reviewerNotificationCallbackUrl string = reviewerNotificationWorkflow.listCallbackUrl().value
