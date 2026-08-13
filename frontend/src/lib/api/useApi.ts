"use client";

import { useMsal } from "@azure/msal-react";
import { useCallback } from "react";

import { apiFetch } from "@/lib/api/client";

export function useApi() {
  const { instance } = useMsal();

  const call = useCallback(
    <T>(path: string, init?: RequestInit) => apiFetch<T>(instance, path, init),
    [instance],
  );

  return { call };
}
