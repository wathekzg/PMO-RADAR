import React from "react";
import { Box, Typography, Paper, Grid, Chip, CircularProgress } from "@mui/material";
import { useQuery } from "@tanstack/react-query";
import { PieChart, Pie, Cell, Tooltip, ResponsiveContainer,
         BarChart, Bar, XAxis, YAxis, CartesianGrid, Legend } from "recharts";
import { DataGrid, GridColDef } from "@mui/x-data-grid";
import { fetchTests, fetchKPIs, TestCase } from "../api/client";
import { KPICard } from "../components/kpi/KPICard";
import { RAG_COLORS } from "../theme/theme";

const RES_COLOR: Record<string, string> = { OK: RAG_COLORS.Vert, KO: RAG_COLORS.Rouge, "En cours": RAG_COLORS.Orange };

const columns: GridColDef<TestCase>[] = [
  { field: "test_id",   headerName: "ID",       width: 90 },
  { field: "phase",     headerName: "Phase",    width: 90 },
  { field: "test_type", headerName: "Type",     width: 110 },
  { field: "module",    headerName: "Module",   width: 100 },
  { field: "scenario",  headerName: "Scénario", flex: 1, minWidth: 200 },
  { field: "testeur",   headerName: "Testeur",  width: 130 },
  { field: "resultat",  headerName: "Résultat", width: 100,
    renderCell: p => <Chip label={p.value || "—"} size="small"
      sx={{ bgcolor: (RES_COLOR[p.value] || "#94A3B8") + "20",
            color: RES_COLOR[p.value] || "#94A3B8", fontWeight: 700 }} /> },
  { field: "signoff",   headerName: "Signoff",  width: 100 },
];

export const TestingDashboard: React.FC = () => {
  const { data: tests = [], isLoading } = useQuery({
    queryKey: ["tests"], queryFn: () => fetchTests(), refetchInterval: 30_000,
  });
  const { data: kpis = [] } = useQuery({
    queryKey: ["kpis", "REALIZE"], queryFn: () => fetchKPIs("REALIZE"), refetchInterval: 30_000,
  });

  if (isLoading) return <Box display="flex" justifyContent="center" mt={10}><CircularProgress /></Box>;

  const ok = tests.filter(t => t.resultat === "OK").length;
  const ko = tests.filter(t => t.resultat === "KO").length;
  const enc = tests.filter(t => t.resultat === "En cours").length;
  const pieData = [
    { name: "OK",      value: ok,  fill: RAG_COLORS.Vert },
    { name: "KO",      value: ko,  fill: RAG_COLORS.Rouge },
    { name: "En cours",value: enc, fill: RAG_COLORS.Orange },
  ].filter(d => d.value > 0);

  const byType = tests.reduce<Record<string, { ok: number; ko: number }>>((a, t) => {
    const tp = t.test_type || "?";
    if (!a[tp]) a[tp] = { ok: 0, ko: 0 };
    if (t.resultat === "OK") a[tp].ok++; else if (t.resultat === "KO") a[tp].ko++;
    return a;
  }, {});
  const typeData = Object.entries(byType).map(([type, v]) => ({ type, ...v }));
  const testKpis = kpis.filter(k => ["test_pass_rate","defect_density"].includes(k.kpi_id));

  return (
    <Box>
      <Typography variant="h2" gutterBottom>Testing Dashboard</Typography>
      <Grid container spacing={2} mb={3}>
        {testKpis.map(k => <Grid item xs={12} sm={6} md={3} key={k.kpi_id}><KPICard kpi={k} /></Grid>)}
        {[
          { label: "Total cas", value: tests.length },
          { label: "OK",        value: ok,           color: RAG_COLORS.Vert },
          { label: "KO",        value: ko,           color: RAG_COLORS.Rouge },
          { label: "En cours",  value: enc,          color: RAG_COLORS.Orange },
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
        <Grid item xs={12} md={4}>
          <Paper sx={{ p: 3 }}>
            <Typography variant="h5" mb={2}>Résultats globaux</Typography>
            <ResponsiveContainer width="100%" height={240}>
              <PieChart>
                <Pie data={pieData} cx="50%" cy="50%" innerRadius={55} outerRadius={90}
                     paddingAngle={3} dataKey="value"
                     label={({ name, percent }) => `${name} ${(percent * 100).toFixed(0)}%`}>
                  {pieData.map(e => <Cell key={e.name} fill={e.fill} />)}
                </Pie>
                <Tooltip contentStyle={{ background: "#0F172A", border: "1px solid #334155" }} />
              </PieChart>
            </ResponsiveContainer>
          </Paper>
        </Grid>
        <Grid item xs={12} md={4}>
          <Paper sx={{ p: 3 }}>
            <Typography variant="h5" mb={2}>OK / KO par type de test</Typography>
            <ResponsiveContainer width="100%" height={240}>
              <BarChart data={typeData}>
                <CartesianGrid strokeDasharray="3 3" stroke="rgba(255,255,255,0.05)" />
                <XAxis dataKey="type" tick={{ fill: "#94A3B8", fontSize: 10 }} />
                <YAxis tick={{ fill: "#94A3B8", fontSize: 10 }} />
                <Tooltip contentStyle={{ background: "#0F172A", border: "1px solid #334155" }} />
                <Legend />
                <Bar dataKey="ok" fill={RAG_COLORS.Vert} name="OK" radius={[4,4,0,0]} />
                <Bar dataKey="ko" fill={RAG_COLORS.Rouge} name="KO" radius={[4,4,0,0]} />
              </BarChart>
            </ResponsiveContainer>
          </Paper>
        </Grid>
        <Grid item xs={12} md={4}>
          <Paper sx={{ p: 3 }}>
            <Typography variant="h5" mb={2}>Cas de test (UAT sign-off)</Typography>
            {tests.filter(t => t.test_type === "UAT").map(t => (
              <Box key={t.id} display="flex" justifyContent="space-between" mb={1}
                   p={1} bgcolor="rgba(255,255,255,0.03)" borderRadius={1}>
                <Typography variant="body2">{t.test_id} — {t.module}</Typography>
                <Chip label={t.signoff || "—"} size="small"
                      sx={{ bgcolor: t.signoff === "Signé" ? RAG_COLORS.Vert + "20" : "rgba(255,255,255,0.06)",
                            color: t.signoff === "Signé" ? RAG_COLORS.Vert : "#94A3B8" }} />
              </Box>
            ))}
          </Paper>
        </Grid>
      </Grid>
      <Paper sx={{ p: 3 }}>
        <Typography variant="h5" mb={2}>Tous les cas de test</Typography>
        <DataGrid rows={tests} columns={columns} getRowId={r => r.id}
          pageSizeOptions={[10, 25]} initialState={{ pagination: { paginationModel: { pageSize: 10 } } }}
          sx={{ border: "none", "& .MuiDataGrid-cell": { borderColor: "rgba(255,255,255,0.05)" },
               "& .MuiDataGrid-columnHeaders": { bgcolor: "rgba(255,255,255,0.03)" } }}
          disableRowSelectionOnClick />
      </Paper>
    </Box>
  );
};
