import React from "react";
import {
  IconButton, Badge, Popover, Box, Typography, Chip, Divider,
  List, ListItem, CircularProgress, Button,
} from "@mui/material";
import { NotificationsActive, CheckCircleOutline } from "@mui/icons-material";
import { useQuery, useMutation, useQueryClient } from "@tanstack/react-query";
import { useNavigate } from "react-router-dom";
import { fetchAlerts, markAlertRead } from "../../api/client";

const SEVERITY_COLOR: Record<string, string> = {
  Rouge: "#EF4444",
  Orange: "#F59E0B",
};

export const AlertsBell: React.FC = () => {
  const navigate = useNavigate();
  const qc = useQueryClient();
  const [anchorEl, setAnchorEl] = React.useState<null | HTMLElement>(null);
  const open = Boolean(anchorEl);

  const { data: alerts = [], isLoading } = useQuery({
    queryKey: ["alerts", "all"],
    queryFn: () => fetchAlerts(false), // toutes les alertes actives (lues + non lues), pas juste unread_only
    refetchInterval: 30_000,
  });

  const markReadMutation = useMutation({
    mutationFn: (id: number) => markAlertRead(id),
    onSuccess: () => {
      qc.invalidateQueries({ queryKey: ["alerts"] });
    },
  });

  const unreadCount = alerts.filter(a => !a.is_read).length;
  // non lues d'abord, puis les plus récentes en premier dans chaque groupe
  const sorted = [...alerts].sort((a, b) => {
    if (a.is_read !== b.is_read) return a.is_read ? 1 : -1;
    return new Date(b.created_at).getTime() - new Date(a.created_at).getTime();
  });
  const preview = sorted.slice(0, 8);

  return (
    <>
      <IconButton onClick={(e) => setAnchorEl(e.currentTarget)} sx={{ position: "relative" }}>
        <Badge badgeContent={unreadCount} color="error"
          sx={{ "& .MuiBadge-badge": { fontSize: "0.65rem", height: 16, minWidth: 16 } }}>
          <NotificationsActive sx={{ color: unreadCount > 0 ? "#F59E0B" : "text.secondary" }} />
        </Badge>
      </IconButton>

      <Popover
        open={open}
        anchorEl={anchorEl}
        onClose={() => setAnchorEl(null)}
        anchorOrigin={{ vertical: "bottom", horizontal: "right" }}
        transformOrigin={{ vertical: "top", horizontal: "right" }}
        slotProps={{ paper: { sx: { width: 420, maxHeight: 520, mt: 1 } } }}
      >
        <Box sx={{ p: 2, display: "flex", alignItems: "center", justifyContent: "space-between" }}>
          <Typography variant="subtitle1" fontWeight={700}>Notifications</Typography>
          {unreadCount > 0 && (
            <Chip label={`${unreadCount} non lue${unreadCount > 1 ? "s" : ""}`} size="small" color="error"
              sx={{ fontSize: "0.68rem", height: 20 }} />
          )}
        </Box>
        <Divider />

        {isLoading ? (
          <Box display="flex" justifyContent="center" p={3}><CircularProgress size={22} /></Box>
        ) : alerts.length === 0 ? (
          <Box p={3} textAlign="center">
            <Typography variant="body2" color="text.secondary">Aucune alerte active. Tout va bien 👍</Typography>
          </Box>
        ) : (
          <List disablePadding sx={{ maxHeight: 380, overflowY: "auto" }}>
            {preview.map(alert => {
              const color = SEVERITY_COLOR[alert.severity] || "#94A3B8";
              return (
                <ListItem key={alert.id} disablePadding
                  sx={{
                    display: "block", px: 2, py: 1.25,
                    borderLeft: `3px solid ${alert.is_read ? "transparent" : color}`,
                    bgcolor: alert.is_read ? "transparent" : `${color}0A`,
                    opacity: alert.is_read ? 0.6 : 1,
                    "&:hover": { bgcolor: alert.is_read ? "rgba(255,255,255,0.02)" : `${color}14` },
                  }}
                >
                  <Box display="flex" alignItems="flex-start" justifyContent="space-between" gap={1}>
                    <Box sx={{ minWidth: 0, flexGrow: 1 }}>
                      <Box display="flex" alignItems="center" gap={0.75} mb={0.25}>
                        <Chip label={alert.severity} size="small"
                          sx={{ height: 16, fontSize: "0.6rem", fontWeight: 700,
                            bgcolor: `${color}22`, color }} />
                        {alert.phase && (
                          <Chip label={alert.phase} size="small" variant="outlined"
                            sx={{ height: 16, fontSize: "0.6rem" }} />
                        )}
                        <Typography variant="caption" fontWeight={alert.is_read ? 400 : 700} noWrap>
                          {alert.kpi_name}
                        </Typography>
                      </Box>
                      <Typography variant="caption" color="text.secondary" sx={{ display: "block", mb: 0.5 }}>
                        {alert.message}
                      </Typography>
                      <Box sx={{ bgcolor: "rgba(255,255,255,0.03)", borderRadius: 1, p: 0.75 }}>
                        <Typography variant="caption" color="text.secondary" sx={{ fontStyle: "italic" }}>
                          Action corrective : {alert.corrective_action}
                        </Typography>
                      </Box>
                    </Box>
                    {!alert.is_read && (
                      <IconButton size="small" title="Marquer comme lue"
                        onClick={() => markReadMutation.mutate(alert.id)}
                        disabled={markReadMutation.isPending}>
                        <CheckCircleOutline sx={{ fontSize: 18, color: "text.secondary" }} />
                      </IconButton>
                    )}
                  </Box>
                </ListItem>
              );
            })}
          </List>
        )}

        <Divider />
        <Box sx={{ p: 1 }}>
          <Button fullWidth size="small" onClick={() => { setAnchorEl(null); navigate("/alerts"); }}>
            Voir toutes les alertes
          </Button>
        </Box>
      </Popover>
    </>
  );
};
