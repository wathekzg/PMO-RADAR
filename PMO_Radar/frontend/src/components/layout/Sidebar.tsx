import React, { useState } from "react";
import {
  Drawer, List, ListItemButton, ListItemIcon, ListItemText,
  Typography, Box, Chip, Divider, Tooltip, Collapse,
} from "@mui/material";
import {
  Dashboard, Assignment, Warning, Science, CloudUpload,
  RocketLaunch, Support, NotificationsActive, Sync,
  ExpandLess, ExpandMore, FiberManualRecord,
} from "@mui/icons-material";
import { useNavigate, useLocation } from "react-router-dom";
import { useQuery, useMutation, useQueryClient } from "@tanstack/react-query";
import { fetchAlerts, syncProject } from "../../api/client";
import { PHASE_COLORS } from "../../theme/theme";

const W = 240;

// ── Structure de la sidebar groupée par phase ─────────────────────────────────
interface NavItem {
  label: string;
  path: string;
  icon: React.ReactElement;
}

interface PhaseGroup {
  phase: string;       // clé PHASE_COLORS
  label: string;       // affiché en en-tête
  items: NavItem[];
}

// Items sans phase (hors groupes)
const TOP_ITEMS: NavItem[] = [
  { label: "General", path: "/", icon: <Dashboard /> },
];

const PHASE_GROUPS: PhaseGroup[] = [
  {
    phase: "DISCOVER",
    label: "DISCOVER",
    items: [],   // phase sans pages pour l'instant — affichée vide comme dans l'image
  },
  {
    phase: "PREPARE",
    label: "PREPARE",
    items: [
      { label: "Planning",    path: "/planning",              icon: <Assignment /> },
      { label: "Governance",  path: "/governance/prepare",    icon: <Assignment /> },
    ],
  },
  {
    phase: "EXPLORE",
    label: "EXPLORE",
    items: [
      { label: "Functional",  path: "/functional",            icon: <Assignment /> },
      { label: "Governance",  path: "/governance/explore",    icon: <Assignment /> },
    ],
  },
  {
    phase: "REALIZE",
    label: "REALIZE",
    items: [
      { label: "Testing",        path: "/testing",            icon: <Science /> },
      { label: "Data Migration", path: "/migration",          icon: <CloudUpload /> },
      { label: "Governance",     path: "/governance/realize", icon: <Assignment /> },
    ],
  },
  {
    phase: "DEPLOY",
    label: "DEPLOY",
    items: [
      { label: "Go-Live",    path: "/golive",              icon: <RocketLaunch /> },
      { label: "Governance", path: "/governance/deploy",   icon: <Assignment /> },
    ],
  },
  {
    phase: "RUN",
    label: "RUN",
    items: [
      { label: "Operations",  path: "/operations",  icon: <Support /> },
    ],
  },
];

// Items globaux (toujours visibles, sous les groupes)
const BOTTOM_ITEMS: NavItem[] = [
  { label: "Risk Radar", path: "/risks",   icon: <Warning /> },
  { label: "Alertes",    path: "/alerts",  icon: <NotificationsActive /> },
];

// ── Couleurs phase ────────────────────────────────────────────────────────────
const PC: Record<string, string> = {
  ...PHASE_COLORS,
  DISCOVER: "#64748B",   // gris ardoise pour DISCOVER
};

export const Sidebar: React.FC = () => {
  const navigate  = useNavigate();
  const { pathname } = useLocation();
  const qc = useQueryClient();

  // Chaque groupe commence ouvert
  const [open, setOpen] = useState<Record<string, boolean>>(() =>
    Object.fromEntries(PHASE_GROUPS.map(g => [g.phase, true]))
  );

  const { data: alerts = [] } = useQuery({
    queryKey: ["alerts"],
    queryFn: () => fetchAlerts(true),
    refetchInterval: 30_000,
  });

  const syncMutation = useMutation({
    mutationFn: syncProject,
    onSuccess: () => qc.invalidateQueries(),
  });

  const toggle = (phase: string) =>
    setOpen(prev => ({ ...prev, [phase]: !prev[phase] }));

  const isActive = (path: string) => pathname === path;

  const itemSx = (path: string, color?: string) => ({
    borderRadius: 2,
    mb: 0.2,
    pl: 2.5,
    "&.Mui-selected": {
      bgcolor: color ? `${color}16` : "rgba(0,112,243,0.12)",
      borderLeft: `3px solid ${color || "#0070F3"}`,
    },
    "&:hover": { bgcolor: "rgba(255,255,255,0.04)" },
  });

  return (
    <Drawer
      variant="permanent"
      sx={{
        width: W,
        flexShrink: 0,
        "& .MuiDrawer-paper": {
          width: W,
          boxSizing: "border-box",
          background: "linear-gradient(180deg,#0A0F1E 0%,#0F172A 100%)",
          borderRight: "1px solid rgba(148,163,184,0.08)",
          overflowX: "hidden",
        },
      }}
    >
      {/* ── Logo ─────────────────────────────────────────────────────────── */}
      <Box p={2.5} pb={1}>
        <Typography variant="h5" fontWeight={700} color="primary.main">
          PMO Radar
        </Typography>
        <Typography variant="caption" color="text.secondary">
          SAP Activate Governance
        </Typography>
      </Box>

      <Divider sx={{ mx: 2, mb: 1 }} />

      {/* ── Bouton Sync Excel ─────────────────────────────────────────────── */}
      <Box px={2} mb={1}>
        <Tooltip title="Re-synchroniser tous les fichiers Excel">
          <ListItemButton
            onClick={() => syncMutation.mutate()}
            disabled={syncMutation.isPending}
            sx={{
              borderRadius: 2,
              bgcolor: "rgba(0,112,243,0.09)",
              border: "1px solid rgba(0,112,243,0.18)",
              "&:hover": { bgcolor: "rgba(0,112,243,0.15)" },
            }}
          >
            <ListItemIcon sx={{ minWidth: 32 }}>
              <Sync
                fontSize="small"
                sx={{
                  color: "primary.main",
                  animation: syncMutation.isPending ? "spin 1s linear infinite" : "none",
                  "@keyframes spin": {
                    "0%":   { transform: "rotate(0deg)" },
                    "100%": { transform: "rotate(360deg)" },
                  },
                }}
              />
            </ListItemIcon>
            <ListItemText
              primary={syncMutation.isPending ? "Sync…" : "Sync Excel"}
              primaryTypographyProps={{
                variant: "body2", fontWeight: 600, color: "primary.main",
              }}
            />
          </ListItemButton>
        </Tooltip>
      </Box>

      <Divider sx={{ mx: 2, mb: 0.5 }} />

      <List dense sx={{ px: 1, flex: 1 }}>

        {/* ── Top items (General) ───────────────────────────────────────── */}
        {TOP_ITEMS.map(item => {
          const active = isActive(item.path);
          return (
            <ListItemButton
              key={item.path}
              selected={active}
              onClick={() => navigate(item.path)}
              sx={itemSx(item.path, "#0070F3")}
            >
              <ListItemIcon sx={{ minWidth: 32, color: active ? "#0070F3" : "text.secondary" }}>
                {React.cloneElement(item.icon, { fontSize: "small" })}
              </ListItemIcon>
              <ListItemText
                primary={item.label}
                primaryTypographyProps={{
                  variant: "body2",
                  fontWeight: active ? 600 : 400,
                  color: active ? "#0070F3" : "text.secondary",
                }}
              />
            </ListItemButton>
          );
        })}

        {/* ── Groupes par phase ─────────────────────────────────────────── */}
        {PHASE_GROUPS.map(group => {
          const color     = PC[group.phase];
          const isOpen    = open[group.phase];
          const hasItems  = group.items.length > 0;
          // Le groupe est "actif" si l'un de ses items est sélectionné
          const groupActive = group.items.some(i => isActive(i.path));

          return (
            <Box key={group.phase}>
              {/* ── En-tête de phase ────────────────────────────────────── */}
              <ListItemButton
                onClick={() => hasItems && toggle(group.phase)}
                sx={{
                  borderRadius: 2,
                  mt: 0.5,
                  mb: 0.2,
                  py: 0.6,
                  cursor: hasItems ? "pointer" : "default",
                  "&:hover": {
                    bgcolor: hasItems ? "rgba(255,255,255,0.03)" : "transparent",
                  },
                }}
              >
                {/* Dot coloré */}
                <ListItemIcon sx={{ minWidth: 24 }}>
                  <FiberManualRecord
                    sx={{ fontSize: 8, color: groupActive ? color : `${color}90` }}
                  />
                </ListItemIcon>
                <ListItemText
                  primary={group.label}
                  primaryTypographyProps={{
                    variant: "caption",
                    fontWeight: 700,
                    letterSpacing: "0.08em",
                    color: groupActive ? color : `${color}BB`,
                    textTransform: "uppercase",
                  }}
                />
                {hasItems && (
                  isOpen
                    ? <ExpandLess sx={{ fontSize: 16, color: `${color}80` }} />
                    : <ExpandMore sx={{ fontSize: 16, color: `${color}80` }} />
                )}
              </ListItemButton>

              {/* ── Items de la phase ────────────────────────────────────── */}
              {hasItems && (
                <Collapse in={isOpen} timeout="auto" unmountOnExit>
                  <List dense disablePadding sx={{ pl: 1 }}>
                    {group.items.map(item => {
                      const active = isActive(item.path);
                      return (
                        <ListItemButton
                          key={item.path}
                          selected={active}
                          onClick={() => navigate(item.path)}
                          sx={itemSx(item.path, color)}
                        >
                          <ListItemIcon
                            sx={{ minWidth: 28, color: active ? color : "text.secondary" }}
                          >
                            {React.cloneElement(item.icon, { fontSize: "small" })}
                          </ListItemIcon>
                          <ListItemText
                            primary={item.label}
                            primaryTypographyProps={{
                              variant: "body2",
                              fontWeight: active ? 600 : 400,
                              color: active ? color : "text.secondary",
                            }}
                          />
                        </ListItemButton>
                      );
                    })}
                  </List>
                </Collapse>
              )}
            </Box>
          );
        })}

        <Divider sx={{ mx: 1, my: 1 }} />

        {/* ── Bottom items (Risk Radar + Alertes) ──────────────────────── */}
        {BOTTOM_ITEMS.map(item => {
          const active = isActive(item.path);
          const color  = item.label === "Alertes" ? "#DC2626" : PC.ALL;
          return (
            <ListItemButton
              key={item.path}
              selected={active}
              onClick={() => navigate(item.path)}
              sx={itemSx(item.path, color)}
            >
              <ListItemIcon sx={{ minWidth: 32, color: active ? color : "text.secondary" }}>
                {React.cloneElement(item.icon, { fontSize: "small" })}
              </ListItemIcon>
              <ListItemText
                primary={item.label}
                primaryTypographyProps={{
                  variant: "body2",
                  fontWeight: active ? 600 : 400,
                  color: active ? color : "text.secondary",
                }}
              />
              {item.label === "Alertes" && alerts.length > 0 && (
                <Chip
                  label={alerts.length}
                  size="small"
                  color="error"
                  sx={{ height: 18, fontSize: "0.65rem" }}
                />
              )}
            </ListItemButton>
          );
        })}
      </List>
    </Drawer>
  );
};
