import React from "react";
import { Box, Typography, Paper, LinearProgress, Collapse, Select, MenuItem, Chip,
  FormControl, CircularProgress } from "@mui/material";
import { ChevronRight, ExpandMore as ExpandMoreIcon, CheckCircle, Timeline as TimelineIcon,
  Public as PublicIcon } from "@mui/icons-material";

export type TimelineTask = {
  label: string;
  start: string | null;
  end: string | null;
  progress: number | null;
};

export type TimelineTreePhase = {
  label: string;
  start: string;
  end: string;
  progress: number | null;
  tasks: TimelineTask[];
};

const PHASE_COLORS: Record<string, string> = {
  "Project Preparation": "#0070F3",
  "Fit to Coremodel": "#9333EA",
  "Realize": "#14B8A6",
  "Deploy": "#F59E0B",
  "Go-live": "#EF4444",
  "Hypercare and Guaranty": "#22C55E",
};
const FALLBACK_COLORS = ["#0070F3", "#9333EA", "#14B8A6", "#F59E0B", "#EF4444", "#22C55E", "#EAB308"];
const colorFor = (label: string, i: number) => PHASE_COLORS[label] || FALLBACK_COLORS[i % FALLBACK_COLORS.length];

const fmt = (d: string | null) => d ? new Date(d).toLocaleDateString("fr-FR", { day: "2-digit", month: "short" }) : "—";
const pct = (v: number | null) => v == null ? 0 : Math.max(0, Math.min(100, v));

interface Props {
  phases?: TimelineTreePhase[];
  title?: string;
  /** Entités disponibles dans le fichier Excel synchronisé (ex: ["COFICAB EGYPT", "COFICAB INDIA", ...]). */
  entities?: string[];
  /** Entité actuellement affichée. null/undefined = aucune choisie (ambigu, l'utilisateur doit trancher). */
  selectedEntity?: string | null;
  /** Appelé quand l'utilisateur choisit une entité dans le menu déroulant. */
  onSelectEntity?: (entity: string) => void;
  /** true pendant que le choix est en cours d'enregistrement côté serveur. */
  isSelecting?: boolean;
}

export const ProjectTimelineTree: React.FC<Props> = ({
  phases = [], title = "Project Timeline",
  entities = [], selectedEntity = null, onSelectEntity, isSelecting = false,
}) => {
  const [openPhases, setOpenPhases] = React.useState<Record<string, boolean>>(() => {
    // ouvre par défaut la première phase non terminée / en cours
    const first = phases.find(p => (p.progress ?? 0) > 0 && (p.progress ?? 0) < 100) || phases[0];
    return first ? { [first.label]: true } : {};
  });

  const toggle = (label: string) => setOpenPhases(prev => ({ ...prev, [label]: !prev[label] }));

  const entityPicker = entities.length > 1 && (
    <FormControl size="small" sx={{ minWidth: 200 }}>
      <Select
        value={selectedEntity ?? ""}
        displayEmpty
        disabled={isSelecting}
        onChange={(e) => onSelectEntity?.(e.target.value as string)}
        startAdornment={<PublicIcon sx={{ fontSize: 16, mr: 0.75, color: "text.secondary" }} />}
        sx={{
          fontSize: "0.8rem", height: 32,
          "& .MuiSelect-select": { display: "flex", alignItems: "center", py: 0.5 },
        }}
        renderValue={(v) => v ? <Typography variant="caption" fontWeight={600}>{v as string}</Typography>
          : <Typography variant="caption" color="text.secondary">Choisir une entité…</Typography>}
      >
        {entities.map(ent => (
          <MenuItem key={ent} value={ent}>
            <Typography variant="body2">{ent}</Typography>
          </MenuItem>
        ))}
      </Select>
    </FormControl>
  );

  // Aucune donnée du tout : jamais synchronisé (ou les props n'arrivent pas jusqu'ici — voir debug ci-dessous)
  if (!entities.length) {
    return (
      <Paper sx={{ p: 2.5, mb: 3 }}>
        <Box sx={{ display: "flex", alignItems: "center", gap: 1.5, mb: phases.length ? 0 : 1 }}>
          <TimelineIcon sx={{ color: "text.secondary" }} />
          <Typography variant="body2" color="text.secondary">
            Aucun planning importé pour ce projet. Utilisez <b>Sync Excel</b> pour charger le planning et afficher la timeline.
          </Typography>
        </Box>
        {/* ── DEBUG TEMPORAIRE ── à retirer une fois le problème identifié.
            Montre exactement ce que ce composant reçoit en props, pour trancher
            entre "l'API ne renvoie rien" et "l'API renvoie bien mais le front ne le lit pas". */}
        <Box sx={{ mt: 1.5, p: 1.5, borderRadius: 1, bgcolor: "rgba(255,255,255,0.03)",
          fontFamily: "monospace", fontSize: "0.7rem", color: "text.secondary" }}>
          DEBUG — props reçues par ProjectTimelineTree :<br />
          entities = {JSON.stringify(entities)}<br />
          selectedEntity = {JSON.stringify(selectedEntity)}<br />
          phases.length = {phases.length}
        </Box>
      </Paper>
    );
  }

  // Plusieurs entités trouvées dans le fichier, mais aucune choisie encore : on demande de trancher
  if (!selectedEntity) {
    return (
      <Paper sx={{ p: 2.5, mb: 3 }}>
        <Typography variant="subtitle1" fontWeight={700} mb={1.5}>{title}</Typography>
        <Box sx={{ display: "flex", alignItems: "center", gap: 1.5, p: 2, borderRadius: 1.5,
          border: "1px dashed rgba(148,163,184,0.25)" }}>
          <PublicIcon sx={{ color: "text.secondary" }} />
          <Typography variant="body2" color="text.secondary" sx={{ flexGrow: 1 }}>
            Ce fichier contient <b>{entities.length} entités</b>. Choisissez celle à afficher dans la timeline de ce projet :
          </Typography>
          {isSelecting ? <CircularProgress size={18} /> : entityPicker}
        </Box>
      </Paper>
    );
  }

  return (
    <Paper sx={{ p: 2.5, mb: 3 }}>
      <Box display="flex" alignItems="center" justifyContent="space-between" mb={2} flexWrap="wrap" gap={1}>
        <Typography variant="subtitle1" fontWeight={700}>{title}</Typography>
        {entities.length > 1 ? (
          <Box display="flex" alignItems="center" gap={1}>
            {isSelecting && <CircularProgress size={14} />}
            {entityPicker}
          </Box>
        ) : (
          <Chip icon={<PublicIcon sx={{ fontSize: 14 }} />} label={selectedEntity} size="small"
            sx={{ fontSize: "0.68rem", bgcolor: "rgba(255,255,255,0.05)" }} />
        )}
      </Box>
      {!phases.length ? (
        <Typography variant="body2" color="text.secondary">
          Aucune phase avec des dates valides pour « {selectedEntity} ».
        </Typography>
      ) : (
      <Box>
        {phases.map((phase, i) => {
          const color = colorFor(phase.label, i);
          const isOpen = !!openPhases[phase.label];
          const progress = pct(phase.progress);
          const done = progress >= 100;

          return (
            <Box key={phase.label} sx={{ mb: 0.5 }}>
              {/* Ligne phase */}
              <Box
                onClick={() => phase.tasks.length > 0 && toggle(phase.label)}
                sx={{
                  display: "flex", alignItems: "center", gap: 1, py: 1, px: 1, borderRadius: 1.5,
                  cursor: phase.tasks.length > 0 ? "pointer" : "default",
                  "&:hover": { bgcolor: phase.tasks.length > 0 ? "rgba(255,255,255,0.03)" : "transparent" },
                }}
              >
                {phase.tasks.length > 0 ? (
                  isOpen ? <ExpandMoreIcon sx={{ fontSize: 18, color: "text.secondary" }} />
                         : <ChevronRight sx={{ fontSize: 18, color: "text.secondary" }} />
                ) : <Box sx={{ width: 18 }} />}

                {done ? (
                  <CheckCircle sx={{ fontSize: 16, color }} />
                ) : (
                  <Box sx={{ width: 9, height: 9, borderRadius: "50%", bgcolor: color, flexShrink: 0 }} />
                )}

                <Typography variant="body2" fontWeight={700} sx={{ flexShrink: 0 }}>
                  {phase.label}
                </Typography>
                <Typography variant="caption" color="text.secondary" sx={{ flexShrink: 0 }}>
                  {fmt(phase.start)} – {fmt(phase.end)}
                </Typography>

                <Box sx={{ flexGrow: 1, mx: 1.5, minWidth: 60 }}>
                  <LinearProgress variant="determinate" value={progress}
                    sx={{ height: 6, borderRadius: 3, bgcolor: "rgba(148,163,184,0.12)",
                      "& .MuiLinearProgress-bar": { bgcolor: color, borderRadius: 3 } }} />
                </Box>
                <Typography variant="caption" fontWeight={700} sx={{ color, minWidth: 34, textAlign: "right" }}>
                  {phase.progress != null ? `${progress.toFixed(0)}%` : "—"}
                </Typography>
              </Box>

              {/* Sous-tâches */}
              {phase.tasks.length > 0 && (
                <Collapse in={isOpen} timeout="auto" unmountOnExit>
                  <Box sx={{ ml: 4.5, pl: 1.5, borderLeft: `2px solid ${color}30` }}>
                    {phase.tasks.map((task, ti) => {
                      const tp = pct(task.progress);
                      const tdone = tp >= 100;
                      return (
                        <Box key={ti} sx={{ display: "flex", alignItems: "center", gap: 1, py: 0.6 }}>
                          {tdone ? (
                            <CheckCircle sx={{ fontSize: 14, color }} />
                          ) : (
                            <Box sx={{ width: 6, height: 6, borderRadius: "50%",
                              bgcolor: task.progress ? color : "rgba(148,163,184,0.4)", flexShrink: 0 }} />
                          )}
                          <Typography variant="caption" sx={{ color: "text.secondary", flexShrink: 0, maxWidth: 340,
                            overflow: "hidden", textOverflow: "ellipsis", whiteSpace: "nowrap" }}>
                            {task.label}
                          </Typography>
                          <Box sx={{ flexGrow: 1, mx: 1, minWidth: 40 }}>
                            <LinearProgress variant="determinate" value={tp}
                              sx={{ height: 4, borderRadius: 2, bgcolor: "rgba(148,163,184,0.1)",
                                "& .MuiLinearProgress-bar": { bgcolor: color, borderRadius: 2 } }} />
                          </Box>
                          <Typography variant="caption" sx={{ color: "text.secondary", minWidth: 30, textAlign: "right" }}>
                            {task.progress != null ? `${tp.toFixed(0)}%` : "—"}
                          </Typography>
                        </Box>
                      );
                    })}
                  </Box>
                </Collapse>
              )}
            </Box>
          );
        })}
      </Box>
      )}
    </Paper>
  );
};