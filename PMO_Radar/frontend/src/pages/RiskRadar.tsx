import React from "react";
import { Box, Typography, Paper, Grid, Chip, CircularProgress } from "@mui/material";
import { useQuery } from "@tanstack/react-query";
import { ScatterChart, Scatter, XAxis, YAxis, CartesianGrid,
         Tooltip, ResponsiveContainer, Cell } from "recharts";
import { DataGrid, GridColDef } from "@mui/x-data-grid";
import { fetchRisks, Risk } from "../api/client";
import { RAG_COLORS } from "../theme/theme";

const IMPACT_VAL: Record<string, number> = { Élevé: 3, Moyen: 2, Faible: 1 };
const PROB_VAL:   Record<string, number> = { Élevée: 3, Moyenne: 2, Faible: 1 };

const riskColor = (impact: string, prob: string) => {
  const score = (IMPACT_VAL[impact] || 1) * (PROB_VAL[prob] || 1);
  if (score >= 6) return RAG_COLORS.Rouge;
  if (score >= 3) return RAG_COLORS.Orange;
  return RAG_COLORS.Vert;
};

const columns: GridColDef<Risk>[] = [
  { field: "rid_id",     headerName: "ID",          width: 80 },
  { field: "phase",      headerName: "Phase",        width: 90 },
  { field: "description",headerName: "Description",  flex: 1, minWidth: 200 },
  { field: "impact",     headerName: "Impact",       width: 100,
    renderCell: p => <Chip label={p.value} size="small"
      sx={{ bgcolor: p.value === "Élevé" ? RAG_COLORS.Rouge + "25" : "transparent",
            color: p.value === "Élevé" ? RAG_COLORS.Rouge : "inherit" }} /> },
  { field: "probabilite",headerName: "Probabilité",  width: 110 },
  { field: "responsable",headerName: "Responsable",  width: 140 },
  { field: "statut",     headerName: "Statut",       width: 110,
    renderCell: p => <Chip label={p.value || "—"} size="small"
      sx={{ bgcolor: p.value === "Clos" ? RAG_COLORS.Vert + "20" : "rgba(255,255,255,0.06)" }} /> },
];

export const RiskRadar: React.FC = () => {
  const { data: risks = [], isLoading } = useQuery({
    queryKey: ["risks"],
    queryFn: () => fetchRisks(),
    refetchInterval: 30_000,
  });

  const scatterData = risks.map(r => ({
    ...r,
    x: PROB_VAL[r.probabilite || ""] || 1,
    y: IMPACT_VAL[r.impact || ""] || 1,
    color: riskColor(r.impact || "", r.probabilite || ""),
  }));

  const stats = {
    total: risks.length,
    rouge: risks.filter(r => riskColor(r.impact||"", r.probabilite||"") === RAG_COLORS.Rouge).length,
    orange: risks.filter(r => riskColor(r.impact||"", r.probabilite||"") === RAG_COLORS.Orange).length,
    open: risks.filter(r => !["Clos","Résolu"].includes(r.statut||"")).length,
  };

  if (isLoading) return <Box display="flex" justifyContent="center" mt={10}><CircularProgress /></Box>;

  return (
    <Box>
      <Typography variant="h2" gutterBottom>Risk Radar</Typography>
      <Grid container spacing={2} mb={3}>
        {[
          { label: "Total risques",  value: stats.total,  color: "text.primary" },
          { label: "Critiques",      value: stats.rouge,  color: RAG_COLORS.Rouge },
          { label: "Modérés",        value: stats.orange, color: RAG_COLORS.Orange },
          { label: "Ouverts",        value: stats.open,   color: RAG_COLORS.Orange },
        ].map(s => (
          <Grid item xs={6} sm={3} key={s.label}>
            <Paper sx={{ p: 2, textAlign: "center" }}>
              <Typography variant="h2" sx={{ color: s.color }}>{s.value}</Typography>
              <Typography variant="caption" color="text.secondary">{s.label}</Typography>
            </Paper>
          </Grid>
        ))}
      </Grid>

      <Grid container spacing={2} mb={3}>
        <Grid item xs={12} md={5}>
          <Paper sx={{ p: 3 }}>
            <Typography variant="h5" mb={2}>Heatmap Probabilité × Impact</Typography>
            <ResponsiveContainer width="100%" height={280}>
              <ScatterChart margin={{ top: 10, right: 10, bottom: 20, left: 10 }}>
                <CartesianGrid stroke="rgba(255,255,255,0.05)" />
                <XAxis type="number" dataKey="x" domain={[0, 4]} name="Probabilité"
                       tickFormatter={v => ["","Faible","Moyenne","Élevée"][v] || ""}
                       tick={{ fill: "#94A3B8", fontSize: 11 }} />
                <YAxis type="number" dataKey="y" domain={[0, 4]} name="Impact"
                       tickFormatter={v => ["","Faible","Moyen","Élevé"][v] || ""}
                       tick={{ fill: "#94A3B8", fontSize: 11 }} />
                <Tooltip cursor={{ strokeDasharray: "3 3" }}
                         contentStyle={{ background: "#0F172A", border: "1px solid #334155" }}
                         formatter={(_v: number, name: string, props: any) =>
                           [props.payload.description?.substring(0, 50) + "…", "Risque"]} />
                <Scatter data={scatterData} name="Risques">
                  {scatterData.map((entry, i) => (
                    <Cell key={i} fill={entry.color} opacity={0.85} />
                  ))}
                </Scatter>
              </ScatterChart>
            </ResponsiveContainer>
          </Paper>
        </Grid>
        <Grid item xs={12} md={7}>
          <Paper sx={{ p: 3 }}>
            <Typography variant="h5" mb={2}>Registre des risques</Typography>
            <DataGrid rows={risks} columns={columns} getRowId={r => r.id}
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
