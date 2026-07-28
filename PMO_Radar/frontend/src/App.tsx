import React from "react";
import { Routes, Route } from "react-router-dom";
import { Box } from "@mui/material";
import { Sidebar } from "./components/layout/Sidebar";
import { ExecutiveDashboard }   from "./pages/ExecutiveDashboard";
import { PlanningDashboard }    from "./pages/PlanningDashboard";
import { GovernanceDashboard }  from "./pages/GovernanceDashboard";
import { RiskRadar }            from "./pages/RiskRadar";
import { FunctionalDashboard }  from "./pages/FunctionalDashboard";
import { TestingDashboard }     from "./pages/TestingDashboard";
import { DataMigrationDashboard } from "./pages/DataMigrationDashboard";
import { GoLiveDashboard }      from "./pages/GoLiveDashboard";
import { OperationsDashboard }  from "./pages/OperationsDashboard";
import { AlertsPage }           from "./pages/AlertsPage";
import { useSSE }               from "./hooks/useSSE";

const SIDEBAR_W = 240;

export default function App() {
  useSSE(); // subscribe to real-time Excel change events

  return (
    <Box display="flex" minHeight="100vh" bgcolor="background.default">
      <Sidebar />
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
          <Route path="/"           element={<ExecutiveDashboard />} />
          <Route path="/planning"   element={<PlanningDashboard />} />
          <Route path="/governance" element={<GovernanceDashboard />} />
          <Route path="/risks"      element={<RiskRadar />} />
          <Route path="/functional" element={<FunctionalDashboard />} />
          <Route path="/testing"    element={<TestingDashboard />} />
          <Route path="/migration"  element={<DataMigrationDashboard />} />
          <Route path="/golive"     element={<GoLiveDashboard />} />
          <Route path="/operations" element={<OperationsDashboard />} />
          <Route path="/alerts"     element={<AlertsPage />} />
        </Routes>
      </Box>
    </Box>
  );
}
