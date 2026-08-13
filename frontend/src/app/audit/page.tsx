"use client";

import { useState } from "react";
import Button from "@mui/material/Button";
import Paper from "@mui/material/Paper";
import Stack from "@mui/material/Stack";
import Table from "@mui/material/Table";
import TableBody from "@mui/material/TableBody";
import TableCell from "@mui/material/TableCell";
import TableContainer from "@mui/material/TableContainer";
import TableHead from "@mui/material/TableHead";
import TableRow from "@mui/material/TableRow";
import TextField from "@mui/material/TextField";
import Typography from "@mui/material/Typography";

import { ProtectedPage } from "@/components/layout/ProtectedPage";
import { useApi } from "@/lib/api/useApi";
import { AuditEventDto } from "@/types/api";

function AuditTrailContent() {
  const { call } = useApi();
  const [entityId, setEntityId] = useState("");
  const [events, setEvents] = useState<AuditEventDto[] | null>(null);
  const [loading, setLoading] = useState(false);

  async function search() {
    if (!entityId.trim()) return;
    setLoading(true);
    try {
      const result = await call<AuditEventDto[]>(`/api/v1/audit/${entityId}`);
      setEvents(result);
    } finally {
      setLoading(false);
    }
  }

  return (
    <>
      <Typography variant="h4" gutterBottom>
        Audit Trail
      </Typography>
      <Typography color="text.secondary" sx={{ mb: 2 }}>
        Immutable 21 CFR Part 11 audit record — search by document ID or workflow ID.
      </Typography>
      <Stack direction="row" spacing={1} sx={{ mb: 3, maxWidth: 600 }}>
        <TextField
          fullWidth
          label="Entity ID (document or workflow)"
          value={entityId}
          onChange={(e) => setEntityId(e.target.value)}
          onKeyDown={(e) => e.key === "Enter" && search()}
        />
        <Button variant="contained" onClick={search} disabled={loading}>
          Search
        </Button>
      </Stack>

      {events && (
        <TableContainer component={Paper}>
          <Table size="small">
            <TableHead>
              <TableRow>
                <TableCell>Occurred</TableCell>
                <TableCell>Action</TableCell>
                <TableCell>Actor</TableCell>
                <TableCell>Correlation ID</TableCell>
              </TableRow>
            </TableHead>
            <TableBody>
              {events.map((e) => (
                <TableRow key={e.event_id}>
                  <TableCell>{new Date(e.occurred_at).toLocaleString()}</TableCell>
                  <TableCell>{e.action}</TableCell>
                  <TableCell>
                    {e.actor_type}: {e.actor_id}
                  </TableCell>
                  <TableCell>{e.correlation_id ?? "—"}</TableCell>
                </TableRow>
              ))}
              {events.length === 0 && (
                <TableRow>
                  <TableCell colSpan={4}>No audit events found for this entity.</TableCell>
                </TableRow>
              )}
            </TableBody>
          </Table>
        </TableContainer>
      )}
    </>
  );
}

export default function AuditTrailPage() {
  return (
    <ProtectedPage>
      <AuditTrailContent />
    </ProtectedPage>
  );
}
