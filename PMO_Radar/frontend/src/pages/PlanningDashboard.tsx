import React from "react";
import { Box, Typography, Paper, Grid, Chip, CircularProgress } from "@mui/material";
import { useQuery } from "@tanstack/react-query";
import { BarChart, Bar, XAxis, YAxis, Tooltip, ResponsiveContainer,
         CartesianGrid, Cell } from "recharts";
import { DataGrid, GridColDef } from "@mui/x-data-grid";
import { fetchPlanning, fetchKPIs } from "../api/client";
import { KPICard } from "../components/kpi/KPICard";

const ST_COLOR: Record<string, string> = {
  "Terminé": "#16A34A", "En cours": "#0070F3",
  "Planifié": "#6B46C1", "Non démarré": "#94A3B8",
};

// Parse une date "JJ/MM/AAAA" (format renvoyé par l'API depuis parser.py) en Date JS.
// Retourne null si la valeur est absente ou dans un format inattendu.
function parseDate(raw?: string | null): Date | null {
  if (!raw) return null;
  const m = raw.trim().match(/^(\d{2})\/(\d{2})\/(\d{4})/);
  if (!m) return null;
  const [, d, mo, y] = m;
  return new Date(Number(y), Number(mo) - 1, Number(d));
}

// Une tâche est "en retard" si elle n'est pas Terminée ET que sa Date fin est déjà passée
// (même règle que le calcul du KPI Planning Adherence côté backend).
function isOverdue(t: any): boolean {
  if ((t.statut || "").trim() === "Terminé") return false;
  const end = parseDate(t.date_fin);
  if (!end) return false;
  const today = new Date();
  today.setHours(0, 0, 0, 0);
  return end < today;
}

const columns: GridColDef[] = [
  { field: "tache_jalon", headerName: "Tâche / Jalon", flex: 1, minWidth: 200 },
  { field: "phase",       headerName: "Phase",  width: 100 },
  { field: "date_debut",  headerName: "Début",  width: 110 },
  { field: "date_fin",    headerName: "Fin",    width: 110 },
  { field: "statut",      headerName: "Statut", width: 130,
    renderCell: p => (
      <Chip label={p.value || "—"} size="small"
            sx={{ bgcolor: (ST_COLOR[p.value] || "#94A3B8") + "20",
                  color: ST_COLOR[p.value] || "#94A3B8" }} />
    )},
  { field: "retard", headerName: "Retard", width: 100,
    valueGetter: (_, row) => isOverdue(row) ? "En retard" : "—",
    renderCell: p => p.value === "En retard"
      ? <Chip label="En retard" size="small" sx={{ bgcolor: "#DC262620", color: "#DC2626" }} />
      : <Typography variant="caption" color="text.secondary">—</Typography>,
  },
];

export const PlanningDashboard: React.FC = () => {
  const { data: tasks = [], isLoading: tl } = useQuery({
    queryKey: ["planning"], queryFn: fetchPlanning, refetchInterval: 30_000,
  });
  const { data: kpis = [], isLoading: kl } = useQuery({
    queryKey: ["kpis", "PREPARE"], queryFn: () => fetchKPIs("PREPARE"), refetchInterval: 30_000,
  });

  if (tl || kl) return <Box display="flex" justifyContent="center" mt={10}><CircularProgress /></Box>;

  const byStatus = Object.entries(
    tasks.reduce<Record<string, number>>((a, t: any) => {
      const s = t.statut || "Non démarré"; a[s] = (a[s] || 0) + 1; return a;
    }, {})
  ).map(([name, value]) => ({ name, value }));

  const planningKpis = kpis.filter(k => ["planning_adherence","resource_utilization"].includes(k.kpi_id));

  return (
    <Box>
      <Typography variant="h2" gutterBottom>Planning Dashboard</Typography>
      <Grid container spacing={2} mb={3}>
        {planningKpis.map(k => (
          <Grid item xs={12} sm={6} md={4} key={k.kpi_id}><KPICard kpi={k} /></Grid>
        ))}
        {[
          { label: "Total jalons",  value: tasks.length },
          { label: "Terminés",      value: tasks.filter((t: any) => t.statut === "Terminé").length },
          { label: "En retard",     value: tasks.filter((t: any) => isOverdue(t)).length },
        ].map(s => (
          <Grid item xs={6} sm={3} key={s.label}>
            <Paper sx={{ p: 2, textAlign: "center" }}>
              <Typography variant="h3" color="primary.main">{s.value}</Typography>
              <Typography variant="caption" color="text.secondary">{s.label}</Typography>
            </Paper>
          </Grid>
        ))}
      </Grid>

      <Grid container spacing={2} mb={3}>
        <Grid item xs={12} md={5}>
          <Paper sx={{ p: 3 }}>
            <Typography variant="h5" mb={2}>Répartition par statut</Typography>
            <ResponsiveContainer width="100%" height={250}>
              <BarChart data={byStatus}>
                <CartesianGrid strokeDasharray="3 3" stroke="rgba(255,255,255,0.05)" />
                <XAxis dataKey="name" tick={{ fill: "#94A3B8", fontSize: 11 }} />
                <YAxis tick={{ fill: "#94A3B8", fontSize: 11 }} />
                <Tooltip contentStyle={{ background: "#0F172A", border: "1px solid #334155" }} />
                <Bar dataKey="value" radius={[4, 4, 0, 0]}>
                  {byStatus.map(e => <Cell key={e.name} fill={ST_COLOR[e.name] || "#94A3B8"} />)}
                </Bar>
              </BarChart>
            </ResponsiveContainer>
          </Paper>
        </Grid>
        <Grid item xs={12} md={7}>
          <Paper sx={{ p: 3 }}>
            <Typography variant="h5" mb={2}>Macro-planning</Typography>
            <DataGrid rows={tasks} columns={columns} getRowId={(r: any) => r.id}
              pageSizeOptions={[10, 25]} initialState={{ pagination: { paginationModel: { pageSize: 10 } } }}
              sx={{ border: "none", "& .MuiDataGrid-cell": { borderColor: "rgba(255,255,255,0.05)" },
                   "& .MuiDataGrid-columnHeaders": { bgcolor: "rgba(255,255,255,0.03)" } }}
              disableRowSelectionOnClick />
          </Paper>
        </Grid>
      </Grid>
    </Box>
  );
};