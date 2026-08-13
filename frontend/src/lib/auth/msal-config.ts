import { Configuration, LogLevel } from "@azure/msal-browser";

const tenantId = process.env.NEXT_PUBLIC_AZURE_AD_TENANT_ID ?? "";
const clientId = process.env.NEXT_PUBLIC_AZURE_AD_CLIENT_ID ?? "";
const apiAudienceClientId = process.env.NEXT_PUBLIC_API_AUDIENCE_CLIENT_ID ?? "";

export const msalConfig: Configuration = {
  auth: {
    clientId,
    authority: `https://login.microsoftonline.com/${tenantId}`,
    redirectUri: typeof window !== "undefined" ? window.location.origin : undefined,
    postLogoutRedirectUri: "/",
  },
  cache: {
    // sessionStorage (not localStorage) — tokens don't persist across
    // browser restarts, matching the platform's Zero Trust posture.
    cacheLocation: "sessionStorage",
    storeAuthStateInCookie: false,
  },
  system: {
    loggerOptions: {
      loggerCallback: (level, message, containsPii) => {
        if (containsPii) return;
        if (level === LogLevel.Error) console.error(message);
      },
    },
  },
};

// Scope requested for API access tokens — matches the audience APIM
// validates in its validate-jwt policy (infrastructure/bicep/modules/apim.bicep).
export const apiTokenRequest = {
  scopes: [`api://${apiAudienceClientId}/access_as_user`],
};

export const loginRequest = {
  scopes: ["openid", "profile", "email", ...apiTokenRequest.scopes],
};
