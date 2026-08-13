"use client";

import { useState } from "react";
import Alert from "@mui/material/Alert";
import Box from "@mui/material/Box";
import Button from "@mui/material/Button";
import CircularProgress from "@mui/material/CircularProgress";
import Paper from "@mui/material/Paper";
import Stack from "@mui/material/Stack";
import Typography from "@mui/material/Typography";
import UploadFileIcon from "@mui/icons-material/UploadFile";
import { useRouter } from "next/navigation";

import { ProtectedPage } from "@/components/layout/ProtectedPage";
import { useApi } from "@/lib/api/useApi";
import { DocumentDto } from "@/types/api";

function DocumentUploadContent() {
  const { call } = useApi();
  const router = useRouter();
  const [file, setFile] = useState<File | null>(null);
  const [uploading, setUploading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [uploaded, setUploaded] = useState<DocumentDto | null>(null);

  async function handleUpload() {
    if (!file) return;
    setUploading(true);
    setError(null);
    try {
      const formData = new FormData();
      formData.append("file", file);
      const document = await call<DocumentDto>("/api/v1/documents", { method: "POST", body: formData });
      setUploaded(document);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Upload failed");
    } finally {
      setUploading(false);
    }
  }

  async function handleStartWorkflow() {
    if (!uploaded) return;
    const workflow = await call<{ workflow_id: string }>(`/api/v1/workflows/${uploaded.document_id}/start`, {
      method: "POST",
    });
    router.push(`/workflows/${workflow.workflow_id}`);
  }

  return (
    <>
      <Typography variant="h4" gutterBottom>
        Document Upload
      </Typography>
      <Paper sx={{ p: 4, maxWidth: 640 }}>
        <Stack spacing={3}>
          <Box
            component="label"
            sx={{
              border: "2px dashed",
              borderColor: "divider",
              borderRadius: 2,
              p: 4,
              textAlign: "center",
              cursor: "pointer",
            }}
          >
            <UploadFileIcon fontSize="large" color="action" />
            <Typography>{file ? file.name : "Click to select a regulatory source document"}</Typography>
            <input
              type="file"
              hidden
              onChange={(e) => setFile(e.target.files?.[0] ?? null)}
              accept=".pdf,.docx,.txt"
            />
          </Box>

          {error && <Alert severity="error">{error}</Alert>}

          {uploaded && (
            <Alert severity="success">
              Uploaded as document {uploaded.document_id}. Status: {uploaded.status}.
            </Alert>
          )}

          <Stack direction="row" spacing={2}>
            <Button
              variant="contained"
              disabled={!file || uploading}
              onClick={handleUpload}
              startIcon={uploading ? <CircularProgress size={16} /> : <UploadFileIcon />}
            >
              {uploading ? "Uploading…" : "Upload"}
            </Button>
            {uploaded && (
              <Button variant="outlined" onClick={handleStartWorkflow}>
                Start Regulatory Workflow
              </Button>
            )}
          </Stack>
        </Stack>
      </Paper>
    </>
  );
}

export default function DocumentUploadPage() {
  return (
    <ProtectedPage>
      <DocumentUploadContent />
    </ProtectedPage>
  );
}
