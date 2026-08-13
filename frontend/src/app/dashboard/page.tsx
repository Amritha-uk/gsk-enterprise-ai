"use client";

import Card from "@mui/material/Card";
import CardContent from "@mui/material/CardContent";
import Grid from "@mui/material/Grid2";
import LinearProgress from "@mui/material/LinearProgress";
import Typography from "@mui/material/Typography";
import useSWR from "swr";

import { ProtectedPage } from "@/components/layout/ProtectedPage";
import { useApi } from "@/lib/api/useApi";
import { EvaluationSummaryDto, WorkflowStatusDto } from "@/types/api";

function KpiCard({ label, value, loading }: { label: string; value: string; loading: boolean }) {
  return (
    <Card>
      <CardContent>
        <Typography variant="overline" color="text.secondary">
          {label}
        </Typography>
        {loading ? (
          <LinearProgress sx={{ mt: 2 }} />
        ) : (
          <Typography variant="h4">{value}</Typography>
        )}
      </CardContent>
    </Card>
  );
}

function DashboardContent() {
  const { call } = useApi();
  const { data: pendingReviews, isLoading: loadingPending } = useSWR<WorkflowStatusDto[]>(
    "/api/v1/workflows/pending-review",
    (path) => call<WorkflowStatusDto[]>(path),
  );
  const { data: evaluationSummary, isLoading: loadingEval } = useSWR<EvaluationSummaryDto>(
    "/api/v1/evaluation/summary",
    (path) => call<EvaluationSummaryDto>(path),
  );

  const highRiskPending = pendingReviews?.filter((w) => w.risk_level === "high" || w.risk_level === "critical").length ?? 0;

  return (
    <>
      <Typography variant="h4" gutterBottom>
        Executive Dashboard
      </Typography>
      <Grid container spacing={3} sx={{ mt: 1 }}>
        <Grid size={{ xs: 12, sm: 6, md: 3 }}>
          <KpiCard label="Pending Human Approval" value={String(pendingReviews?.length ?? 0)} loading={loadingPending} />
        </Grid>
        <Grid size={{ xs: 12, sm: 6, md: 3 }}>
          <KpiCard label="High / Critical Risk Pending" value={String(highRiskPending)} loading={loadingPending} />
        </Grid>
        <Grid size={{ xs: 12, sm: 6, md: 3 }}>
          <KpiCard
            label="Evaluation Pass Rate"
            value={evaluationSummary ? `${(evaluationSummary.overall_pass_rate * 100).toFixed(1)}%` : "—"}
            loading={loadingEval}
          />
        </Grid>
        <Grid size={{ xs: 12, sm: 6, md: 3 }}>
          <KpiCard label="Evaluation Runs Tracked" value={String(evaluationSummary?.runs.length ?? 0)} loading={loadingEval} />
        </Grid>
      </Grid>
    </>
  );
}

export default function DashboardPage() {
  return (
    <ProtectedPage>
      <DashboardContent />
    </ProtectedPage>
  );
}
