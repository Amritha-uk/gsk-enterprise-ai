"use client";

import Box from "@mui/material/Box";
import Button from "@mui/material/Button";
import Typography from "@mui/material/Typography";
import { AuthenticatedTemplate, UnauthenticatedTemplate, useMsal } from "@azure/msal-react";

import { AppShell } from "@/components/layout/AppShell";
import { loginRequest } from "@/lib/auth/msal-config";

export function ProtectedPage({ children }: { children: React.ReactNode }) {
  const { instance } = useMsal();

  return (
    <>
      <AuthenticatedTemplate>
        <AppShell>{children}</AppShell>
      </AuthenticatedTemplate>
      <UnauthenticatedTemplate>
        <Box
          sx={{
            display: "flex",
            flexDirection: "column",
            alignItems: "center",
            justifyContent: "center",
            height: "100vh",
            gap: 2,
          }}
        >
          <Typography variant="h4">GSK Enterprise AI Platform</Typography>
          <Typography color="text.secondary">Sign in with your GSK Entra ID account to continue.</Typography>
          <Button variant="contained" size="large" onClick={() => instance.loginRedirect(loginRequest)}>
            Sign in with Microsoft
          </Button>
        </Box>
      </UnauthenticatedTemplate>
    </>
  );
}
