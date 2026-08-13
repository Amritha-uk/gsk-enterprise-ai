// Mirrors backend/src/application/dtos/*.py — keep in sync manually; there is
// no shared-codegen step yet (see docs/architecture/api-contract.md for the
// tracked follow-up to generate these from the OpenAPI schema).

export interface DocumentDto {
  document_id: string;
  title: string;
  status: string;
  source_blob_uri: string;
  workflow_id: string | null;
  uploaded_by: string;
  uploaded_at: string;
}

export interface AgentStepDto {
  step_id: string;
  stage: string;
  agent_name: string;
  started_at: string;
  completed_at: string | null;
  succeeded: boolean | null;
  output_summary: string;
  duration_ms: number | null;
}

export interface WorkflowStatusDto {
  workflow_id: string;
  document_id: string;
  current_stage: string;
  risk_level: string | null;
  started_at: string;
  updated_at: string;
  completed_at: string | null;
  human_approvals_count: number;
  required_approval_count: number;
  steps: AgentStepDto[];
}

export interface ReviewAssignmentDto {
  assignment_id: string;
  workflow_id: string;
  reviewer_user_id: string;
  assigned_at: string;
  due_at: string | null;
  decision: string;
  decided_at: string | null;
  comments: string;
}

export interface ChatCitationDto {
  document_id: string;
  source_uri: string;
  score: number;
}

export interface ChatAnswerDto {
  answer: string;
  citations: ChatCitationDto[];
}

export interface EvaluationRunDto {
  run_id: string;
  suite_name: string;
  executed_at: string;
  model_deployment: string;
  sample_count: number;
  pass_count: number;
  pass_rate: number;
  metrics: Record<string, number>;
  triggered_by: string;
}

export interface EvaluationSummaryDto {
  runs: EvaluationRunDto[];
  overall_pass_rate: number;
}

export interface AuditEventDto {
  event_id: string;
  entity_id: string;
  action: string;
  actor_id: string;
  actor_type: string;
  occurred_at: string;
  before_state: Record<string, unknown> | null;
  after_state: Record<string, unknown> | null;
  correlation_id: string | null;
}
