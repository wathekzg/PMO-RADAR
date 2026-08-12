import React, { useState } from "react";
import {
  Box, Typography, Paper, Select, MenuItem,
  FormControl, Collapse, IconButton, LinearProgress,
  Tooltip, CircularProgress,
} from "@mui/material";
import {
  ExpandMore, ChevronRight, FiberManualRecord, CheckCircle,
  Public,
} from "@mui/icons-material";
import { useQuery } from "@tanstack/react-query";
import { fetchTimeline, TimelinePhase, TimelineTask } from "../../api/client";

// ── Couleurs par phase (même ordre que les images) ────────────────────────────
const PHASE_COLOR: Record<string, string> = {
  "Project Preparation":    "#0070F3",   // bleu
  "Fit to Coremodel":       "#8B5CF6",   // violet
  "Realize":                "#06B6D4",   // cyan
  "Deploy":                 "#F59E0B",   // orange
  "Go-live":                "#EF4444",   // rouge
  "Hypercare and Guaranty": "#10B981",   // vert
};

const PHASE_ORDER = [
  "Project Preparation", "Fit to Coremodel",
  "Realize", "Deploy", "Go-live", "Hypercare and Guaranty",
];

// ── Helpers ───────────────────────────────────────────────────────────────────

function fmtDate(raw?: string): string {
  if (!raw) return "—";
  try {
    const d = new Date(raw);
    if (isNaN(d.getTime())) return raw;
    return d.toLocaleDateString("fr-FR", { day: "numeric", month: "short" });
  } catch {
    return raw;
  }
}

function pctLabel(p?: number | null): string {
  if (p === undefined || p === null) return "—";
  return `${Math.round(p * 100)}%`;
}

// ── Ligne de tâche ────────────────────────────────────────────────────────────

const TaskRow: React.FC<{ task: TimelineTask; color: string }> = ({ task, color }) => {
  const pct = task.progress != null ? task.progress * 100 : null;
  const done = pct === 100;

  return (
    <Box
      display="flex"
      alignItems="center"
      gap={1.5}
      py={0.5}
      px={1}
      sx={{
        borderRadius: 1,
        "&:hover": { bgcolor: "rgba(255,255,255,0.03)" },
      }}
    >
      {/* Icône */}
      <Box sx={{ minWidth: 18, display: "flex", alignItems: "center" }}>
        {done ? (
          <CheckCircle sx={{ fontSize: 14, color }} />
        ) : (
          <FiberManualRecord sx={{ fontSize: 8, color: `${color}99`, ml: "3px" }} />
        )}
      </Box>

      {/* Nom tâche */}
      <Tooltip title={task.task_name} placement="top-start">
        <Typography
          variant="caption"
          sx={{
            flex: "0 0 320px",
            maxWidth: 320,
            overflow: "hidden",
            textOverflow: "ellipsis",
            whiteSpace: "nowrap",
            color: done ? "text.primary" : "text.secondary",
            fontSize: "0.75rem",
          }}
        >
          {task.task_name}
        </Typography>
      </Tooltip>

      {/* Barre de progression */}
      <Box flex={1} mx={1}>
        {pct !== null ? (
          <LinearProgress
            variant="determinate"
            value={pct}
            sx={{
              height: 4,
              borderRadius: 2,
              bgcolor: "rgba(255,255,255,0.06)",
              "& .MuiLinearProgress-bar": { bgcolor: color, borderRadius: 2 },
            }}
          />
        ) : (
          <Box
            sx={{
              height: 4,
              borderRadius: 2,
              bgcolor: "rgba(255,255,255,0.06)",
            }}
          />
        )}
      </Box>

      {/* Pourcentage */}
      <Typography
        variant="caption"
        sx={{
          minWidth: 36,
          textAlign: "right",
          fontWeight: 600,
          color: pct === 100 ? color : "text.secondary",
          fontSize: "0.72rem",
        }}
      >
        {pctLabel(task.progress)}
      </Typography>
    </Box>
  );
};

// ── Ligne de phase (avec expand/collapse) ─────────────────────────────────────

const PhaseRow: React.FC<{ phase: TimelinePhase }> = ({ phase }) => {
  const [open, setOpen] = useState(phase.phase === "Project Preparation");
  const color = PHASE_COLOR[phase.phase] ?? "#94A3B8";
  const hasTasks = phase.tasks.length > 0;

  // Calcul du % de la phase : moyenne des tâches ayant un progress
  const taskProgresses = phase.tasks
    .map(t => t.progress)
    .filter((p): p is number => p != null);
  const computedPct =
    taskProgresses.length > 0
      ? taskProgresses.reduce((a, b) => a + b, 0) / taskProgresses.length
      : phase.progress ?? null;

  const pct = computedPct != null ? computedPct * 100 : null;

  return (
    <Box>
      {/* En-tête de phase */}
      <Box
        display="flex"
        alignItems="center"
        gap={1}
        py={0.8}
        px={0.5}
        sx={{
          cursor: hasTasks ? "pointer" : "default",
          borderRadius: 2,
          "&:hover": hasTasks
            ? { bgcolor: "rgba(255,255,255,0.03)" }
            : {},
        }}
        onClick={() => hasTasks && setOpen(o => !o)}
      >
        {/* Expand toggle */}
        <Box sx={{ minWidth: 20, display: "flex", alignItems: "center" }}>
          {hasTasks ? (
            open ? (
              <ExpandMore sx={{ fontSize: 16, color: `${color}BB` }} />
            ) : (
              <ChevronRight sx={{ fontSize: 16, color: `${color}BB` }} />
            )
          ) : (
            <Box width={16} />
          )}
        </Box>

        {/* Dot coloré */}
        <FiberManualRecord sx={{ fontSize: 10, color, flexShrink: 0 }} />

        {/* Nom phase */}
        <Typography
          variant="body2"
          fontWeight={700}
          sx={{ color, minWidth: 190, flexShrink: 0 }}
        >
          {phase.phase}
        </Typography>

        {/* Plage de dates */}
        <Typography
          variant="caption"
          color="text.secondary"
          sx={{ minWidth: 140, flexShrink: 0, fontSize: "0.72rem" }}
        >
          {fmtDate(phase.start_date)} – {fmtDate(phase.end_date)}
        </Typography>

        {/* Barre de progression */}
        <Box flex={1} mx={1.5}>
          {pct !== null ? (
            <LinearProgress
              variant="determinate"
              value={pct}
              sx={{
                height: 5,
                borderRadius: 3,
                bgcolor: "rgba(255,255,255,0.06)",
                "& .MuiLinearProgress-bar": { bgcolor: color, borderRadius: 3 },
              }}
            />
          ) : (
            <Box
              sx={{
                height: 5,
                borderRadius: 3,
                bgcolor: "rgba(255,255,255,0.06)",
              }}
            />
          )}
        </Box>

        {/* Pourcentage */}
        <Typography
          variant="body2"
          fontWeight={700}
          sx={{
            minWidth: 40,
            textAlign: "right",
            color: pct === 100 ? color : pct != null ? color : "text.secondary",
            fontSize: "0.8rem",
          }}
        >
          {pct != null ? `${Math.round(pct)}%` : "—"}
        </Typography>
      </Box>

      {/* Liste des tâches */}
      {hasTasks && (
        <Collapse in={open} timeout="auto" unmountOnExit>
          <Box pl={3.5} pb={0.5}>
            {phase.tasks.map(task => (
              <TaskRow key={task.id} task={task} color={color} />
            ))}
          </Box>
        </Collapse>
      )}
    </Box>
  );
};

// ── Composant principal ───────────────────────────────────────────────────────

export const ProjectTimelineTree: React.FC = () => {
  const { data, isLoading, error } = useQuery({
    queryKey: ["timeline"],
    queryFn: fetchTimeline,
    refetchInterval: 60_000,
  });

  const [selectedSite, setSelectedSite] = useState<string>("");

  // Quand les données arrivent, sélectionner le premier site par défaut
  React.useEffect(() => {
    if (data && data.sites.length > 0 && !selectedSite) {
      setSelectedSite(data.sites[0]);
    }
  }, [data, selectedSite]);

  // ── État chargement ───────────────────────────────────────────────────────
  if (isLoading) {
    return (
      <Paper sx={{ p: 3, mb: 3 }}>
        <Box display="flex" alignItems="center" gap={2}>
          <CircularProgress size={18} />
          <Typography variant="body2" color="text.secondary">
            Chargement de la timeline…
          </Typography>
        </Box>
      </Paper>
    );
  }

  // ── Aucune donnée (Excel pas encore parsé) ────────────────────────────────
  if (error || !data || data.sites.length === 0) {
    return (
      <Paper sx={{ p: 3, mb: 3, border: "1px solid rgba(148,163,184,0.1)" }}>
        <Box display="flex" alignItems="flex-start" gap={1.5}>
          <Typography variant="body2" sx={{ color: "text.secondary", mt: 0.3 }}>
            ⚠
          </Typography>
          <Box>
            <Typography variant="body2" color="text.secondary">
              Aucun planning importé pour ce projet. Utilisez{" "}
              <strong>Sync Excel</strong> pour charger le planning et afficher la
              timeline.
            </Typography>
            {/* Debug info masqué en production */}
            {false && (
              <Box
                component="pre"
                sx={{
                  mt: 1,
                  p: 1.5,
                  bgcolor: "rgba(0,0,0,0.3)",
                  borderRadius: 1,
                  fontSize: "0.68rem",
                  color: "#64748B",
                  overflow: "auto",
                }}
              >
                {`DEBUG – props reçues par ProjectTimelineTree :\nentities = []\nselectedEntity = null\nphases.length = 0`}
              </Box>
            )}
          </Box>
        </Box>
      </Paper>
    );
  }

  // Trouver les phases du site sélectionné
  const siteData = data.data.find(s => s.site === selectedSite);
  const phases = siteData
    ? [...siteData.phases].sort(
        (a, b) =>
          PHASE_ORDER.indexOf(a.phase) - PHASE_ORDER.indexOf(b.phase)
      )
    : [];

  return (
    <Paper
      sx={{
        p: 3,
        mb: 3,
        border: "1px solid rgba(148,163,184,0.1)",
        background: "linear-gradient(135deg, rgba(15,23,42,0.95), rgba(10,15,30,0.98))",
      }}
    >
      {/* ── Header ──────────────────────────────────────────────────────────── */}
      <Box display="flex" alignItems="center" justifyContent="space-between" mb={2}>
        <Typography variant="h4" fontWeight={700}>
          Project Timeline
        </Typography>

        {/* Dropdown sélection du site */}
        <FormControl size="small" sx={{ minWidth: 200 }}>
          <Select
            value={selectedSite}
            onChange={e => setSelectedSite(e.target.value)}
            sx={{
              fontSize: "0.8rem",
              fontWeight: 600,
              color: "text.primary",
              bgcolor: "rgba(255,255,255,0.04)",
              border: "1px solid rgba(148,163,184,0.18)",
              borderRadius: 2,
              "& .MuiOutlinedInput-notchedOutline": { border: "none" },
              "& .MuiSelect-icon": { color: "text.secondary" },
            }}
            renderValue={val => (
              <Box display="flex" alignItems="center" gap={1}>
                <Public sx={{ fontSize: 14, color: "primary.main" }} />
                <span>{val}</span>
              </Box>
            )}
          >
            {data.sites.map(site => (
              <MenuItem key={site} value={site} sx={{ fontSize: "0.8rem" }}>
                {site}
              </MenuItem>
            ))}
          </Select>
        </FormControl>
      </Box>

      {/* ── Corps : phases + tâches ──────────────────────────────────────────── */}
      <Box>
        {phases.length === 0 ? (
          <Typography variant="body2" color="text.secondary">
            Aucune phase disponible pour ce site.
          </Typography>
        ) : (
          phases.map(phase => (
            <PhaseRow key={`${phase.site}-${phase.phase}`} phase={phase} />
          ))
        )}
      </Box>
    </Paper>
  );
};
