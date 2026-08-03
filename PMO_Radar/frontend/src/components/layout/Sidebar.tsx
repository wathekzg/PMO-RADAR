import React from "react";
import {
  Drawer, List, ListItemButton, ListItemIcon, ListItemText,
  Collapse, Typography, Box, Chip, Divider, Tooltip,
} from "@mui/material";
import {
  Dashboard, Assignment, Warning, Science,
  CloudUpload, RocketLaunch, Support, NotificationsActive, Sync,
  ExpandMore, ExpandLess,
  Loop,
  ZoomIn,
  ZoomOut,
  Search,
} from "@mui/icons-material";
import { useNavigate, useLocation } from "react-router-dom";
import { useQuery, useMutation, useQueryClient } from "@tanstack/react-query";
import { fetchAlerts, syncProject } from "../../api/client";
import { PHASE_COLORS } from "../../theme/theme";

const W = 240;

// Ordre officiel des phases SAP Activate
const PHASES = ["DISCOVER", "PREPARE", "EXPLORE", "REALIZE", "DEPLOY", "RUN"] as const;
type Phase = typeof PHASES[number];

type NavItem = {
  label: string;
  path: string;
  icon: React.ReactElement;
};

// Items sans phase, affichés en haut du menu
const TOP_ITEMS: NavItem[] = [
  { label: "General", path: "/", icon: <Dashboard /> },
];

// Items rattachés à chaque phase SAP Activate
const PHASE_ITEMS: Record<Phase, NavItem[]> = {
  DISCOVER: [
    { label: "Discover 1", path: "/discover", icon: <Search /> },
  ],
  PREPARE: [
    { label: "Planning", path: "/planning", icon: <Assignment /> },
    { label: "Governance", path: "/governance", icon: <Assignment /> },
  ],
  EXPLORE: [
    { label: "Functional", path: "/functional", icon: <Assignment /> },
  ],
  REALIZE: [
    { label: "Testing", path: "/testing", icon: <Science /> },
    { label: "Data Migration", path: "/migration", icon: <CloudUpload /> },
  ],
  DEPLOY: [
    { label: "Go-Live", path: "/golive", icon: <RocketLaunch /> },
  ],
  RUN: [
    { label: "Operations", path: "/operations", icon: <Support /> },
  ],
};

// Items transverses (toutes phases), affichés en bas du menu
const GLOBAL_ITEMS: NavItem[] = [
  { label: "Risk Radar", path: "/risks", icon: <Warning /> },
  { label: "Alertes", path: "/alerts", icon: <NotificationsActive /> },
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

  // Trouve la phase active pour l'ouvrir par défaut
  const activePhase = PHASES.find(phase =>
    PHASE_ITEMS[phase].some(item => item.path === pathname)
  );

  const [openPhases, setOpenPhases] = React.useState<Record<Phase, boolean>>(() => {
    const initial = {} as Record<Phase, boolean>;
    PHASES.forEach(phase => { initial[phase] = phase === activePhase; });
    return initial;
  });

  const togglePhase = (phase: Phase) => {
    setOpenPhases(prev => ({ ...prev, [phase]: !prev[phase] }));
  };

  const renderItem = (item: NavItem, pc?: string) => {
    const active = pathname === item.path;
    return (
      <ListItemButton key={item.path} onClick={() => navigate(item.path)}
        selected={active}
        sx={{ borderRadius: 2, mb: 0.3, pl: pc ? 3 : 2,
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
      </ListItemButton>
    );
  };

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

      {/* Items sans phase (ex: Executive) */}
      <List dense sx={{ px: 1 }}>
        {TOP_ITEMS.map(item => renderItem(item))}
      </List>
      <Divider sx={{ mx: 2, my: 0.5 }} />

      {/* Groupes par phase SAP Activate (accordéon) */}
      <List dense sx={{ px: 1, flexGrow: 1, overflowY: "auto" }}>
        {PHASES.map(phase => {
          const items = PHASE_ITEMS[phase];
          const pc = PHASE_COLORS[phase];
          const isOpen = openPhases[phase];
          const hasItems = items.length > 0;
          return (
            <Box key={phase} sx={{ mb: 0.3 }}>
              <ListItemButton
                onClick={() => hasItems && togglePhase(phase)}
                disabled={!hasItems}
                sx={{
                  borderRadius: 2,
                  py: 0.6,
                  opacity: hasItems ? 1 : 0.4,
                  "&:hover": { bgcolor: hasItems ? "rgba(255,255,255,0.04)" : "transparent" },
                }}
              >
                <Box sx={{ width: 8, height: 8, borderRadius: "50%", bgcolor: pc, mr: 1.25, flexShrink: 0 }} />
                <ListItemText
                  primary={phase}
                  primaryTypographyProps={{
                    variant: "caption",
                    fontWeight: 700,
                    letterSpacing: 0.6,
                    color: pc,
                  }}
                />
                {hasItems && (isOpen ? <ExpandLess sx={{ fontSize: 18, color: pc }} /> : <ExpandMore sx={{ fontSize: 18, color: pc }} />)}
              </ListItemButton>
              {hasItems && (
                <Collapse in={isOpen} timeout="auto" unmountOnExit>
                  <Box sx={{ pl: 1.5, borderLeft: `1px solid ${pc}30`, ml: 2.1 }}>
                    {items.map(item => renderItem(item, pc))}
                  </Box>
                </Collapse>
              )}
            </Box>
          );
        })}
      </List>
      <Divider sx={{ mx: 2, my: 0.5 }} />

      {/* Items transverses (toutes phases) */}
      <List dense sx={{ px: 1 }}>
        {GLOBAL_ITEMS.map(item => renderItem(item))}
      </List>
    </Drawer>
  );
};
