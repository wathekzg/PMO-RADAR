import React from "react";
import { Card, CardContent, Typography, Box, Chip, LinearProgress } from "@mui/material";
import { motion } from "framer-motion";
import { KPI } from "../../api/client";
import { RAG_COLORS } from "../../theme/theme";

const RAG_BG: Record<string, string> = {
  Vert:   "rgba(22,163,74,0.07)",
  Orange: "rgba(217,119,6,0.07)",
  Rouge:  "rgba(220,38,38,0.07)",
  Jaune:  "rgba(234,179,8,0.07)",
  Blanc:  "rgba(226,232,240,0.06)",
};

export const KPICard: React.FC<{ kpi: KPI }> = ({ kpi }) => {
  const color = RAG_COLORS[kpi.rag as keyof typeof RAG_COLORS] || "#94A3B8";
  return (
    <motion.div initial={{ opacity: 0, y: 16 }} animate={{ opacity: 1, y: 0 }}
                transition={{ duration: 0.25 }}>
      <Card sx={{ background: RAG_BG[kpi.rag] || "transparent",
                  border: `1px solid ${color}30`, height: "100%",
                  transition: "all .2s",
                  "&:hover": { transform: "translateY(-2px)", boxShadow: `0 8px 24px ${color}18` } }}>
        <CardContent sx={{ p: 2 }}>
          <Box display="flex" justifyContent="space-between" alignItems="flex-start" mb={1}>
            <Typography variant="body2" color="text.secondary" sx={{ maxWidth: "70%", lineHeight: 1.3 }}>
              {kpi.kpi_name}
            </Typography>
            <Chip label={kpi.rag} size="small"
                  sx={{ bgcolor: `${color}20`, color, border: `1px solid ${color}40`,
                        fontWeight: 700, fontSize: "0.68rem" }} />
          </Box>
          <Typography variant="h3" sx={{ color, fontWeight: 700, mb: 0.5 }}>
            {kpi.value.toFixed(1)}
            <Typography component="span" variant="body2" color="text.secondary" ml={0.5}>
              {kpi.unit}
            </Typography>
          </Typography>
          {kpi.unit === "%" && (
            <LinearProgress variant="determinate" value={Math.min(kpi.value, 100)}
              sx={{ height: 4, borderRadius: 2, bgcolor: "rgba(255,255,255,0.06)",
                    "& .MuiLinearProgress-bar": { bgcolor: color, borderRadius: 2 } }} />
          )}
          <Box display="flex" justifyContent="space-between" mt={1}>
            <Typography variant="caption" color="text.secondary">{kpi.phase || "ALL"}</Typography>
            <Typography variant="caption" color="text.secondary">{kpi.category}</Typography>
          </Box>
        </CardContent>
      </Card>
    </motion.div>
  );
};