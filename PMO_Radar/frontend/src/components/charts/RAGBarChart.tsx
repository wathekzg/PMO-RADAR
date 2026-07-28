import React from "react";
import {
  BarChart, Bar, XAxis, YAxis, CartesianGrid,
  Tooltip, ResponsiveContainer, Cell,
} from "recharts";
import { Box, Typography } from "@mui/material";
import { KPI } from "../../api/client";
import { RAG_COLORS } from "../../theme/theme";

export const RAGBarChart: React.FC<{ kpis: KPI[]; title: string }> = ({ kpis, title }) => {
  const sorted = [...kpis].filter(k => k.unit === "%")
                           .sort((a, b) => a.value - b.value).slice(0, 12);
  return (
    <Box>
      <Typography variant="h5" mb={2}>{title}</Typography>
      <ResponsiveContainer width="100%" height={360}>
        <BarChart data={sorted} layout="vertical" margin={{ left: 8 }}>
          <CartesianGrid strokeDasharray="3 3" stroke="rgba(255,255,255,0.05)" />
          <XAxis type="number" domain={[0, 100]} tick={{ fill: "#94A3B8", fontSize: 11 }} />
          <YAxis type="category" dataKey="kpi_name" width={200}
                 tick={{ fill: "#94A3B8", fontSize: 10 }} />
          <Tooltip contentStyle={{ background: "#0F172A", border: "1px solid #334155" }}
                   formatter={(v: number) => [`${v.toFixed(1)}%`]} />
          <Bar dataKey="value" radius={[0, 4, 4, 0]} maxBarSize={18}>
            {sorted.map(entry => (
              <Cell key={entry.kpi_id}
                    fill={RAG_COLORS[entry.rag as keyof typeof RAG_COLORS] || "#94A3B8"} />
            ))}
          </Bar>
        </BarChart>
      </ResponsiveContainer>
    </Box>
  );
};
