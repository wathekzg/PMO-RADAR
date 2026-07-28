import React from "react";
import { Box, Typography, Paper, Grid, Chip, CircularProgress } from "@mui/material";
import { useQuery } from "@tanstack/react-query";
import { BarChart, Bar, XAxis, YAxis, CartesianGrid, Tooltip,
         ResponsiveContainer, Cell } from "recharts";
import { fetchKPIs } from "../api/client";
import { KPICard } from "../components/kpi/KPICard";
import { RAG_COLORS } from "../theme/theme";
import { api } from "../api/client";

interface MigMock {
  id: number; num_mock?: string; objet?: string;
  date?: string; volume_charge?: number; taux_reussite?: string;
}

export const DataMigrationDashboard: React.FC = () => {
  const { data: kpis = [] } = useQuery({
    queryKey: ["kpis", "REALIZE"],
    queryFn: () => fetchKPIs("REALIZE"),
    refetchInterval: 30_000,
  });

  // Fetch migration mocks directly via raw API (no dedicated hook needed)
  const { data: mocks = [], isLoading } = useQuery<MigMock[]>({
    queryKey: ["migration_mocks"],
    queryFn: () => api.get("/projects/1/migration_mocks").then(r => r.data).catch(() => []),
    refetchInterval: 30_000,
  });

  if (isLoading) return <Box display="flex" justifyContent="center" mt={10}><CircularProgress /></Box>;

  const migKpis = kpis.filter(k => k.kpi_id === "migration_success_rate");

  const mockData = mocks.map(m => ({
    label: `${m.num_mock} – ${m.objet}`,
    taux: parseFloat((m.taux_reussite || "0").replace("%", "")),
    volume: m.volume_charge || 0,
  }));

  const objectStats = [
    { label: "Material Master", volume: 15120, target: 15200 },
    { label: "Vendor Master",   volume: 2210,  target: 2200 },
    { label: "Customer Master", volume: 802,   target: 800 },
    { label: "Stocks initiaux", volume: 3,     target: 3 },
  ];

  return (
    <Box>
      <Typography variant="h2" gutterBottom>Data Migration Dashboard</Typography>
      <Grid container spacing={2} mb={3}>
        {migKpis.map(k => (
          <Grid item xs={12} sm={6} md={4} key={k.kpi_id}><KPICard kpi={k} /></Grid>
        ))}
        {objectStats.map(s => (
          <Grid item xs={6} sm={3} key={s.label}>
            <Paper sx={{ p: 2, textAlign: "center" }}>
              <Typography variant="h4" color="primary.main">
                {s.label === "Stocks initiaux" ? `${s.volume} plants` : s.volume.toLocaleString()}
              </Typography>
              <Typography variant="caption" color="text.secondary">{s.label}</Typography>
              <Chip label={s.volume >= s.target ? "✓ OK" : "⚠ Écart"} size="small"
                    sx={{ mt: 0.5, display: "block",
                          bgcolor: s.volume >= s.target ? RAG_COLORS.Vert+"20" : RAG_COLORS.Orange+"20",
                          color:   s.volume >= s.target ? RAG_COLORS.Vert : RAG_COLORS.Orange }} />
            </Paper>
          </Grid>
        ))}
      </Grid>

      <Grid container spacing={2}>
        <Grid item xs={12} md={6}>
          <Paper sx={{ p: 3 }}>
            <Typography variant="h5" mb={2}>Taux de réussite par mock</Typography>
            <ResponsiveContainer width="100%" height={260}>
              <BarChart data={mockData}>
                <CartesianGrid strokeDasharray="3 3" stroke="rgba(255,255,255,0.05)" />
                <XAxis dataKey="label" tick={{ fill: "#94A3B8", fontSize: 10 }} />
                <YAxis domain={[90, 100]} tick={{ fill: "#94A3B8", fontSize: 10 }} />
                <Tooltip contentStyle={{ background: "#0F172A", border: "1px solid #334155" }}
                         formatter={(v: number) => [`${v}%`]} />
                <Bar dataKey="taux" name="Taux réussite %" radius={[4,4,0,0]}>
                  {mockData.map((e, i) => (
                    <Cell key={i} fill={e.taux >= 98 ? RAG_COLORS.Vert : e.taux >= 95 ? RAG_COLORS.Orange : RAG_COLORS.Rouge} />
                  ))}
                </Bar>
              </BarChart>
            </ResponsiveContainer>
          </Paper>
        </Grid>
        <Grid item xs={12} md={6}>
          <Paper sx={{ p: 3 }}>
            <Typography variant="h5" mb={2}>Volumes migrés vs cibles</Typography>
            <ResponsiveContainer width="100%" height={260}>
              <BarChart data={objectStats}>
                <CartesianGrid strokeDasharray="3 3" stroke="rgba(255,255,255,0.05)" />
                <XAxis dataKey="label" tick={{ fill: "#94A3B8", fontSize: 10 }} />
                <YAxis tick={{ fill: "#94A3B8", fontSize: 10 }} />
                <Tooltip contentStyle={{ background: "#0F172A", border: "1px solid #334155" }} />
                <Bar dataKey="target" fill="rgba(148,163,184,0.2)" name="Cible" radius={[4,4,0,0]} />
                <Bar dataKey="volume" fill="#0070F3" name="Migré" radius={[4,4,0,0]} />
              </BarChart>
            </ResponsiveContainer>
          </Paper>
        </Grid>
      </Grid>
    </Box>
  );
};
