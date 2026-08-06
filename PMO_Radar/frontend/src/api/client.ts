import axios from "axios";

export const api = axios.create({
  baseURL: "/api/v1",
  headers: { "Content-Type": "application/json" },
});

api.interceptors.response.use(
  (r) => r,
  (err) => { console.error("API Error:", err.response?.data || err.message); return Promise.reject(err); }
);

// ── Types ─────────────────────────────────────────────────────────────────────

export interface Project {
  id: number; nom: string; client?: string; chef_projet?: string;
  date_debut?: string; date_fin?: string; type_projet?: string;
  sap_module?: string; created_at: string;
}

export interface KPI {
  id: number; project_id: number; phase?: string; kpi_id: string;
  kpi_name: string; category: string; value: number; unit: string;
  rag: "Vert" | "Orange" | "Rouge" | "Jaune" | "Blanc"; computed_at: string;
}

export interface AlertItem {
  id: number; project_id: number; phase?: string; kpi_id: string;
  kpi_name: string; severity: "Orange" | "Rouge"; message: string;
  corrective_action: string; is_read: boolean;
  created_at: string; resolved_at?: string;
}

export interface TimelineTask {
  label: string; start: string | null; end: string | null; progress: number | null;
}

export interface TimelineTreePhase {
  label: string; start: string; end: string; progress: number | null; tasks: TimelineTask[];
}

export interface DashboardSummary {
  project: Project; programme_health_index: number; kpis: KPI[];
  unread_alerts: number; critical_risks: number; open_issues: number;
  planning_adherence?: number; test_pass_rate?: number;
  migration_success_rate?: number; user_adoption?: number;
  project_timeline_tree?: TimelineTreePhase[];
  project_timeline_entities?: string[];   // entités disponibles (ex: ["COFICAB EGYPT","COFICAB INDIA",...])
  project_timeline_entity?: string | null; // entité actuellement affichée (null = à choisir)
}

export interface Risk {
  id: number; phase?: string; rid_id?: string; description?: string;
  impact?: string; probabilite?: string; responsable?: string;
  statut?: string; criticite_go_live?: string;
}

export interface Workshop {
  id: number; ws_id?: string; module?: string; sujet?: string;
  date?: string; animateur?: string; statut?: string;
}

export interface TestCase {
  id: number; phase?: string; test_type?: string; test_id?: string;
  module?: string; scenario?: string; testeur?: string;
  resultat?: string; signoff?: string;
}

export interface FitGapItem {
  id: number; fg_id?: string; module?: string;
  besoin?: string; fit_gap?: string; priorite?: string;
}

export interface WRICEFItem {
  id: number; wricef_id?: string; type?: string; module?: string;
  description?: string; developpeur?: string; statut?: string;
}

// ── API functions ─────────────────────────────────────────────────────────────

const PID = 1;

export const fetchDashboard     = (): Promise<DashboardSummary> =>
  api.get(`/projects/${PID}/dashboard`).then(r => r.data);
export const fetchKPIs          = (phase?: string): Promise<KPI[]> =>
  api.get(`/projects/${PID}/kpis`, { params: { phase } }).then(r => r.data);
export const fetchAlerts        = (unread_only = false): Promise<AlertItem[]> =>
  api.get(`/projects/${PID}/alerts`, { params: { unread_only } }).then(r => r.data);
export const markAlertRead      = (id: number) => api.patch(`/alerts/${id}/read`);
export const fetchRisks         = (phase?: string): Promise<Risk[]> =>
  api.get(`/projects/${PID}/risks`, { params: { phase } }).then(r => r.data);
export const fetchWorkshops     = (): Promise<Workshop[]> =>
  api.get(`/projects/${PID}/workshops`).then(r => r.data);
export const fetchTests         = (phase?: string, test_type?: string): Promise<TestCase[]> =>
  api.get(`/projects/${PID}/tests`, { params: { phase, test_type } }).then(r => r.data);
export const fetchPlanning      = () =>
  api.get(`/projects/${PID}/planning`).then(r => r.data);
export const fetchFitGap        = (): Promise<FitGapItem[]> =>
  api.get(`/projects/${PID}/fitgap`).then(r => r.data);
export const fetchWRICEF        = (): Promise<WRICEFItem[]> =>
  api.get(`/projects/${PID}/wricef`).then(r => r.data);
export const fetchTickets       = () =>
  api.get(`/projects/${PID}/tickets`).then(r => r.data);
export const syncProject        = () =>
  api.post(`/projects/${PID}/sync`).then(r => r.data);
export const setTimelineEntity  = (entity: string) =>
  api.post(`/projects/${PID}/timeline-entity`, { entity }).then(r => r.data);