"use client";

import Chip from "@mui/material/Chip";
import LinearProgress from "@mui/material/LinearProgress";
import Paper from "@mui/material/Paper";
import Table from "@mui/material/Table";
import TableBody from "@mui/material/TableBody";
import TableCell from "@mui/material/TableCell";
import TableContainer from "@mui/material/TableContainer";
import TableHead from "@mui/material/TableHead";
import TableRow from "@mui/material/TableRow";
import Typography from "@mui/material/Typography";
import useSWR from "swr";

import { ProtectedPage } from "@/components/layout/ProtectedPage";
import { useApi } from "@/lib/api/useApi";
import { EvaluationSummaryDto } from "@/types/api";

function passRateColor(rate: number): "success" | "warning" | "error" {
  if (rate >= 0.9) return "success";
  if (rate >= 0.75) return "warning";
  return "error";
}

function EvaluationDashboardContent() {
  const { call } = useApi();
  const { data, isLoading } = useSWR<EvaluationSummaryDto>("/api/v1/evaluation/summary", (path) =>
    call<EvaluationSummaryDto>(path),
  );

  return (
    <>
      <Typography variant="h4" gutterBottom>
        Evaluation Dashboard
      </Typography>
      <Typography color="text.secondary" sx={{ mb: 2 }}>
        RAG groundedness, compliance accuracy, and LLM-as-judge evaluation runs (see
        tests/ RAG evaluation harness and deployment CI/CD stage 9).
      </Typography>

      {isLoading && <LinearProgress sx={{ mb: 2 }} />}

      {data && (
        <Typography variant="h6" sx={{ mb: 2 }}>
          Overall pass rate:{" "}
          <Chip label={`${(data.overall_pass_rate * 100).toFixed(1)}%`} color={passRateColor(data.overall_pass_rate)} />
        </Typography>
      )}

      <TableContainer component={Paper}>
        <Table>
          <TableHead>
            <TableRow>
              <TableCell>Suite</TableCell>
              <TableCell>Executed</TableCell>
              <TableCell>Model</TableCell>
              <TableCell>Samples</TableCell>
              <TableCell>Pass Rate</TableCell>
              <TableCell>Triggered By</TableCell>
            </TableRow>
          </TableHead>
          <TableBody>
            {data?.runs.map((run) => (
              <TableRow key={run.run_id} hover>
                <TableCell>{run.suite_name}</TableCell>
                <TableCell>{new Date(run.executed_at).toLocaleString()}</TableCell>
                <TableCell>{run.model_deployment}</TableCell>
                <TableCell>{run.sample_count}</TableCell>
                <TableCell>
                  <Chip size="small" label={`${(run.pass_rate * 100).toFixed(1)}%`} color={passRateColor(run.pass_rate)} />
                </TableCell>
                <TableCell>{run.triggered_by}</TableCell>
              </TableRow>
            ))}
            {data?.runs.length === 0 && (
              <TableRow>
                <TableCell colSpan={6}>No evaluation runs recorded yet.</TableCell>
              </TableRow>
            )}
          </TableBody>
        </Table>
      </TableContainer>
    </>
  );
}

export default function EvaluationDashboardPage() {
  return (
    <ProtectedPage>
      <EvaluationDashboardContent />
    </ProtectedPage>
  );
}
