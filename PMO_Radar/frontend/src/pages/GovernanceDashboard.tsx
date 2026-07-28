import React from "react";
import { Box, Typography, Paper, Grid, Chip, CircularProgress } from "@mui/material";
import { useQuery } from "@tanstack/react-query";
import { BarChart, Bar, XAxis, YAxis, CartesianGrid, Tooltip, ResponsiveContainer, Cell } from "recharts";
import { DataGrid, GridColDef } from "@mui/x-data-grid";
import { fetchRisks, fetchKPIs, Risk } from "../api/client";
import { KPICard } from "../components/kpi/KPICard";
import { RAG_COLORS } from "../theme/theme";

const columns: GridColDef<Risk>[] = [
  { field: "rid_id",      headerName: "ID",          width: 80 },
  { field: "phase",       headerName: "Phase",       width: 90 },
  { field: "description", headerName: "Issue",       flex: 1, minWidth: 200 },
  { field: "priorite",    headerName: "Priorité",    width: 100 },
  { field: "responsable", headerName: "Responsable", width: 140 },
  { field: "date",        headerName: "Date",        width: 110 },
  { field: "statut",      headerName: "Statut",      width: 110,
    renderCell: p => <Chip label={p.value || "—"} size="small"
      sx={{ bgcolor: p.value === "Résolu" ? RAG_COLORS.Vert + "20" : "rgba(255,255,255,0.06)",
            color: p.value === "Résolu" ? RAG_COLORS.Vert : "#94A3B8" }} />
  },
];

export const GovernanceDashboard: React.FC = () => {
  const { data: issues = [], isLoading } = useQuery({
    queryKey: ["issues"], queryFn: () => fetchRisks(), refetchInterval: 30_000,
  });
  const { data: kpis = [] } = useQuery({
    queryKey: ["kpis", "ALL"], queryFn: () => fetchKPIs(), refetchInterval: 30_000,
  });

  if (isLoading) return <Box display="flex" justifyContent="center" mt={10}><CircularProgress /></Box>;

  const govKpis = kpis.filter(k =>
    ["issue_closure_rate","action_closure_rate","decision_velocity","open_critical_risks"].includes(k.kpi_id)
  );

  const byPhase = issues.reduce<Record<string, number>>((a, i) => {
    const p = i.phase || "?"; a[p] = (a[p] || 0) + 1; return a;
  }, {});
  const phaseData = Object.entries(byPhase).map(([phase, count]) => ({ phase, count }));

  return (
    <Box>
      <Typography variant="h2" gutterBottom>Governance Dashboard</Typography>
      <Grid container spacing={2} mb={3}>
        {govKpis.map(k => <Grid item xs={12} sm={6} md={3} key={k.kpi_id}><KPICard kpi={k} /></Grid>)}
      </Grid>
      <Grid container spacing={2} mb={3}>
        <Grid item xs={12} md={5}>
          <Paper sx={{ p: 3 }}>
            <Typography variant="h5" mb={2}>Risques / Issues par phase</Typography>
            <ResponsiveContainer width="100%" height={240}>
              <BarChart data={phaseData}>
                <CartesianGrid strokeDasharray="3 3" stroke="rgba(255,255,255,0.05)" />
                <XAxis dataKey="phase" tick={{ fill: "#94A3B8", fontSize: 11 }} />
                <YAxis tick={{ fill: "#94A3B8", fontSize: 11 }} />
                <Tooltip contentStyle={{ background: "#0F172A", border: "1px solid #334155" }} />
                <Bar dataKey="count" fill="#0070F3" radius={[4,4,0,0]} name="Nb items" />
              </BarChart>
            </ResponsiveContainer>
          </Paper>
        </Grid>
        <Grid item xs={12} md={7}>
          <Paper sx={{ p: 3 }}>
            <Typography variant="h5" mb={2}>Registre RAID</Typography>
            <DataGrid rows={issues} columns={columns} getRowId={r => r.id}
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
