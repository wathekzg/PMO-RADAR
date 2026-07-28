import React from "react";
import {
  Drawer, List, ListItemButton, ListItemIcon, ListItemText,
  Typography, Box, Chip, Divider, Tooltip,
} from "@mui/material";
import {
  Dashboard, Assignment, Warning, Science,
  CloudUpload, RocketLaunch, Support, NotificationsActive, Sync,
} from "@mui/icons-material";
import { useNavigate, useLocation } from "react-router-dom";
import { useQuery, useMutation, useQueryClient } from "@tanstack/react-query";
import { fetchAlerts, syncProject } from "../../api/client";
import { PHASE_COLORS } from "../../theme/theme";

const W = 240;
const NAV = [
  { label: "Executive",       path: "/",            icon: <Dashboard />,        phase: null },
  { label: "Planning",        path: "/planning",    icon: <Assignment />,       phase: "PREPARE" },
  { label: "Governance",      path: "/governance",  icon: <Assignment />,       phase: "PREPARE" },
  { label: "Risk Radar",      path: "/risks",       icon: <Warning />,          phase: "ALL" },
  { label: "Functional",      path: "/functional",  icon: <Assignment />,       phase: "EXPLORE" },
  { label: "Testing",         path: "/testing",     icon: <Science />,          phase: "REALIZE" },
  { label: "Data Migration",  path: "/migration",   icon: <CloudUpload />,      phase: "REALIZE" },
  { label: "Go-Live",         path: "/golive",      icon: <RocketLaunch />,     phase: "DEPLOY" },
  { label: "Operations",      path: "/operations",  icon: <Support />,          phase: "RUN" },
  { label: "Alertes",         path: "/alerts",      icon: <NotificationsActive />, phase: null },
];

export const Sidebar: React.FC = () => {
  const navigate = useNavigate();
  const { pathname } = useLocation();
  const qc = useQueryClient();
  const { data: alerts = [] } = useQuery({
    queryKey: ["alerts"],
    queryFn: () => fetchAlerts(true),
    refetchInterval: 30_000,
  });
  const syncMutation = useMutation({
    mutationFn: syncProject,
    onSuccess: () => qc.invalidateQueries(),
  });

  return (
    <Drawer variant="permanent" sx={{
      width: W, flexShrink: 0,
      "& .MuiDrawer-paper": {
        width: W, boxSizing: "border-box",
        background: "linear-gradient(180deg,#0A0F1E 0%,#0F172A 100%)",
        borderRight: "1px solid rgba(148,163,184,0.08)",
      },
    }}>
      <Box p={2.5} pb={1}>
        <Typography variant="h5" fontWeight={700} color="primary.main">PMO Radar</Typography>
        <Typography variant="caption" color="text.secondary">SAP Activate Governance</Typography>
      </Box>
      <Divider sx={{ mx: 2, mb: 1 }} />
      <Box px={2} mb={1}>
        <Tooltip title="Re-synchroniser tous les fichiers Excel">
          <ListItemButton onClick={() => syncMutation.mutate()}
            disabled={syncMutation.isPending}
            sx={{ borderRadius: 2, bgcolor: "rgba(0,112,243,0.09)",
                  border: "1px solid rgba(0,112,243,0.18)",
                  "&:hover": { bgcolor: "rgba(0,112,243,0.15)" } }}>
            <ListItemIcon sx={{ minWidth: 32 }}>
              <Sync fontSize="small" sx={{
                color: "primary.main",
                animation: syncMutation.isPending ? "spin 1s linear infinite" : "none",
                "@keyframes spin": { "0%": { transform: "rotate(0deg)" }, "100%": { transform: "rotate(360deg)" } },
              }} />
            </ListItemIcon>
            <ListItemText primary={syncMutation.isPending ? "Sync…" : "Sync Excel"}
              primaryTypographyProps={{ variant: "body2", fontWeight: 600, color: "primary.main" }} />
          </ListItemButton>
        </Tooltip>
      </Box>
      <Divider sx={{ mx: 2, mb: 1 }} />
      <List dense sx={{ px: 1 }}>
        {NAV.map(item => {
          const active = pathname === item.path;
          const pc = item.phase ? PHASE_COLORS[item.phase] : undefined;
          return (
            <ListItemButton key={item.path} onClick={() => navigate(item.path)}
              selected={active}
              sx={{ borderRadius: 2, mb: 0.3,
                "&.Mui-selected": { bgcolor: pc ? `${pc}16` : "rgba(0,112,243,0.12)",
                                    borderLeft: `3px solid ${pc || "#0070F3"}` },
                "&:hover": { bgcolor: "rgba(255,255,255,0.04)" } }}>
              <ListItemIcon sx={{ minWidth: 32, color: active ? pc || "primary.main" : "text.secondary" }}>
                {React.cloneElement(item.icon, { fontSize: "small" })}
              </ListItemIcon>
              <ListItemText primary={item.label}
                primaryTypographyProps={{ variant: "body2",
                  fontWeight: active ? 600 : 400,
                  color: active ? pc || "primary.main" : "text.secondary" }} />
              {item.label === "Alertes" && alerts.length > 0 && (
                <Chip label={alerts.length} size="small" color="error"
                      sx={{ height: 18, fontSize: "0.65rem" }} />
              )}
              {item.phase && (
                <Chip label={item.phase} size="small"
                  sx={{ height: 16, fontSize: "0.6rem",
                        bgcolor: `${PHASE_COLORS[item.phase]}18`,
                        color: PHASE_COLORS[item.phase],
                        border: `1px solid ${PHASE_COLORS[item.phase]}35` }} />
              )}
            </ListItemButton>
          );
        })}
      </List>
    </Drawer>
  );
};
