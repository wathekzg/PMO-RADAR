import React from "react";
import { PieChart, Pie, Cell, Tooltip, ResponsiveContainer, Legend } from "recharts";
import { Box, Typography } from "@mui/material";
import { KPI } from "../../api/client";
import { PHASE_COLORS } from "../../theme/theme";

export const PhasePieChart: React.FC<{ kpis: KPI[]; title: string }> = ({ kpis, title }) => {
  const byPhase = kpis.reduce<Record<string, number>>((acc, k) => {
    const p = k.phase || "ALL";
    acc[p] = (acc[p] ?? 0) + 1;
    return acc;
  }, {});
  const data = Object.entries(byPhase).map(([phase, count]) => ({ name: phase, value: count }));
  return (
    <Box>
      <Typography variant="h5" mb={2}>{title}</Typography>
      <ResponsiveContainer width="100%" height={260}>
        <PieChart>
          <Pie data={data} cx="50%" cy="50%" innerRadius={55} outerRadius={95}
               paddingAngle={3} dataKey="value"
               label={({ name, percent }) => `${name} ${(percent * 100).toFixed(0)}%`}
               labelLine={{ stroke: "rgba(255,255,255,0.15)" }}>
            {data.map(entry => (
              <Cell key={entry.name} fill={PHASE_COLORS[entry.name] || "#94A3B8"} />
            ))}
          </Pie>
          <Tooltip contentStyle={{ background: "#0F172A", border: "1px solid #334155" }} />
          <Legend />
        </PieChart>
      </ResponsiveContainer>
    </Box>
  );
};
