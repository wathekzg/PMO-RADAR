import React from "react";
import { Grid, Box, Typography, Paper, Chip, Divider, CircularProgress } from "@mui/material";
import { useQuery } from "@tanstack/react-query";
import { fetchDashboard } from "../api/client";
import { KPICard } from "../components/kpi/KPICard";
import { KPIRadarChart } from "../components/charts/KPIRadarChart";
import { ProjectTimelineTree } from "../components/timeline/ProjectTimelineTree";
import { RAG_COLORS } from "../theme/theme";

const PHI_COLOR = (v: number) => v >= 75 ? RAG_COLORS.Vert : v >= 55 ? RAG_COLORS.Orange : RAG_COLORS.Rouge;
const PSH_COLOR = (v: number) => v >= 95 ? RAG_COLORS.Vert : v >= 80 ? RAG_COLORS.Orange : RAG_COLORS.Rouge;
const PSH_LABEL = (v: number) => v >= 95 ? "Dans les temps" : v >= 80 ? "Léger retard" : "Retard critique";

export const ExecutiveDashboard: React.FC = () => {
  const { data, isLoading, error } = useQuery({
    queryKey: ["dashboard"],
    queryFn: fetchDashboard,
    refetchInterval: 30_000,
  });

  if (isLoading) return <Box display="flex" alignItems="center" justifyContent="center" height="60vh"><CircularProgress /></Box>;
  if (error || !data) return <Typography color="error">Erreur de chargement du dashboard.</Typography>;

  const phi = data.programme_health_index;
  const pshKpi = data.kpis.find(k => k.kpi_id === "project_schedule_health");
  const psh = pshKpi?.value ?? null;

  // ── 3 niveaux de pilotage ────────────────────────────────────────────────
  // Niveau 1 — Stratégique (COPIL) : PHI + PSH
  const strategicKpis = data.kpis.filter(k =>
    ["programme_health_index", "project_schedule_health"].includes(k.kpi_id)
  );

  // Niveau 2 — Tactique (PMO / chefs de workstream) : 6 KPIs par phase/domaine
  const tacticalKpis = data.kpis.filter(k =>
    ["planning_adherence", "risk_exposure", "issue_closure_rate",
     "workshop_progress", "wricef_progress", "uat_signoff_rate"].includes(k.kpi_id)
  );

  // Niveau 3 — Opérationnel (terrain) : 3 KPIs d'exécution
  const operationalKpis = data.kpis.filter(k =>
    ["test_pass_rate", "migration_success_rate", "user_adoption"].includes(k.kpi_id)
  );

  return (
    <Box>
      {/* Header */}
      <Box mb={3}>
        <Typography variant="h2" gutterBottom>Executive Dashboard</Typography>
        <Typography variant="body2" color="text.secondary">{data.project.nom} · {data.project.client}</Typography>
      </Box>

      {/* Project Timeline */}
      <ProjectTimelineTree />

      {/* Bloc PHI + PSH côte à côte */}
      <Grid container spacing={2} mb={3}>

        {/* ── Programme Health Index ── */}
        <Grid item xs={12} md={6}>
          <Paper sx={{ p: 3, height: "100%",
            background: `linear-gradient(135deg, ${PHI_COLOR(phi)}12, ${PHI_COLOR(phi)}06)`,
            border: `1px solid ${PHI_COLOR(phi)}30` }}>
            <Typography variant="caption" color="text.secondary" display="block" mb={0.5}>
              Programme Health Index (PHI)
            </Typography>
            <Typography variant="body2" color="text.secondary" mb={1.5} sx={{ fontSize: "0.72rem" }}>
              Qualité opérationnelle — moyenne pondérée des KPIs livrables
            </Typography>
            <Box display="flex" alignItems="baseline" gap={1} mb={2}>
              <Typography variant="h1" sx={{ color: PHI_COLOR(phi), fontWeight: 800, fontSize: "3.5rem" }}>
                {phi.toFixed(1)}
              </Typography>
              <Typography variant="h4" color="text.secondary">%</Typography>
              <Chip label={phi >= 75 ? "Vert" : phi >= 55 ? "Orange" : "Rouge"}
                size="small"
                sx={{ bgcolor: `${PHI_COLOR(phi)}20`, color: PHI_COLOR(phi), fontWeight: 700, ml: 1 }} />
            </Box>
            <Divider sx={{ mb: 1.5, opacity: 0.15 }} />
            <Box display="flex" gap={2} flexWrap="wrap">
              {[
                { label: "Risques critiques", value: data.critical_risks, color: RAG_COLORS.Rouge },
                { label: "Issues ouvertes",   value: data.open_issues,    color: RAG_COLORS.Orange },
                { label: "Alertes non lues",  value: data.unread_alerts,  color: RAG_COLORS.Orange },
              ].map(item => (
                <Box key={item.label} textAlign="center">
                  <Typography variant="h4" fontWeight={700}
                    sx={{ color: item.value > 0 ? item.color : RAG_COLORS.Vert }}>
                    {item.value}
                  </Typography>
                  <Typography variant="caption" color="text.secondary">{item.label}</Typography>
                </Box>
              ))}
            </Box>
            <Box display="flex" gap={1} flexWrap="wrap" mt={1.5}>
              {[
                { label: "Planning",  value: data.planning_adherence },
                { label: "Tests",     value: data.test_pass_rate },
                { label: "Migration", value: data.migration_success_rate },
                { label: "Adoption",  value: data.user_adoption },
              ].map(item => item.value !== undefined && (
                <Chip key={item.label}
                  label={`${item.label}: ${item.value?.toFixed(1)}%`} size="small"
                  sx={{ bgcolor: "rgba(255,255,255,0.05)", fontSize: "0.7rem" }} />
              ))}
            </Box>
          </Paper>
        </Grid>

        {/* ── Project Schedule Health ── */}
        <Grid item xs={12} md={6}>
          <Paper sx={{ p: 3, height: "100%",
            background: psh !== null
              ? `linear-gradient(135deg, ${PSH_COLOR(psh)}12, ${PSH_COLOR(psh)}06)`
              : "rgba(255,255,255,0.02)",
            border: `1px solid ${psh !== null ? PSH_COLOR(psh) : "#334155"}30` }}>
            <Typography variant="caption" color="text.secondary" display="block" mb={0.5}>
              Project Schedule Health (PSH)
            </Typography>
            <Typography variant="body2" color="text.secondary" mb={1.5} sx={{ fontSize: "0.72rem" }}>
              Respect des délais — SPI moyen des phases en cours
            </Typography>
            {psh !== null ? (
              <>
                <Box display="flex" alignItems="baseline" gap={1} mb={2}>
                  <Typography variant="h1"
                    sx={{ color: PSH_COLOR(psh), fontWeight: 800, fontSize: "3.5rem" }}>
                    {psh.toFixed(1)}
                  </Typography>
                  <Typography variant="h4" color="text.secondary">%</Typography>
                  <Chip label={PSH_LABEL(psh)} size="small"
                    sx={{ bgcolor: `${PSH_COLOR(psh)}20`, color: PSH_COLOR(psh),
                          fontWeight: 700, ml: 1 }} />
                </Box>
                <Divider sx={{ mb: 1.5, opacity: 0.15 }} />
                <Typography variant="caption" color="text.secondary" sx={{ fontSize: "0.72rem" }}>
                  SPI = Avancement réel / Avancement théorique selon calendrier
                </Typography>
                <Box display="flex" gap={1} flexWrap="wrap" mt={1}>
                  {data.kpis
                    .filter(k => k.kpi_id.startsWith("psh_") && k.kpi_id !== "project_schedule_health")
                    .map(k => (
                      <Chip key={k.kpi_id}
                        label={`${k.kpi_name.replace("SPI — ", "")}: ${k.value.toFixed(0)}%`}
                        size="small"
                        sx={{
                          bgcolor: `${PSH_COLOR(k.value)}15`,
                          color:   PSH_COLOR(k.value),
                          fontSize: "0.7rem",
                          border: `1px solid ${PSH_COLOR(k.value)}30`,
                        }} />
                    ))
                  }
                </Box>
              </>
            ) : (
              <Box mt={2}>
                <Typography variant="body2" color="text.secondary">
                  Données de planning non disponibles.
                </Typography>
                <Typography variant="caption" color="text.secondary" sx={{ fontSize: "0.7rem" }}>
                  Synchronisez les fichiers Excel pour activer le PSH.
                </Typography>
              </Box>
            )}
          </Paper>
        </Grid>
      </Grid>

      {/* ── Niveau 1 : Stratégique (COPIL) ───────────────────────────────── */}
      <Box mb={0.5} mt={3}>
        <Box display="flex" alignItems="center" gap={1.5} mb={1.5}>
          <Box sx={{ width: 4, height: 18, borderRadius: 1, bgcolor: "#6366F1" }} />
          <Typography variant="caption"
            sx={{ fontWeight: 700, letterSpacing: "0.1em", color: "#6366F1",
                  textTransform: "uppercase", fontSize: "0.7rem" }}>
            Niveau Stratégique — Comité de Pilotage
          </Typography>
          <Typography variant="caption" color="text.secondary" sx={{ fontSize: "0.68rem" }}>
            Vue synthétique programme
          </Typography>
        </Box>
        <Grid container spacing={2} mb={1}>
          {strategicKpis.map(kpi => (
            <Grid item xs={12} sm={6} key={kpi.kpi_id}>
              <KPICard kpi={kpi} />
            </Grid>
          ))}
        </Grid>
      </Box>

      {/* ── Niveau 2 : Tactique (PMO / workstreams) ───────────────────────── */}
      <Box mb={0.5} mt={2}>
        <Box display="flex" alignItems="center" gap={1.5} mb={1.5}>
          <Box sx={{ width: 4, height: 18, borderRadius: 1, bgcolor: "#0070F3" }} />
          <Typography variant="caption"
            sx={{ fontWeight: 700, letterSpacing: "0.1em", color: "#0070F3",
                  textTransform: "uppercase", fontSize: "0.7rem" }}>
            Niveau Tactique — PMO & Chefs de Workstream
          </Typography>
          <Typography variant="caption" color="text.secondary" sx={{ fontSize: "0.68rem" }}>
            Arbitrage et escalade par phase
          </Typography>
        </Box>
        <Grid container spacing={2} mb={1}>
          {tacticalKpis.map(kpi => (
            <Grid item xs={12} sm={6} md={4} key={kpi.kpi_id}>
              <KPICard kpi={kpi} />
            </Grid>
          ))}
        </Grid>
      </Box>

      {/* ── Niveau 3 : Opérationnel (terrain) ────────────────────────────── */}
      <Box mb={3} mt={2}>
        <Box display="flex" alignItems="center" gap={1.5} mb={1.5}>
          <Box sx={{ width: 4, height: 18, borderRadius: 1, bgcolor: "#0891B2" }} />
          <Typography variant="caption"
            sx={{ fontWeight: 700, letterSpacing: "0.1em", color: "#0891B2",
                  textTransform: "uppercase", fontSize: "0.7rem" }}>
            Niveau Opérationnel — Exécution Terrain
          </Typography>
          <Typography variant="caption" color="text.secondary" sx={{ fontSize: "0.68rem" }}>
            Tests · Migration · Adoption
          </Typography>
        </Box>
        <Grid container spacing={2} mb={1}>
          {operationalKpis.map(kpi => (
            <Grid item xs={12} sm={6} md={4} key={kpi.kpi_id}>
              <KPICard kpi={kpi} />
            </Grid>
          ))}
        </Grid>
      </Box>

      {/* Radar Chart — pleine largeur */}
      <Paper sx={{ p: 3 }}>
        <KPIRadarChart kpis={data.kpis} />
      </Paper>
    </Box>
  );
};
