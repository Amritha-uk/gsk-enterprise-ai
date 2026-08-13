"use client";

import Card from "@mui/material/Card";
import CardContent from "@mui/material/CardContent";
import CardHeader from "@mui/material/CardHeader";
import Grid from "@mui/material/Grid2";
import Link from "@mui/material/Link";
import List from "@mui/material/List";
import ListItem from "@mui/material/ListItem";
import ListItemText from "@mui/material/ListItemText";
import Typography from "@mui/material/Typography";
import useSWR from "swr";

import { ProtectedPage } from "@/components/layout/ProtectedPage";
import { useApi } from "@/lib/api/useApi";

interface PlatformConfig {
  environment: string;
  model_deployment_reasoning: string;
  model_deployment_fast: string;
  model_deployment_embedding: string;
  require_human_approval_for_publish: boolean;
  audit_retention_days: number;
}

function AdminConsoleContent() {
  const { call } = useApi();
  const { data: config } = useSWR<PlatformConfig>("/api/v1/admin/config", (path) => call<PlatformConfig>(path));

  return (
    <>
      <Typography variant="h4" gutterBottom>
        Admin Console
      </Typography>
      <Typography color="text.secondary" sx={{ mb: 3 }}>
        User, role, and access administration is managed in Microsoft Entra ID — this platform is
        Azure-native and does not duplicate identity administration.
      </Typography>

      <Grid container spacing={3}>
        <Grid size={{ xs: 12, md: 6 }}>
          <Card>
            <CardHeader title="Platform Configuration" />
            <CardContent>
              <List dense>
                <ListItem>
                  <ListItemText primary="Environment" secondary={config?.environment ?? "…"} />
                </ListItem>
                <ListItem>
                  <ListItemText
                    primary="Reasoning model deployment"
                    secondary={config?.model_deployment_reasoning ?? "…"}
                  />
                </ListItem>
                <ListItem>
                  <ListItemText primary="Fast model deployment" secondary={config?.model_deployment_fast ?? "…"} />
                </ListItem>
                <ListItem>
                  <ListItemText
                    primary="Embedding model deployment"
                    secondary={config?.model_deployment_embedding ?? "…"}
                  />
                </ListItem>
                <ListItem>
                  <ListItemText
                    primary="Human approval required before publish"
                    secondary={config?.require_human_approval_for_publish ? "Yes" : "No"}
                  />
                </ListItem>
                <ListItem>
                  <ListItemText
                    primary="Audit retention"
                    secondary={config ? `${config.audit_retention_days} days` : "…"}
                  />
                </ListItem>
              </List>
            </CardContent>
          </Card>
        </Grid>

        <Grid size={{ xs: 12, md: 6 }}>
          <Card>
            <CardHeader title="Manage in Azure" />
            <CardContent>
              <List dense>
                <ListItem>
                  <Link href="https://entra.microsoft.com" target="_blank" rel="noopener">
                    Microsoft Entra admin center — users, groups, App Roles
                  </Link>
                </ListItem>
                <ListItem>
                  <Link href="https://portal.azure.com" target="_blank" rel="noopener">
                    Azure Portal — resource groups, cost management, Defender for Cloud
                  </Link>
                </ListItem>
                <ListItem>
                  <Link href="https://oai.azure.com" target="_blank" rel="noopener">
                    Azure AI Foundry — model deployments, content filters
                  </Link>
                </ListItem>
              </List>
            </CardContent>
          </Card>
        </Grid>
      </Grid>
    </>
  );
}

export default function AdminConsolePage() {
  return (
    <ProtectedPage>
      <AdminConsoleContent />
    </ProtectedPage>
  );
}
