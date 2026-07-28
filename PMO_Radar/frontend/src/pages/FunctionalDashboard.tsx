import React from "react";
import { Box, Typography, Paper, Grid, Chip, CircularProgress } from "@mui/material";
import { useQuery } from "@tanstack/react-query";
import { PieChart, Pie, Cell, Tooltip, ResponsiveContainer, Legend,
         BarChart, Bar, XAxis, YAxis, CartesianGrid } from "recharts";
import { DataGrid, GridColDef } from "@mui/x-data-grid";
import { fetchFitGap, fetchWRICEF, fetchKPIs, FitGapItem, WRICEFItem } from "../api/client";
import { KPICard } from "../components/kpi/KPICard";
import { RAG_COLORS } from "../theme/theme";

const fgCols: GridColDef<FitGapItem>[] = [
  { field: "fg_id",   headerName: "ID",       width: 80 },
  { field: "module",  headerName: "Module",   width: 100 },
  { field: "besoin",  headerName: "Besoin",   flex: 1, minWidth: 200 },
  { field: "fit_gap", headerName: "Fit/Gap",  width: 90,
    renderCell: p => <Chip label={p.value} size="small"
      sx={{ bgcolor: p.value === "Fit" ? RAG_COLORS.Vert + "20" : RAG_COLORS.Rouge + "20",
            color: p.value === "Fit" ? RAG_COLORS.Vert : RAG_COLORS.Rouge }} /> },
  { field: "priorite",headerName: "Priorité", width: 100 },
];

const wrCols: GridColDef<WRICEFItem>[] = [
  { field: "wricef_id",   headerName: "ID",        width: 90 },
  { field: "type",        headerName: "Type",      width: 110 },
  { field: "module",      headerName: "Module",    width: 100 },
  { field: "description", headerName: "Description", flex: 1, minWidth: 180 },
  { field: "developpeur", headerName: "Développeur", width: 130 },
  { field: "statut",      headerName: "Statut",   width: 120,
    renderCell: p => <Chip label={p.value || "—"} size="small"
      sx={{ bgcolor: p.value === "Terminé" ? RAG_COLORS.Vert + "20" : "rgba(255,255,255,0.06)",
            color: p.value === "Terminé" ? RAG_COLORS.Vert : "inherit" }} /> },
];

export const FunctionalDashboard: React.FC = () => {
  const { data: fg = [], isLoading: fl } = useQuery({ queryKey: ["fitgap"], queryFn: fetchFitGap, refetchInterval: 30_000 });
  const { data: wr = [], isLoading: wl } = useQuery({ queryKey: ["wricef"], queryFn: fetchWRICEF, refetchInterval: 30_000 });
  const { data: kpis = [] } = useQuery({ queryKey: ["kpis", "EXPLORE"], queryFn: () => fetchKPIs("EXPLORE"), refetchInterval: 30_000 });

  if (fl || wl) return <Box display="flex" justifyContent="center" mt={10}><CircularProgress /></Box>;

  const fgPie = [
    { name: "Fit",  value: fg.filter(f => f.fit_gap === "Fit").length,  fill: RAG_COLORS.Vert },
    { name: "Gap",  value: fg.filter(f => f.fit_gap === "Gap").length,  fill: RAG_COLORS.Rouge },
  ];

  const byModule = fg.reduce<Record<string, { fit: number; gap: number }>>((a, f) => {
    const m = f.module || "?";
    if (!a[m]) a[m] = { fit: 0, gap: 0 };
    if (f.fit_gap === "Fit") a[m].fit++; else a[m].gap++;
    return a;
  }, {});
  const moduleData = Object.entries(byModule).map(([module, v]) => ({ module, ...v }));
  const exploreKpis = kpis.filter(k => ["fit_standard_pct","wricef_progress","open_gaps","workshop_progress","deliverable_validation_rate"].includes(k.kpi_id));

  return (
    <Box>
      <Typography variant="h2" gutterBottom>Functional Dashboard (Explore)</Typography>
      <Grid container spacing={2} mb={3}>
        {exploreKpis.map(k => <Grid item xs={12} sm={6} md={3} key={k.kpi_id}><KPICard kpi={k} /></Grid>)}
      </Grid>
      <Grid container spacing={2} mb={3}>
        <Grid item xs={12} md={3}>
          <Paper sx={{ p: 3 }}>
            <Typography variant="h5" mb={2}>Fit vs Gap</Typography>
            <ResponsiveContainer width="100%" height={220}>
              <PieChart>
                <Pie data={fgPie} cx="50%" cy="50%" innerRadius={50} outerRadius={85}
                     paddingAngle={4} dataKey="value"
                     label={({ name, percent }) => `${name} ${(percent * 100).toFixed(0)}%`}>
                  {fgPie.map(e => <Cell key={e.name} fill={e.fill} />)}
                </Pie>
                <Tooltip contentStyle={{ background: "#0F172A", border: "1px solid #334155" }} />
              </PieChart>
            </ResponsiveContainer>
          </Paper>
        </Grid>
        <Grid item xs={12} md={4}>
          <Paper sx={{ p: 3 }}>
            <Typography variant="h5" mb={2}>Fit/Gap par module</Typography>
            <ResponsiveContainer width="100%" height={220}>
              <BarChart data={moduleData}>
                <CartesianGrid strokeDasharray="3 3" stroke="rgba(255,255,255,0.05)" />
                <XAxis dataKey="module" tick={{ fill: "#94A3B8", fontSize: 10 }} />
                <YAxis tick={{ fill: "#94A3B8", fontSize: 10 }} />
                <Tooltip contentStyle={{ background: "#0F172A", border: "1px solid #334155" }} />
                <Legend />
                <Bar dataKey="fit" fill={RAG_COLORS.Vert} name="Fit" radius={[4,4,0,0]} />
                <Bar dataKey="gap" fill={RAG_COLORS.Rouge} name="Gap" radius={[4,4,0,0]} />
              </BarChart>
            </ResponsiveContainer>
          </Paper>
        </Grid>
        <Grid item xs={12} md={5}>
          <Paper sx={{ p: 3 }}>
            <Typography variant="h5" mb={2}>Fit-Gap Register</Typography>
            <DataGrid rows={fg} columns={fgCols} getRowId={r => r.id}
              pageSizeOptions={[8, 20]} initialState={{ pagination: { paginationModel: { pageSize: 8 } } }}
              sx={{ border: "none", "& .MuiDataGrid-cell": { borderColor: "rgba(255,255,255,0.05)" },
                   "& .MuiDataGrid-columnHeaders": { bgcolor: "rgba(255,255,255,0.03)" } }}
              disableRowSelectionOnClick />
          </Paper>
        </Grid>
      </Grid>
      <Paper sx={{ p: 3 }}>
        <Typography variant="h5" mb={2}>WRICEF Register</Typography>
        <DataGrid rows={wr} columns={wrCols} getRowId={r => r.id}
          pageSizeOptions={[10, 25]} initialState={{ pagination: { paginationModel: { pageSize: 10 } } }}
          sx={{ border: "none", "& .MuiDataGrid-cell": { borderColor: "rgba(255,255,255,0.05)" },
               "& .MuiDataGrid-columnHeaders": { bgcolor: "rgba(255,255,255,0.03)" } }}
          disableRowSelectionOnClick />
      </Paper>
    </Box>
  );
};
