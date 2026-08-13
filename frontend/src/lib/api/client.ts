import { IPublicClientApplication, InteractionRequiredAuthError } from "@azure/msal-browser";

import { apiTokenRequest } from "@/lib/auth/msal-config";

const API_BASE_URL = process.env.NEXT_PUBLIC_API_BASE_URL ?? "";

export class ApiError extends Error {
  constructor(
    public status: number,
    public body: unknown,
  ) {
    super(`API request failed with status ${status}`);
  }
}

async function acquireToken(msalInstance: IPublicClientApplication): Promise<string> {
  const account = msalInstance.getActiveAccount();
  if (!account) throw new Error("No active account — user must sign in first");

  try {
    const result = await msalInstance.acquireTokenSilent({ ...apiTokenRequest, account });
    return result.accessToken;
  } catch (error) {
    if (error instanceof InteractionRequiredAuthError) {
      const result = await msalInstance.acquireTokenPopup(apiTokenRequest);
      return result.accessToken;
    }
    throw error;
  }
}

export async function apiFetch<T>(
  msalInstance: IPublicClientApplication,
  path: string,
  init?: RequestInit,
): Promise<T> {
  const token = await acquireToken(msalInstance);
  const correlationId = crypto.randomUUID();

  const response = await fetch(`${API_BASE_URL}${path}`, {
    ...init,
    headers: {
      ...(init?.body && !(init.body instanceof FormData) ? { "Content-Type": "application/json" } : {}),
      Authorization: `Bearer ${token}`,
      "X-Correlation-Id": correlationId,
      ...init?.headers,
    },
  });

  if (!response.ok) {
    let body: unknown = null;
    try {
      body = await response.json();
    } catch {
      // response had no JSON body
    }
    throw new ApiError(response.status, body);
  }

  if (response.status === 204) return undefined as T;
  return (await response.json()) as T;
}
