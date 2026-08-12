import React from "react";
import { Routes, Route, Navigate } from "react-router-dom";
import { Box, IconButton, Badge, Tooltip } from "@mui/material";
import { NotificationsActive } from "@mui/icons-material";
import { useNavigate } from "react-router-dom";
import { useQuery } from "@tanstack/react-query";
import { Sidebar } from "./components/layout/Sidebar";
import { ExecutiveDashboard }     from "./pages/ExecutiveDashboard";
import { PlanningDashboard }      from "./pages/PlanningDashboard";
import { GovernanceDashboard }    from "./pages/GovernanceDashboard";
import { RiskRadar }              from "./pages/RiskRadar";
import { FunctionalDashboard }    from "./pages/FunctionalDashboard";
import { TestingDashboard }       from "./pages/TestingDashboard";
import { DataMigrationDashboard } from "./pages/DataMigrationDashboard";
import { GoLiveDashboard }        from "./pages/GoLiveDashboard";
import { OperationsDashboard }    from "./pages/OperationsDashboard";
import { AlertsPage }             from "./pages/AlertsPage";
import { useSSE }                 from "./hooks/useSSE";
import { fetchAlerts }            from "./api/client";

const SIDEBAR_W = 240;

// ── Bouton alertes fixe en haut à droite ─────────────────────────────────────
const AlertsFab: React.FC = () => {
  const navigate = useNavigate();
  const { data: alerts = [] } = useQuery({
    queryKey: ["alerts"],
    queryFn: () => fetchAlerts(true),
    refetchInterval: 15_000,
  });

  const hasUrgent = alerts.some(a => a.severity === "Rouge");

  return (
    <Tooltip title={`${alerts.length} alerte${alerts.length !== 1 ? "s" : ""} non lue${alerts.length !== 1 ? "s" : ""}`}>
      <Box
        onClick={() => navigate("/alerts")}
        sx={{
          position: "fixed",
          top: 16,
          right: 20,
          zIndex: 1400,
          cursor: "pointer",
          display: "flex",
          alignItems: "center",
          justifyContent: "center",
        }}
      >
        <IconButton
          size="medium"
          sx={{
            bgcolor: hasUrgent
              ? "rgba(220,38,38,0.15)"
              : alerts.length > 0
                ? "rgba(217,119,6,0.12)"
                : "rgba(255,255,255,0.06)",
            border: `1px solid ${hasUrgent ? "rgba(220,38,38,0.4)" : alerts.length > 0 ? "rgba(217,119,6,0.3)" : "rgba(255,255,255,0.1)"}`,
            backdropFilter: "blur(8px)",
            animation: hasUrgent ? "pulse 2s ease-in-out infinite" : "none",
            "@keyframes pulse": {
              "0%, 100%": { boxShadow: "0 0 0 0 rgba(220,38,38,0.4)" },
              "50%":      { boxShadow: "0 0 0 6px rgba(220,38,38,0)" },
            },
            "&:hover": {
              bgcolor: hasUrgent ? "rgba(220,38,38,0.25)" : "rgba(255,255,255,0.1)",
            },
            width: 44,
            height: 44,
          }}
        >
          <Badge
            badgeContent={alerts.length}
            max={99}
            sx={{
              "& .MuiBadge-badge": {
                bgcolor: hasUrgent ? "#DC2626" : "#D97706",
                color: "#fff",
                fontSize: "0.65rem",
                fontWeight: 700,
                minWidth: 18,
                height: 18,
                top: -2,
                right: -2,
              },
            }}
          >
            <NotificationsActive
              fontSize="small"
              sx={{ color: hasUrgent ? "#DC2626" : alerts.length > 0 ? "#D97706" : "#94A3B8" }}
            />
          </Badge>
        </IconButton>
      </Box>
    </Tooltip>
  );
};

export default function App() {
  useSSE();

  return (
    <Box display="flex" minHeight="100vh" bgcolor="background.default">
      <Sidebar />

      {/* Icône alertes fixe — visible depuis n'importe quelle page */}
      <AlertsFab />

      <Box
        component="main"
        sx={{
          flex: 1,
          ml: `${SIDEBAR_W}px`,
          p: 3,
          maxWidth: "calc(100vw - 240px)",
          overflowX: "hidden",
        }}
      >
        <Routes>
          <Route path="/"                         element={<ExecutiveDashboard />} />
          <Route path="/planning"                 element={<PlanningDashboard />} />
          <Route path="/governance"               element={<Navigate to="/governance/prepare" replace />} />
          <Route path="/governance/:phase"        element={<GovernanceDashboard />} />
          <Route path="/risks"                    element={<RiskRadar />} />
          <Route path="/functional"               element={<FunctionalDashboard />} />
          <Route path="/testing"                  element={<TestingDashboard />} />
          <Route path="/migration"                element={<DataMigrationDashboard />} />
          <Route path="/golive"                   element={<GoLiveDashboard />} />
          <Route path="/operations"               element={<OperationsDashboard />} />
          <Route path="/alerts"                   element={<AlertsPage />} />
        </Routes>
      </Box>
    </Box>
  );
}
