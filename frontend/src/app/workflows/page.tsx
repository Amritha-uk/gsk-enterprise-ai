"use client";

import Chip from "@mui/material/Chip";
import Paper from "@mui/material/Paper";
import Table from "@mui/material/Table";
import TableBody from "@mui/material/TableBody";
import TableCell from "@mui/material/TableCell";
import TableContainer from "@mui/material/TableContainer";
import TableHead from "@mui/material/TableHead";
import TableRow from "@mui/material/TableRow";
import Typography from "@mui/material/Typography";
import useSWR from "swr";
import Link from "next/link";

import { ProtectedPage } from "@/components/layout/ProtectedPage";
import { useApi } from "@/lib/api/useApi";
import { WorkflowStatusDto } from "@/types/api";

const RISK_COLOR: Record<string, "default" | "warning" | "error"> = {
  low: "default",
  medium: "default",
  high: "warning",
  critical: "error",
};

function WorkflowsContent() {
  const { call } = useApi();
  const { data: workflows, isLoading } = useSWR<WorkflowStatusDto[]>(
    "/api/v1/workflows/pending-review",
    (path) => call<WorkflowStatusDto[]>(path),
  );

  return (
    <>
      <Typography variant="h4" gutterBottom>
        Agent Execution Timeline
      </Typography>
      <Typography color="text.secondary" sx={{ mb: 2 }}>
        Workflows currently awaiting Human Approval, in pipeline order Supervisor → … → Reviewer
        Preparation.
      </Typography>
      <TableContainer component={Paper}>
        <Table>
          <TableHead>
            <TableRow>
              <TableCell>Workflow ID</TableCell>
              <TableCell>Document ID</TableCell>
              <TableCell>Stage</TableCell>
              <TableCell>Risk</TableCell>
              <TableCell>Approvals</TableCell>
              <TableCell>Updated</TableCell>
            </TableRow>
          </TableHead>
          <TableBody>
            {isLoading && (
              <TableRow>
                <TableCell colSpan={6}>Loading…</TableCell>
              </TableRow>
            )}
            {workflows?.map((w) => (
              <TableRow key={w.workflow_id} hover>
                <TableCell>
                  <Link href={`/workflows/${w.workflow_id}`}>{w.workflow_id.slice(0, 8)}…</Link>
                </TableCell>
                <TableCell>{w.document_id.slice(0, 8)}…</TableCell>
                <TableCell>{w.current_stage}</TableCell>
                <TableCell>
                  {w.risk_level && (
                    <Chip size="small" label={w.risk_level} color={RISK_COLOR[w.risk_level] ?? "default"} />
                  )}
                </TableCell>
                <TableCell>
                  {w.human_approvals_count} / {w.required_approval_count}
                </TableCell>
                <TableCell>{new Date(w.updated_at).toLocaleString()}</TableCell>
              </TableRow>
            ))}
            {!isLoading && workflows?.length === 0 && (
              <TableRow>
                <TableCell colSpan={6}>No workflows currently pending review.</TableCell>
              </TableRow>
            )}
          </TableBody>
        </Table>
      </TableContainer>
    </>
  );
}

export default function WorkflowsPage() {
  return (
    <ProtectedPage>
      <WorkflowsContent />
    </ProtectedPage>
  );
}
