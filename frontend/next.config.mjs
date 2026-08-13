/** @type {import('next').NextConfig} */
const nextConfig = {
  reactStrictMode: true,
  poweredByHeader: false,
  // No `output: "standalone"` — Azure Static Web Apps' Next.js hybrid
  // rendering support (see infrastructure/bicep/modules/frontend-delivery.bicep)
  // runs its own build/adapter detection against a standard Next.js build.
  async headers() {
    return [
      {
        source: "/:path*",
        headers: [
          { key: "X-Content-Type-Options", value: "nosniff" },
          { key: "X-Frame-Options", value: "DENY" },
          { key: "Referrer-Policy", value: "strict-origin-when-cross-origin" },
          {
            key: "Content-Security-Policy",
            value:
              "default-src 'self'; connect-src 'self' https://*.azurewebsites.net https://*.azure-api.net https://login.microsoftonline.com; frame-src https://login.microsoftonline.com; img-src 'self' data:; style-src 'self' 'unsafe-inline'; script-src 'self'",
          },
        ],
      },
    ];
  },
};

export default nextConfig;
