"use client";

import { createTheme } from "@mui/material/styles";

export const theme = createTheme({
  palette: {
    mode: "light",
    primary: { main: "#00304C" }, // GSK-style deep navy — replace with brand token before prod
    secondary: { main: "#00857C" },
    error: { main: "#C4262E" },
    warning: { main: "#B76E00" },
    success: { main: "#2E7D32" },
    background: { default: "#F4F6F8" },
  },
  shape: { borderRadius: 8 },
  typography: {
    fontFamily: '"Segoe UI", Roboto, "Helvetica Neue", Arial, sans-serif',
  },
});
