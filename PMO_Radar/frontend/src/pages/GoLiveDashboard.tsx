import React from "react";
import { Box, Typography, Paper, Grid, Chip, CircularProgress } from "@mui/material";
import { useQuery } from "@tanstack/react-query";
import { BarChart, Bar, XAxis, YAxis, CartesianGrid, Tooltip, ResponsiveContainer, Cell } from "recharts";
import { DataGrid, GridColDef } from "@mui/x-data-grid";
import { fetchTests, fetchKPIs, TestCase } from "../api/client";
import { KPICard } from "../components/kpi/KPICard";
import { RAG_COLORS } from "../theme/theme";

export const GoLiveDashboard: React.FC = () => {
  const { data: uat = [], isLoading } = useQuery({
    queryKey: ["tests", "DEPLOY", "UAT"],
    queryFn: () => fetchTests("DEPLOY", "UAT"),
    refetchInterval: 30_000,
  });
  const { data: kpis = [] } = useQuery({
    queryKey: ["kpis", "DEPLOY"],
    queryFn: () => fetchKPIs("DEPLOY"),
    refetchInterval: 30_000,
  });

  if (isLoading) return <Box display="flex" justifyContent="center" mt={10}><CircularProgress /></Box>;

  const deployKpis = kpis.filter(k =>
    ["uat_signoff_rate", "cutover_readiness", "golive_readiness"].includes(k.kpi_id)
  );

  const byModule = uat.reduce<Record<string, { signed: number; pending: number }>>((a, t) => {
    const m = t.module || "?";
    if (!a[m]) a[m] = { signed: 0, pending: 0 };
    if (t.signoff === "Signé") a[m].signed++; else a[m].pending++;
    return a;
  }, {});
  const moduleData = Object.entries(byModule).map(([module, v]) => ({ module, ...v }));

  const columns: GridColDef<TestCase>[] = [
    { field: "test_id",  headerName: "ID",        width: 90 },
    { field: "module",   headerName: "Module",    width: 100 },
    { field: "scenario", headerName: "Scénario",  flex: 1, minWidth: 200 },
    { field: "testeur",  headerName: "Key User",  width: 140 },
    { field: "resultat", headerName: "Résultat",  width: 100,
      renderCell: p => <Chip label={p.value || "—"} size="small"
        sx={{ bgcolor: p.value === "OK" ? RAG_COLORS.Vert+"20" : RAG_COLORS.Rouge+"20",
              color: p.value === "OK" ? RAG_COLORS.Vert : RAG_COLORS.Rouge }} /> },
    { field: "signoff",  headerName: "Sign-Off",  width: 110,
      renderCell: p => <Chip label={p.value || "—"} size="small"
        sx={{ bgcolor: p.value === "Signé" ? RAG_COLORS.Vert+"20" : "rgba(255,255,255,0.06)",
              color: p.value === "Signé" ? RAG_COLORS.Vert : "#94A3B8" }} /> },
  ];

  return (
    <Box>
      <Typography variant="h2" gutterBottom>Go-Live Dashboard</Typography>
      <Grid container spacing={2} mb={3}>
        {deployKpis.map(k => (
          <Grid item xs={12} sm={6} md={4} key={k.kpi_id}><KPICard kpi={k} /></Grid>
        ))}
        {[
          { label: "Total UAT", value: uat.length },
          { label: "Signés",    value: uat.filter(t => t.signoff === "Signé").length, color: RAG_COLORS.Vert },
          { label: "Refusés",   value: uat.filter(t => t.signoff === "Refusé").length, color: RAG_COLORS.Rouge },
        ].map(s => (
          <Grid item xs={4} key={s.label}>
            <Paper sx={{ p: 2, textAlign: "center" }}>
              <Typography variant="h3" sx={{ color: (s as any).color || "text.primary" }}>{s.value}</Typography>
              <Typography variant="caption" color="text.secondary">{s.label}</Typography>
            </Paper>
          </Grid>
        ))}
      </Grid>

      <Grid container spacing={2} mb={3}>
        <Grid item xs={12} md={5}>
          <Paper sx={{ p: 3 }}>
            <Typography variant="h5" mb={2}>UAT Sign-Off par module</Typography>
            <ResponsiveContainer width="100%" height={240}>
              <BarChart data={moduleData}>
                <CartesianGrid strokeDasharray="3 3" stroke="rgba(255,255,255,0.05)" />
                <XAxis dataKey="module" tick={{ fill: "#94A3B8", fontSize: 11 }} />
                <YAxis tick={{ fill: "#94A3B8", fontSize: 11 }} />
                <Tooltip contentStyle={{ background: "#0F172A", border: "1px solid #334155" }} />
                <Bar dataKey="signed"  fill={RAG_COLORS.Vert}   name="Signé"   radius={[4,4,0,0]} />
                <Bar dataKey="pending" fill={RAG_COLORS.Orange} name="Pending" radius={[4,4,0,0]} />
              </BarChart>
            </ResponsiveContainer>
          </Paper>
        </Grid>
        <Grid item xs={12} md={7}>
          <Paper sx={{ p: 3 }}>
            <Typography variant="h5" mb={2}>Scénarios UAT</Typography>
            <DataGrid rows={uat} columns={columns} getRowId={r => r.id}
              pageSizeOptions={[8, 20]} initialState={{ pagination: { paginationModel: { pageSize: 8 } } }}
              sx={{ border: "none", "& .MuiDataGrid-cell": { borderColor: "rgba(255,255,255,0.05)" },
                   "& .MuiDataGrid-columnHeaders": { bgcolor: "rgba(255,255,255,0.03)" } }}
              disableRowSelectionOnClick />
          </Paper>
        </Grid>
      </Grid>
    </Box>
  );
};
