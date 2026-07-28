import React from "react";
import {
  RadarChart, PolarGrid, PolarAngleAxis, PolarRadiusAxis,
  Radar, ResponsiveContainer, Tooltip, Legend,
} from "recharts";
import { Box, Typography } from "@mui/material";
import { KPI } from "../../api/client";

const KEY_KPI_IDS = [
  "planning_adherence", "workshop_progress", "wricef_progress",
  "test_pass_rate", "migration_success_rate", "user_adoption",
];

export const KPIRadarChart: React.FC<{ kpis: KPI[] }> = ({ kpis }) => {
  const map = Object.fromEntries(kpis.map(k => [k.kpi_id, k.value]));
  const data = KEY_KPI_IDS.map(id => ({
    subject: id.replace(/_/g, " ").replace(/\b\w/g, c => c.toUpperCase()),
    value: map[id] ?? 0,
    fullMark: 100,
  }));
  return (
    <Box>
      <Typography variant="h5" mb={2}>Programme Health Radar</Typography>
      <ResponsiveContainer width="100%" height={300}>
        <RadarChart data={data}>
          <PolarGrid stroke="rgba(255,255,255,0.08)" />
          <PolarAngleAxis dataKey="subject" tick={{ fill: "#94A3B8", fontSize: 10 }} />
          <PolarRadiusAxis domain={[0, 100]} tick={{ fill: "#94A3B8", fontSize: 9 }} />
          <Radar name="Actuel" dataKey="value" stroke="#0070F3" fill="#0070F3" fillOpacity={0.22} strokeWidth={2} />
          <Radar name="Cible" dataKey="fullMark" stroke="rgba(255,255,255,0.12)" fill="transparent" strokeDasharray="4 2" />
          <Tooltip contentStyle={{ background: "#0F172A", border: "1px solid #334155" }}
                   formatter={(v: number) => [`${v.toFixed(1)}%`]} />
          <Legend />
        </RadarChart>
      </ResponsiveContainer>
    </Box>
  );
};
