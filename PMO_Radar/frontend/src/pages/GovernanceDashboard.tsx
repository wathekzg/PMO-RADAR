import React, { useState } from "react";
import {
  Box, Typography, Paper, Grid, Chip, CircularProgress, Tab, Tabs,
} from "@mui/material";
import {
  BarChart, Bar, XAxis, YAxis, CartesianGrid,
  Tooltip as ReTooltip, ResponsiveContainer,
} from "recharts";
import { DataGrid, GridColDef } from "@mui/x-data-grid";
import { useQuery } from "@tanstack/react-query";
import { useParams } from "react-router-dom";
import {
  fetchRisks, fetchIssues, fetchActions, fetchDecisions,
  fetchKPIs, Risk, Issue, ActionPlan, Decision, KPI,
} from "../api/client";
import { KPICard } from "../components/kpi/KPICard";
import { RAG_COLORS, PHASE_COLORS } from "../theme/theme";

// ── Config par phase ──────────────────────────────────────────────────────────

const PHASE_CONFIG: Record<string, {
  label: string;
  color: string;
  raidFile: string;
  kpiIds: string[];
}> = {
  PREPARE: {
    label:    "PREPARE",
    color:    PHASE_COLORS.PREPARE,
    raidFile: "03_RID_Log.xlsx",
    kpiIds:   [
      "risk_exposure_prepare",
      "open_critical_risks_prepare",
      "issue_closure_rate_prepare",
      "action_closure_rate_prepare",
    ],
  },
  EXPLORE: {
    label:    "EXPLORE",
    color:    PHASE_COLORS.EXPLORE,
    raidFile: "03_RID_Log.xlsx (issues EXPLORE dans le RID PREPARE)",
    kpiIds:   [
      "risk_exposure_explore",
      "issue_closure_rate_explore",
      "action_closure_rate_explore",
      "workshop_progress",
    ],
  },
  REALIZE: {
    label:    "REALIZE",
    color:    PHASE_COLORS.REALIZE,
    raidFile: "05_RID_Log_Realize.xlsx",
    kpiIds:   [
      "risk_exposure_realize",
      "open_critical_risks_realize",
      "issue_closure_rate_realize",
      "action_closure_rate_realize",
    ],
  },
  DEPLOY: {
    label:    "DEPLOY",
    color:    PHASE_COLORS.DEPLOY,
    raidFile: "05_RID_Log_Deploy.xlsx",
    kpiIds:   [
      "risk_exposure_deploy",
      "open_critical_risks_deploy",
      "issue_closure_rate_deploy",
      "action_closure_rate_deploy",
    ],
  },
};

// ── Colonnes DataGrid ─────────────────────────────────────────────────────────

const riskCols: GridColDef<Risk>[] = [
  { field: "rid_id",       headerName: "ID",          width: 80 },
  { field: "description",  headerName: "Risque",      flex: 1, minWidth: 180 },
  { field: "impact",       headerName: "Impact",      width: 90 },
  { field: "probabilite",  headerName: "Probabilité", width: 110 },
  { field: "responsable",  headerName: "Responsable", width: 130 },
  { field: "statut",       headerName: "Statut",      width: 110,
    renderCell: p => <StatusChip value={p.value} /> },
];

const issueCols: GridColDef<Issue>[] = [
  { field: "rid_id",       headerName: "ID",          width: 80 },
  { field: "description",  headerName: "Issue",       flex: 1, minWidth: 180 },
  { field: "priorite",     headerName: "Priorité",    width: 100 },
  { field: "responsable",  headerName: "Responsable", width: 130 },
  { field: "date",         headerName: "Date",        width: 110 },
  { field: "statut",       headerName: "Statut",      width: 110,
    renderCell: p => <StatusChip value={p.value} /> },
  { field: "criticite_go_live", headerName: "Criticité Go-Live", width: 130 },
];

const actionCols: GridColDef<ActionPlan>[] = [
  { field: "rid_id",      headerName: "ID",          width: 80 },
  { field: "action",      headerName: "Action",      flex: 1, minWidth: 200 },
  { field: "lie_a",       headerName: "Lié à",       width: 100 },
  { field: "responsable", headerName: "Responsable", width: 130 },
  { field: "echeance",    headerName: "Échéance",    width: 110 },
  { field: "statut",      headerName: "Statut",      width: 110,
    renderCell: p => <StatusChip value={p.value} /> },
];

const decisionCols: GridColDef<Decision>[] = [
  { field: "rid_id",         headerName: "ID",       width: 80 },
  { field: "sujet",          headerName: "Sujet",    flex: 1, minWidth: 180 },
  { field: "decision_prise", headerName: "Décision", flex: 1, minWidth: 160 },
  { field: "decideur",       headerName: "Décideur", width: 130 },
  { field: "date",           headerName: "Date",     width: 110 },
  { field: "impact",         headerName: "Impact",   width: 110 },
];

// ── Composant chip statut ─────────────────────────────────────────────────────

const StatusChip: React.FC<{ value?: string }> = ({ value }) => {
  const v = value || "—";
  const closed = ["résolu","clos","terminé","fermé","validé","done"].includes(v.toLowerCase());
  return (
    <Chip label={v} size="small" sx={{
      bgcolor: closed ? `${RAG_COLORS.Vert}20` : "rgba(255,255,255,0.06)",
      color:   closed ? RAG_COLORS.Vert : "#94A3B8",
      fontSize: "0.7rem",
    }} />
  );
};

// ── Composant DataGrid réutilisable ───────────────────────────────────────────

function RaidTable<T extends { id: number }>({
  title, rows, columns, color,
}: {
  title: string;
  rows: T[];
  columns: GridColDef<T>[];
  color: string;
}) {
  return (
    <Paper sx={{ p: 2.5, border: `1px solid ${color}20` }}>
      <Box display="flex" alignItems="center" gap={1} mb={1.5}>
        <Box sx={{ width: 4, height: 20, borderRadius: 1, bgcolor: color }} />
        <Typography variant="h5" fontWeight={600}>{title}</Typography>
        <Chip label={rows.length} size="small"
          sx={{ bgcolor: `${color}20`, color, fontSize: "0.7rem", height: 18 }} />
      </Box>
      <DataGrid
        rows={rows}
        columns={columns as GridColDef[]}
        getRowId={r => r.id}
        pageSizeOptions={[10, 25]}
        initialState={{ pagination: { paginationModel: { pageSize: 10 } } }}
        sx={{
          border: "none",
          "& .MuiDataGrid-cell":          { borderColor: "rgba(255,255,255,0.05)" },
          "& .MuiDataGrid-columnHeaders": { bgcolor: "rgba(255,255,255,0.03)" },
        }}
        disableRowSelectionOnClick
      />
    </Paper>
  );
}

// ── Page principale ───────────────────────────────────────────────────────────

export const GovernanceDashboard: React.FC = () => {
  // Lire la phase depuis l'URL (/governance/prepare → "prepare")
  const { phase: phaseParam = "prepare" } = useParams<{ phase: string }>();
  const phase = phaseParam.toUpperCase() as keyof typeof PHASE_CONFIG;
  const cfg   = PHASE_CONFIG[phase] ?? PHASE_CONFIG.PREPARE;
  const color = cfg.color;

  // Onglet actif dans le registre RAID
  const [raidTab, setRaidTab] = useState(0);

  // ── Données ────────────────────────────────────────────────────────────────
  const { data: risks     = [], isLoading: lR } = useQuery({
    queryKey: ["risks",     phase],
    queryFn:  () => fetchRisks(phase),
    refetchInterval: 30_000,
  });
  const { data: issues    = [], isLoading: lI } = useQuery({
    queryKey: ["issues",    phase],
    queryFn:  () => fetchIssues(phase),
    refetchInterval: 30_000,
  });
  const { data: actions   = [], isLoading: lA } = useQuery({
    queryKey: ["actions",   phase],
    queryFn:  () => fetchActions(phase),
    refetchInterval: 30_000,
  });
  const { data: decisions = [], isLoading: lD } = useQuery({
    queryKey: ["decisions", phase],
    queryFn:  () => fetchDecisions(phase),
    refetchInterval: 30_000,
  });
  const { data: kpis = [] } = useQuery<KPI[]>({
    queryKey: ["kpis"],
    queryFn:  () => fetchKPIs(),
    refetchInterval: 30_000,
  });

  const isLoading = lR || lI || lA || lD;
  if (isLoading) return (
    <Box display="flex" justifyContent="center" mt={10}><CircularProgress /></Box>
  );

  // KPIs filtrés pour cette phase
  const phaseKpis = kpis.filter(k => cfg.kpiIds.includes(k.kpi_id));

  // Graphique : répartition par statut pour les risques
  const statusCount = risks.reduce<Record<string, number>>((acc, r) => {
    const s = r.statut || "Non défini";
    acc[s] = (acc[s] || 0) + 1;
    return acc;
  }, {});
  const chartData = Object.entries(statusCount).map(([statut, count]) => ({ statut, count }));

  // Stats rapides
  const openRisks    = risks.filter(r =>
    !["clos","résolu","fermé"].includes((r.statut || "").toLowerCase())).length;
  const openIssues   = issues.filter(i =>
    !["résolu","clos"].includes((i.statut || "").toLowerCase())).length;
  const openActions  = actions.filter(a =>
    !["terminé","clos","résolu","validé","done","fermé"].includes((a.statut || "").toLowerCase())).length;
  const criticalRisks = risks.filter(r =>
    ["élevé","elevé","eleve"].includes((r.impact || "").toLowerCase()) &&
    !["clos","résolu","fermé"].includes((r.statut || "").toLowerCase())).length;

  return (
    <Box>
      {/* ── Header ──────────────────────────────────────────────────────── */}
      <Box mb={3} display="flex" alignItems="center" gap={2}>
        <Box sx={{ width: 6, height: 32, borderRadius: 1, bgcolor: color }} />
        <Box>
          <Typography variant="h2">Governance Dashboard</Typography>
          <Typography variant="body2" color="text.secondary">
            Phase {cfg.label} — Registre RAID : {cfg.raidFile}
          </Typography>
        </Box>
        <Chip label={cfg.label} size="small"
          sx={{ bgcolor: `${color}20`, color, fontWeight: 700, ml: 1 }} />
      </Box>

      {/* ── Compteurs rapides ────────────────────────────────────────────── */}
      <Grid container spacing={2} mb={3}>
        {[
          { label: "Risques ouverts",   value: openRisks,    warn: openRisks > 3 },
          { label: "Risques critiques", value: criticalRisks, warn: criticalRisks > 0 },
          { label: "Issues ouvertes",   value: openIssues,   warn: openIssues > 2 },
          { label: "Actions ouvertes",  value: openActions,  warn: openActions > 3 },
          { label: "Décisions",         value: decisions.length, warn: false },
        ].map(stat => (
          <Grid item xs={6} sm={4} md={2.4} key={stat.label}>
            <Paper sx={{
              p: 2, textAlign: "center",
              border: `1px solid ${stat.warn ? RAG_COLORS.Rouge : color}30`,
            }}>
              <Typography variant="h3" fontWeight={800}
                sx={{ color: stat.warn ? RAG_COLORS.Rouge : color }}>
                {stat.value}
              </Typography>
              <Typography variant="caption" color="text.secondary">{stat.label}</Typography>
            </Paper>
          </Grid>
        ))}
      </Grid>

      {/* ── KPI Cards ────────────────────────────────────────────────────── */}
      {phaseKpis.length > 0 && (
        <Grid container spacing={2} mb={3}>
          {phaseKpis.map(k => (
            <Grid item xs={12} sm={6} md={3} key={k.kpi_id}>
              <KPICard kpi={k} />
            </Grid>
          ))}
        </Grid>
      )}

      {/* ── Graphique + stats ────────────────────────────────────────────── */}
      <Grid container spacing={2} mb={3}>
        <Grid item xs={12} md={5}>
          <Paper sx={{ p: 3 }}>
            <Typography variant="h5" mb={2}>Risques par statut</Typography>
            {chartData.length > 0 ? (
              <ResponsiveContainer width="100%" height={220}>
                <BarChart data={chartData} barSize={32}>
                  <CartesianGrid strokeDasharray="3 3" stroke="rgba(255,255,255,0.05)" />
                  <XAxis dataKey="statut" tick={{ fill: "#94A3B8", fontSize: 10 }} />
                  <YAxis tick={{ fill: "#94A3B8", fontSize: 11 }} allowDecimals={false} />
                  <ReTooltip
                    contentStyle={{ background: "#0F172A", border: "1px solid #334155" }}
                  />
                  <Bar dataKey="count" fill={color} radius={[4, 4, 0, 0]} name="Nb risques" />
                </BarChart>
              </ResponsiveContainer>
            ) : (
              <Typography variant="body2" color="text.secondary">
                Aucun risque pour cette phase.
              </Typography>
            )}
          </Paper>
        </Grid>

        <Grid item xs={12} md={7}>
          <Paper sx={{ p: 3 }}>
            <Typography variant="h5" mb={1}>Résumé RAID</Typography>
            <Grid container spacing={2}>
              {[
                { label: "Risques",   total: risks.length,     open: openRisks },
                { label: "Issues",    total: issues.length,    open: openIssues },
                { label: "Actions",   total: actions.length,   open: openActions },
                { label: "Décisions", total: decisions.length, open: null },
              ].map(item => (
                <Grid item xs={6} key={item.label}>
                  <Box sx={{
                    p: 1.5, borderRadius: 2,
                    bgcolor: "rgba(255,255,255,0.03)",
                    border: "1px solid rgba(255,255,255,0.06)",
                  }}>
                    <Typography variant="caption" color="text.secondary">{item.label}</Typography>
                    <Box display="flex" alignItems="baseline" gap={1} mt={0.5}>
                      <Typography variant="h4" fontWeight={700} sx={{ color }}>
                        {item.total}
                      </Typography>
                      {item.open !== null && (
                        <Typography variant="caption"
                          sx={{ color: item.open > 0 ? RAG_COLORS.Orange : RAG_COLORS.Vert }}>
                          {item.open} ouvert{item.open !== 1 ? "s" : ""}
                        </Typography>
                      )}
                    </Box>
                  </Box>
                </Grid>
              ))}
            </Grid>
          </Paper>
        </Grid>
      </Grid>

      {/* ── Registre RAID — onglets ──────────────────────────────────────── */}
      <Paper sx={{ p: 0, overflow: "hidden" }}>
        <Box sx={{ borderBottom: `1px solid rgba(255,255,255,0.08)`, px: 2, pt: 1 }}>
          <Tabs
            value={raidTab}
            onChange={(_, v) => setRaidTab(v)}
            TabIndicatorProps={{ style: { backgroundColor: color } }}
            sx={{
              "& .MuiTab-root": { color: "#64748B", fontSize: "0.78rem", minWidth: 80 },
              "& .Mui-selected": { color: `${color} !important`, fontWeight: 700 },
            }}
          >
            <Tab label={`Risques (${risks.length})`} />
            <Tab label={`Issues (${issues.length})`} />
            <Tab label={`Actions (${actions.length})`} />
            <Tab label={`Décisions (${decisions.length})`} />
          </Tabs>
        </Box>

        <Box p={2}>
          {raidTab === 0 && (
            <RaidTable
              title="Registre des Risques"
              rows={risks}
              columns={riskCols}
              color={color}
            />
          )}
          {raidTab === 1 && (
            <RaidTable
              title="Registre des Issues"
              rows={issues}
              columns={issueCols}
              color={color}
            />
          )}
          {raidTab === 2 && (
            <RaidTable
              title="Plan d'Actions"
              rows={actions}
              columns={actionCols}
              color={color}
            />
          )}
          {raidTab === 3 && (
            <RaidTable
              title="Registre des Décisions"
              rows={decisions}
              columns={decisionCols}
              color={color}
            />
          )}
        </Box>
      </Paper>
    </Box>
  );
};
