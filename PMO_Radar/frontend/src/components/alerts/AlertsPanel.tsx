import React from "react";
import {
  Box, Typography, List, ListItem, Chip, IconButton,
  Collapse, Alert, Badge,
} from "@mui/material";
import { Close, ExpandMore, ExpandLess } from "@mui/icons-material";
import { useQuery, useMutation, useQueryClient } from "@tanstack/react-query";
import { motion, AnimatePresence } from "framer-motion";
import { fetchAlerts, markAlertRead, AlertItem } from "../../api/client";

export const AlertsPanel: React.FC = () => {
  const qc = useQueryClient();
  const { data: alerts = [] } = useQuery({
    queryKey: ["alerts"],
    queryFn: () => fetchAlerts(false),
    refetchInterval: 15_000,
  });
  const markRead = useMutation({
    mutationFn: markAlertRead,
    onSuccess: () => qc.invalidateQueries({ queryKey: ["alerts"] }),
  });
  const [expanded, setExpanded] = React.useState<number | null>(null);
  const unread = alerts.filter(a => !a.is_read).length;

  return (
    <Box>
      <Box display="flex" alignItems="center" justifyContent="space-between" mb={2}>
        <Typography variant="h5">Alertes actives</Typography>
        {unread > 0 && <Chip label={`${unread} non lu${unread > 1 ? "es" : ""}`}
                              color="error" size="small" />}
      </Box>
      {alerts.length === 0 && (
        <Alert severity="success" icon={false}>
          Aucune alerte active — tous les KPI sont au vert.
        </Alert>
      )}
      <List disablePadding>
        <AnimatePresence>
          {alerts.map(alert => (
            <motion.div key={alert.id} initial={{ opacity: 0, x: -16 }}
                        animate={{ opacity: 1, x: 0 }} exit={{ opacity: 0, x: 16 }}>
              <ListItem sx={{
                mb: 1, borderRadius: 2, flexDirection: "column", alignItems: "flex-start",
                border: `1px solid ${alert.severity === "Rouge" ? "#DC2626" : "#D97706"}25`,
                bgcolor: alert.severity === "Rouge" ? "rgba(220,38,38,0.05)" : "rgba(217,119,6,0.05)",
              }}>
                <Box width="100%" display="flex" alignItems="center" justifyContent="space-between">
                  <Box display="flex" alignItems="center" gap={1}>
                    <Chip label={alert.severity} size="small"
                          sx={{ bgcolor: alert.severity === "Rouge" ? "#DC2626" : "#D97706",
                                color: "#fff", fontWeight: 700, fontSize: "0.65rem" }} />
                    <Chip label={alert.phase || "ALL"} size="small" variant="outlined" />
                    <Typography variant="body2" fontWeight={600}>{alert.kpi_name}</Typography>
                  </Box>
                  <Box>
                    <IconButton size="small"
                      onClick={() => setExpanded(expanded === alert.id ? null : alert.id)}>
                      {expanded === alert.id ? <ExpandLess fontSize="small" /> : <ExpandMore fontSize="small" />}
                    </IconButton>
                    {!alert.is_read && (
                      <IconButton size="small" onClick={() => markRead.mutate(alert.id)}>
                        <Close fontSize="small" />
                      </IconButton>
                    )}
                  </Box>
                </Box>
                <Typography variant="caption" color="text.secondary" mt={0.5}>
                  {alert.message}
                </Typography>
                <Collapse in={expanded === alert.id}>
                  <Box mt={1} p={1.5} bgcolor="rgba(255,255,255,0.04)" borderRadius={1}>
                    <Typography variant="caption" color="text.secondary" display="block" mb={0.5}>
                      Action corrective :
                    </Typography>
                    <Typography variant="body2">{alert.corrective_action}</Typography>
                  </Box>
                </Collapse>
              </ListItem>
            </motion.div>
          ))}
        </AnimatePresence>
      </List>
    </Box>
  );
};
