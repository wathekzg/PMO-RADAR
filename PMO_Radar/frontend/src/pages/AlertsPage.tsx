import React from "react";
import { Box, Typography, Paper } from "@mui/material";
import { AlertsPanel } from "../components/alerts/AlertsPanel";

export const AlertsPage: React.FC = () => (
  <Box>
    <Typography variant="h2" gutterBottom>Centre d'alertes</Typography>
    <Paper sx={{ p: 3 }}>
      <AlertsPanel />
    </Paper>
  </Box>
);
