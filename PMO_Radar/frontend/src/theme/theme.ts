import { createTheme } from "@mui/material/styles";

export const RAG_COLORS = {
  Vert:   "#16A34A",
  Orange: "#D97706",
  Rouge:  "#DC2626",
  Jaune:  "#EAB308",
  Blanc:  "#E2E8F0",
};

export const PHASE_COLORS: Record<string, string> = {
  PREPARE: "#0070F3",
  EXPLORE: "#6B46C1",
  REALIZE: "#0891B2",
  DEPLOY:  "#D97706",
  RUN:     "#16A34A",
  ALL:     "#94A3B8",
};

export const theme = createTheme({
  palette: {
    mode: "dark",
    primary:   { main: "#0070F3", dark: "#0057C2", light: "#4D9FF7" },
    secondary: { main: "#6B46C1", dark: "#4C3494", light: "#9B7DE8" },
    success:   { main: "#16A34A" },
    warning:   { main: "#D97706" },
    error:     { main: "#DC2626" },
    info:      { main: "#0891B2" },
    background: { default: "#0A0F1E", paper: "#0F172A" },
    text: { primary: "#F1F5F9", secondary: "#94A3B8" },
    divider: "rgba(148,163,184,0.12)",
  },
  typography: {
    fontFamily: "'Inter', sans-serif",
    h1: { fontWeight: 700, fontSize: "2rem" },
    h2: { fontWeight: 700, fontSize: "1.5rem" },
    h3: { fontWeight: 600, fontSize: "1.25rem" },
    h4: { fontWeight: 600, fontSize: "1.1rem" },
    h5: { fontWeight: 600, fontSize: "1rem" },
    h6: { fontWeight: 600, fontSize: "0.9rem" },
    body1: { fontSize: "0.875rem" },
    body2: { fontSize: "0.8rem" },
  },
  shape: { borderRadius: 12 },
  components: {
    MuiCard: {
      styleOverrides: {
        root: {
          backgroundImage: "none",
          border: "1px solid rgba(148,163,184,0.1)",
        },
      },
    },
    MuiPaper: { styleOverrides: { root: { backgroundImage: "none" } } },
    MuiChip: { styleOverrides: { root: { fontWeight: 600, fontSize: "0.75rem" } } },
  },
});