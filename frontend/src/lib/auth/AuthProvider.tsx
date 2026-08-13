"use client";

import { MsalProvider } from "@azure/msal-react";
import { EventType, PublicClientApplication } from "@azure/msal-browser";
import { useEffect, useState } from "react";

import { msalConfig } from "@/lib/auth/msal-config";

export function AuthProvider({ children }: { children: React.ReactNode }) {
  const [msalInstance] = useState(() => new PublicClientApplication(msalConfig));
  const [initialized, setInitialized] = useState(false);

  useEffect(() => {
    let active = true;
    msalInstance.initialize().then(() => {
      if (!active) return;
      const account = msalInstance.getActiveAccount();
      if (!account && msalInstance.getAllAccounts().length > 0) {
        msalInstance.setActiveAccount(msalInstance.getAllAccounts()[0]);
      }
      msalInstance.addEventCallback((event) => {
        if (event.eventType === EventType.LOGIN_SUCCESS && event.payload) {
          const account = (event.payload as { account?: unknown }).account;
          if (account) {
            msalInstance.setActiveAccount(account as Parameters<typeof msalInstance.setActiveAccount>[0]);
          }
        }
      });
      setInitialized(true);
    });
    return () => {
      active = false;
    };
  }, [msalInstance]);

  if (!initialized) return null;

  return <MsalProvider instance={msalInstance}>{children}</MsalProvider>;
}
