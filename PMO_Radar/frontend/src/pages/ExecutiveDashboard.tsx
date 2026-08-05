import React from "react";
import { Grid, Box, Typography, Paper, Chip, CircularProgress } from "@mui/material";
import { useQuery, useMutation, useQueryClient } from "@tanstack/react-query";
import { motion } from "framer-motion";
import { fetchDashboard, setTimelineEntity } from "../api/client";
import { KPICard } from "../components/kpi/KPICard";
import { KPIRadarChart } from "../components/charts/KPIRadarChart";
import { RAGBarChart } from "../components/charts/RAGBarChart";
import { PhasePieChart } from "../components/charts/PhasePieChart";
import { ProjectTimelineTree } from "../components/dashboard/ProjectTimelineTree";
import { AlertsBell } from "../components/dashboard/AlertsBell";
import { RAG_COLORS } from "../theme/theme";

const PHI_COLOR = (v: number) => v >= 75 ? RAG_COLORS.Vert : v >= 55 ? RAG_COLORS.Orange : RAG_COLORS.Rouge;

export const ExecutiveDashboard: React.FC = () => {
  const qc = useQueryClient();
  const { data, isLoading, error } = useQuery({
    queryKey: ["dashboard"],
    queryFn: fetchDashboard,
    refetchInterval: 30_000,
  });

  const selectEntityMutation = useMutation({
    mutationFn: (entity: string) => setTimelineEntity(entity),
    onSuccess: () => qc.invalidateQueries({ queryKey: ["dashboard"] }),
  });

  if (isLoading) return <Box display="flex" alignItems="center" justifyContent="center" height="60vh"><CircularProgress /></Box>;
  if (error || !data) return <Typography color="error">Erreur de chargement du dashboard.</Typography>;

  const phi = data.programme_health_index;
  const strategicKpis = data.kpis.filter(k => ["planning_adherence","risk_exposure","issue_closure_rate",
    "workshop_progress","wricef_progress","test_pass_rate","migration_success_rate",
    "uat_signoff_rate","user_adoption","programme_health_index"].includes(k.kpi_id));

  // data.project_timeline_tree doit être exposé par l'API : arbre Phase -> sous-tâches
  // construit depuis l'onglet "Project Plan" du fichier Excel (voir timeline_tree_service.py).
  // Si absent, ProjectTimelineTree affiche un état vide invitant à importer le planning.
  const timelineTree = data.project_timeline_tree ?? [];

  return (
    <Box>
      {/* Header */}
      <Box mb={3} display="flex" alignItems="flex-start" justifyContent="space-between">
        <Box>
          <Typography variant="h2" gutterBottom>Executive Dashboard</Typography>
          <Typography variant="body2" color="text.secondary">{data.project.nom} · {data.project.client}</Typography>
        </Box>
        <AlertsBell />
      </Box>

      {/* Project Timeline */}
      <ProjectTimelineTree
        phases={timelineTree}
        entities={data.project_timeline_entities ?? []}
        selectedEntity={data.project_timeline_entity ?? null}
        onSelectEntity={(entity) => selectEntityMutation.mutate(entity)}
        isSelecting={selectEntityMutation.isPending}
      />

      {/* Programme Health Index */}
      <Paper sx={{ p: 3, mb: 3, background: `linear-gradient(135deg, ${PHI_COLOR(phi)}12, ${PHI_COLOR(phi)}06)`,
                   border: `1px solid ${PHI_COLOR(phi)}30` }}>
        <Box display="flex" alignItems="center" gap={4} flexWrap="wrap">
          <Box textAlign="center">
            <Typography variant="caption" color="text.secondary" display="block">Programme Health Index</Typography>
            <Typography variant="h1" sx={{ color: PHI_COLOR(phi), fontWeight: 800, fontSize: "3.5rem" }}>
              {phi.toFixed(1)}<Typography component="span" variant="h4" color="text.secondary">%</Typography>
            </Typography>
          </Box>
          <Box display="flex" gap={3} flexWrap="wrap">
            {[
              { label: "Risques critiques", value: data.critical_risks, color: RAG_COLORS.Rouge },
              { label: "Issues ouvertes", value: data.open_issues, color: RAG_COLORS.Orange },
              { label: "Alertes non lues", value: data.unread_alerts, color: RAG_COLORS.Orange },
            ].map(item => (
              <Box key={item.label} textAlign="center">
                <Typography variant="h3" sx={{ color: item.value > 0 ? item.color : RAG_COLORS.Vert, fontWeight: 700 }}>
                  {item.value}
                </Typography>
                <Typography variant="caption" color="text.secondary">{item.label}</Typography>
              </Box>
            ))}
            <Box display="flex" gap={1} flexWrap="wrap" alignItems="center">
              {[
                { label: "Planning", value: data.planning_adherence },
                { label: "Tests", value: data.test_pass_rate },
                { label: "Migration", value: data.migration_success_rate },
                { label: "Adoption", value: data.user_adoption },
              ].map(item => item.value !== undefined && (
                <Chip key={item.label}
                  label={`${item.label}: ${item.value?.toFixed(1)}%`} size="small"
                  sx={{ bgcolor: "rgba(255,255,255,0.05)", fontSize: "0.72rem" }} />
              ))}
            </Box>
          </Box>
        </Box>
      </Paper>

      {/* KPI Cards grid */}
      <Grid container spacing={2} mb={3}>
        {strategicKpis.map((kpi, i) => (
          <Grid item xs={12} sm={6} md={4} lg={3} key={kpi.kpi_id}>
            <KPICard kpi={kpi} />
          </Grid>
        ))}
      </Grid>

      {/* Charts row */}
      <Grid container spacing={2}>
        <Grid item xs={12} md={5}>
          <Paper sx={{ p: 3 }}>
            <KPIRadarChart kpis={data.kpis} />
          </Paper>
        </Grid>
        <Grid item xs={12} md={4}>
          <Paper sx={{ p: 3 }}>
            <PhasePieChart kpis={data.kpis} title="KPIs par phase" />
          </Paper>
        </Grid>
        <Grid item xs={12} md={3}>
          <Paper sx={{ p: 3, height: "100%" }}>
            <RAGBarChart kpis={data.kpis} title="Performance KPIs" />
          </Paper>
        </Grid>
      </Grid>
    </Box>
  );
};