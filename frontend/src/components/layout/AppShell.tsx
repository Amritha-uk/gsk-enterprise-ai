"use client";

import DashboardIcon from "@mui/icons-material/Dashboard";
import UploadFileIcon from "@mui/icons-material/UploadFile";
import TimelineIcon from "@mui/icons-material/Timeline";
import FactCheckIcon from "@mui/icons-material/FactCheck";
import ChatIcon from "@mui/icons-material/Chat";
import HistoryIcon from "@mui/icons-material/History";
import AssessmentIcon from "@mui/icons-material/Assessment";
import AdminPanelSettingsIcon from "@mui/icons-material/AdminPanelSettings";
import LogoutIcon from "@mui/icons-material/Logout";
import AppBar from "@mui/material/AppBar";
import Avatar from "@mui/material/Avatar";
import Box from "@mui/material/Box";
import Drawer from "@mui/material/Drawer";
import IconButton from "@mui/material/IconButton";
import List from "@mui/material/List";
import ListItemButton from "@mui/material/ListItemButton";
import ListItemIcon from "@mui/material/ListItemIcon";
import ListItemText from "@mui/material/ListItemText";
import Toolbar from "@mui/material/Toolbar";
import Tooltip from "@mui/material/Tooltip";
import Typography from "@mui/material/Typography";
import { useMsal } from "@azure/msal-react";
import Link from "next/link";
import { usePathname } from "next/navigation";

const DRAWER_WIDTH = 240;

const NAV_ITEMS = [
  { href: "/dashboard", label: "Executive Dashboard", icon: <DashboardIcon /> },
  { href: "/documents", label: "Document Upload", icon: <UploadFileIcon /> },
  { href: "/workflows", label: "Agent Execution Timeline", icon: <TimelineIcon /> },
  { href: "/reviewer", label: "Reviewer Portal", icon: <FactCheckIcon /> },
  { href: "/chat", label: "AI Chat", icon: <ChatIcon /> },
  { href: "/audit", label: "Audit Trail", icon: <HistoryIcon /> },
  { href: "/evaluation", label: "Evaluation Dashboard", icon: <AssessmentIcon /> },
  { href: "/admin", label: "Admin Console", icon: <AdminPanelSettingsIcon /> },
];

export function AppShell({ children }: { children: React.ReactNode }) {
  const pathname = usePathname();
  const { instance, accounts } = useMsal();
  const account = accounts[0];

  return (
    <Box sx={{ display: "flex" }}>
      <AppBar position="fixed" sx={{ zIndex: (t) => t.zIndex.drawer + 1 }}>
        <Toolbar sx={{ gap: 2 }}>
          <Typography variant="h6" noWrap sx={{ flexGrow: 1 }}>
            GSK Enterprise AI Platform
          </Typography>
          {account && (
            <>
              <Tooltip title={account.username}>
                <Avatar sx={{ width: 32, height: 32, fontSize: 14 }}>
                  {account.name?.slice(0, 2).toUpperCase() ?? "??"}
                </Avatar>
              </Tooltip>
              <Tooltip title="Sign out">
                <IconButton
                  color="inherit"
                  onClick={() => instance.logoutRedirect()}
                  aria-label="Sign out"
                >
                  <LogoutIcon />
                </IconButton>
              </Tooltip>
            </>
          )}
        </Toolbar>
      </AppBar>
      <Drawer
        variant="permanent"
        sx={{
          width: DRAWER_WIDTH,
          flexShrink: 0,
          [`& .MuiDrawer-paper`]: { width: DRAWER_WIDTH, boxSizing: "border-box" },
        }}
      >
        <Toolbar />
        <List>
          {NAV_ITEMS.map((item) => (
            <ListItemButton
              key={item.href}
              component={Link}
              href={item.href}
              selected={pathname === item.href}
            >
              <ListItemIcon>{item.icon}</ListItemIcon>
              <ListItemText primary={item.label} />
            </ListItemButton>
          ))}
        </List>
      </Drawer>
      <Box component="main" sx={{ flexGrow: 1, p: 3 }}>
        <Toolbar />
        {children}
      </Box>
    </Box>
  );
}
