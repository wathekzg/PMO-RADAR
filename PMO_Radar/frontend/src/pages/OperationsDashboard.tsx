import React from "react";
import { Box, Typography, Paper, Grid, Chip, CircularProgress } from "@mui/material";
import { useQuery } from "@tanstack/react-query";
import { BarChart, Bar, XAxis, YAxis, CartesianGrid, Tooltip,
         ResponsiveContainer, Cell, LineChart, Line, Legend } from "recharts";
import { DataGrid, GridColDef } from "@mui/x-data-grid";
import { fetchTickets, fetchKPIs } from "../api/client";
import { KPICard } from "../components/kpi/KPICard";
import { RAG_COLORS } from "../theme/theme";

const P_COLOR: Record<string, string> = { P1: RAG_COLORS.Rouge, P2: RAG_COLORS.Orange, P3: "#0070F3" };

const columns: GridColDef[] = [
  { field: "ticket_id",    headerName: "ID",         width: 90 },
  { field: "module",       headerName: "Module",     width: 100 },
  { field: "priorite",     headerName: "Priorité",   width: 90,
    renderCell: p => <Chip label={p.value} size="small"
      sx={{ bgcolor: (P_COLOR[p.value] || "#94A3B8") + "20",
            color: P_COLOR[p.value] || "#94A3B8", fontWeight: 700 }} /> },
  { field: "sla",          headerName: "SLA cible",  width: 100 },
  { field: "sla_respecte", headerName: "SLA OK?",    width: 90,
    renderCell: p => <Chip label={p.value === "O" ? "✓" : p.value === "N" ? "✗" : "—"} size="small"
      sx={{ bgcolor: p.value === "O" ? RAG_COLORS.Vert + "20" : RAG_COLORS.Rouge + "20",
            color: p.value === "O" ? RAG_COLORS.Vert : p.value === "N" ? RAG_COLORS.Rouge : "#94A3B8" }} /> },
  { field: "statut",       headerName: "Statut",     width: 110,
    renderCell: p => <Chip label={p.value || "—"} size="small"
      sx={{ bgcolor: p.value === "Résolu" ? RAG_COLORS.Vert + "20" : "rgba(255,255,255,0.06)" }} /> },
];

export const OperationsDashboard: React.FC = () => {
  const { data: tickets = [], isLoading } = useQuery({
    queryKey: ["tickets"], queryFn: fetchTickets, refetchInterval: 30_000,
  });
  const { data: kpis = [] } = useQuery({
    queryKey: ["kpis", "RUN"], queryFn: () => fetchKPIs("RUN"), refetchInterval: 30_000,
  });

  if (isLoading) return <Box display="flex" justifyContent="center" mt={10}><CircularProgress /></Box>;

  const runKpis = kpis.filter(k => ["sla_compliance","user_adoption","ci_delivery_rate"].includes(k.kpi_id));

  const byModule = tickets.reduce((a: Record<string, number>, t: any) => {
    const m = t.module || "?"; a[m] = (a[m] || 0) + 1; return a;
  }, {} as Record<string, number>);
  const moduleData = Object.entries(byModule).map(([module, count]) => ({ module, count }));

  return (
    <Box>
      <Typography variant="h2" gutterBottom>Operations Dashboard (Hypercare & Run)</Typography>
      <Grid container spacing={2} mb={3}>
        {runKpis.map(k => <Grid item xs={12} sm={6} md={3} key={k.kpi_id}><KPICard kpi={k} /></Grid>)}
        {[
          { label: "Total tickets",      value: tickets.length },
          { label: "SLA respecté",       value: tickets.filter((t: any) => t.sla_respecte === "O").length, color: RAG_COLORS.Vert },
          { label: "Tickets ouverts",    value: tickets.filter((t: any) => t.statut === "Ouvert").length,  color: RAG_COLORS.Orange },
        ].map(s => (
          <Grid item xs={6} sm={3} key={s.label}>
            <Paper sx={{ p: 2, textAlign: "center" }}>
              <Typography variant="h3" sx={{ color: s.color || "text.primary" }}>{s.value}</Typography>
              <Typography variant="caption" color="text.secondary">{s.label}</Typography>
            </Paper>
          </Grid>
        ))}
      </Grid>
      <Grid container spacing={2} mb={3}>
        <Grid item xs={12} md={5}>
          <Paper sx={{ p: 3 }}>
            <Typography variant="h5" mb={2}>Tickets par module</Typography>
            <ResponsiveContainer width="100%" height={240}>
              <BarChart data={moduleData}>
                <CartesianGrid strokeDasharray="3 3" stroke="rgba(255,255,255,0.05)" />
                <XAxis dataKey="module" tick={{ fill: "#94A3B8", fontSize: 11 }} />
                <YAxis tick={{ fill: "#94A3B8", fontSize: 11 }} />
                <Tooltip contentStyle={{ background: "#0F172A", border: "1px solid #334155" }} />
                <Bar dataKey="count" fill="#16A34A" radius={[4,4,0,0]} />
              </BarChart>
            </ResponsiveContainer>
          </Paper>
        </Grid>
        <Grid item xs={12} md={7}>
          <Paper sx={{ p: 3 }}>
            <Typography variant="h5" mb={2}>Support tickets</Typography>
            <DataGrid rows={tickets} columns={columns} getRowId={(r: any) => r.id}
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
