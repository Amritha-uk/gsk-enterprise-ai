"use client";

import { useState } from "react";
import Button from "@mui/material/Button";
import Chip from "@mui/material/Chip";
import Dialog from "@mui/material/Dialog";
import DialogActions from "@mui/material/DialogActions";
import DialogContent from "@mui/material/DialogContent";
import DialogTitle from "@mui/material/DialogTitle";
import Snackbar from "@mui/material/Snackbar";
import Stack from "@mui/material/Stack";
import Table from "@mui/material/Table";
import TableBody from "@mui/material/TableBody";
import TableCell from "@mui/material/TableCell";
import TableContainer from "@mui/material/TableContainer";
import TableHead from "@mui/material/TableHead";
import TableRow from "@mui/material/TableRow";
import TextField from "@mui/material/TextField";
import Paper from "@mui/material/Paper";
import Typography from "@mui/material/Typography";
import useSWR from "swr";

import { ProtectedPage } from "@/components/layout/ProtectedPage";
import { ApiError } from "@/lib/api/client";
import { useApi } from "@/lib/api/useApi";
import { WorkflowStatusDto } from "@/types/api";

function ReviewerPortalContent() {
  const { call } = useApi();
  const { data: workflows, mutate, isLoading } = useSWR<WorkflowStatusDto[]>(
    "/api/v1/workflows/pending-review",
    (path) => call<WorkflowStatusDto[]>(path),
  );
  const [rejectTarget, setRejectTarget] = useState<string | null>(null);
  const [rejectReason, setRejectReason] = useState("");
  const [snackbar, setSnackbar] = useState<string | null>(null);

  async function approve(workflowId: string) {
    await call(`/api/v1/workflows/${workflowId}/approve`, { method: "POST" });
    setSnackbar("Approval recorded.");
    mutate();
  }

  async function publish(workflowId: string) {
    try {
      await call(`/api/v1/workflows/${workflowId}/publish`, { method: "POST" });
      setSnackbar("Document published.");
      mutate();
    } catch (err) {
      if (err instanceof ApiError && err.status === 409) {
        setSnackbar("Publish blocked: required human approvals not yet met.");
      } else {
        setSnackbar("Publish failed.");
      }
    }
  }

  async function confirmReject() {
    if (!rejectTarget) return;
    await call(`/api/v1/workflows/${rejectTarget}/reject`, {
      method: "POST",
      body: JSON.stringify({ reason: rejectReason }),
    });
    setRejectTarget(null);
    setRejectReason("");
    setSnackbar("Workflow rejected.");
    mutate();
  }

  return (
    <>
      <Typography variant="h4" gutterBottom>
        Reviewer Portal
      </Typography>
      <TableContainer component={Paper}>
        <Table>
          <TableHead>
            <TableRow>
              <TableCell>Workflow</TableCell>
              <TableCell>Risk</TableCell>
              <TableCell>Approvals</TableCell>
              <TableCell align="right">Actions</TableCell>
            </TableRow>
          </TableHead>
          <TableBody>
            {isLoading && (
              <TableRow>
                <TableCell colSpan={4}>Loading…</TableCell>
              </TableRow>
            )}
            {workflows?.map((w) => (
              <TableRow key={w.workflow_id} hover>
                <TableCell>{w.workflow_id.slice(0, 8)}…</TableCell>
                <TableCell>{w.risk_level && <Chip size="small" label={w.risk_level} />}</TableCell>
                <TableCell>
                  {w.human_approvals_count} / {w.required_approval_count}
                </TableCell>
                <TableCell align="right">
                  <Stack direction="row" spacing={1} justifyContent="flex-end">
                    <Button size="small" variant="outlined" onClick={() => approve(w.workflow_id)}>
                      Approve
                    </Button>
                    <Button size="small" color="error" variant="outlined" onClick={() => setRejectTarget(w.workflow_id)}>
                      Reject
                    </Button>
                    <Button
                      size="small"
                      variant="contained"
                      disabled={w.human_approvals_count < w.required_approval_count}
                      onClick={() => publish(w.workflow_id)}
                    >
                      Publish
                    </Button>
                  </Stack>
                </TableCell>
              </TableRow>
            ))}
            {!isLoading && workflows?.length === 0 && (
              <TableRow>
                <TableCell colSpan={4}>Nothing awaiting your review.</TableCell>
              </TableRow>
            )}
          </TableBody>
        </Table>
      </TableContainer>

      <Dialog open={rejectTarget !== null} onClose={() => setRejectTarget(null)}>
        <DialogTitle>Reject workflow</DialogTitle>
        <DialogContent>
          <TextField
            autoFocus
            fullWidth
            multiline
            minRows={3}
            label="Reason"
            value={rejectReason}
            onChange={(e) => setRejectReason(e.target.value)}
            sx={{ mt: 1 }}
          />
        </DialogContent>
        <DialogActions>
          <Button onClick={() => setRejectTarget(null)}>Cancel</Button>
          <Button color="error" variant="contained" disabled={!rejectReason} onClick={confirmReject}>
            Reject
          </Button>
        </DialogActions>
      </Dialog>

      <Snackbar
        open={snackbar !== null}
        autoHideDuration={4000}
        onClose={() => setSnackbar(null)}
        message={snackbar}
      />
    </>
  );
}

export default function ReviewerPortalPage() {
  return (
    <ProtectedPage>
      <ReviewerPortalContent />
    </ProtectedPage>
  );
}
