"use client";

import { use } from "react";
import Alert from "@mui/material/Alert";
import Box from "@mui/material/Box";
import Chip from "@mui/material/Chip";
import CircularProgress from "@mui/material/CircularProgress";
import Paper from "@mui/material/Paper";
import Stack from "@mui/material/Stack";
import Typography from "@mui/material/Typography";
import useSWR from "swr";

import { ProtectedPage } from "@/components/layout/ProtectedPage";
import { useApi } from "@/lib/api/useApi";
import { WorkflowStatusDto } from "@/types/api";

function StepCard({ step }: { step: WorkflowStatusDto["steps"][number] }) {
  const color = step.succeeded === false ? "error.main" : step.succeeded ? "success.main" : "grey.400";
  return (
    <Paper variant="outlined" sx={{ p: 2, borderLeft: 4, borderLeftColor: color }}>
      <Stack direction="row" justifyContent="space-between">
        <Typography variant="subtitle1" fontWeight={600}>
          {step.agent_name}
        </Typography>
        <Typography variant="caption" color="text.secondary">
          {step.duration_ms ? `${Math.round(step.duration_ms)} ms` : "running…"}
        </Typography>
      </Stack>
      <Typography variant="caption" color="text.secondary" display="block">
        {step.stage} · started {new Date(step.started_at).toLocaleTimeString()}
      </Typography>
      <Typography variant="body2" sx={{ mt: 1, whiteSpace: "pre-wrap" }}>
        {step.output_summary || "(no output recorded)"}
      </Typography>
    </Paper>
  );
}

function WorkflowDetailContent({ workflowId }: { workflowId: string }) {
  const { call } = useApi();
  const { data: workflow, error, isLoading } = useSWR<WorkflowStatusDto>(
    `/api/v1/workflows/${workflowId}`,
    (path) => call<WorkflowStatusDto>(path),
    { refreshInterval: 5000 },
  );

  if (isLoading) return <CircularProgress />;
  if (error || !workflow) return <Alert severity="error">Failed to load workflow {workflowId}</Alert>;

  return (
    <>
      <Typography variant="h4" gutterBottom>
        Workflow {workflow.workflow_id.slice(0, 8)}…
      </Typography>
      <Stack direction="row" spacing={2} sx={{ mb: 3 }}>
        <Chip label={`Stage: ${workflow.current_stage}`} color="primary" />
        {workflow.risk_level && <Chip label={`Risk: ${workflow.risk_level}`} />}
        <Chip label={`Approvals: ${workflow.human_approvals_count}/${workflow.required_approval_count}`} />
      </Stack>
      <Box sx={{ display: "flex", flexDirection: "column", gap: 2 }}>
        {workflow.steps.length === 0 && (
          <Typography color="text.secondary">No agent steps recorded yet.</Typography>
        )}
        {workflow.steps.map((step) => (
          <StepCard key={step.step_id} step={step} />
        ))}
      </Box>
    </>
  );
}

export default function WorkflowDetailPage({ params }: { params: Promise<{ workflowId: string }> }) {
  const { workflowId } = use(params);
  return (
    <ProtectedPage>
      <WorkflowDetailContent workflowId={workflowId} />
    </ProtectedPage>
  );
}
