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
  rag: "Vert" | "Orange" | "Rouge"; computed_at: string;
}

export interface AlertItem {
  id: number; project_id: number; phase?: string; kpi_id: string;
  kpi_name: string; severity: "Orange" | "Rouge"; message: string;
  corrective_action: string; is_read: boolean;
  created_at: string; resolved_at?: string;
}

export interface DashboardSummary {
  project: Project; programme_health_index: number; kpis: KPI[];
  unread_alerts: number; critical_risks: number; open_issues: number;
  planning_adherence?: number; test_pass_rate?: number;
  migration_success_rate?: number; user_adoption?: number;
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

export interface Issue {
  id: number; phase?: string; rid_id?: string; description?: string;
  priorite?: string; responsable?: string; date?: string; statut?: string;
  criticite_go_live?: string;
}

export interface ActionPlan {
  id: number; phase?: string; rid_id?: string; action?: string;
  lie_a?: string; responsable?: string; echeance?: string; statut?: string;
}

export interface Decision {
  id: number; phase?: string; rid_id?: string; sujet?: string;
  decision_prise?: string; decideur?: string; date?: string; impact?: string;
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
export const fetchIssues        = (phase?: string): Promise<Issue[]> =>
  api.get(`/projects/${PID}/issues`, { params: { phase } }).then(r => r.data);
export const fetchActions       = (phase?: string): Promise<ActionPlan[]> =>
  api.get(`/projects/${PID}/actions`, { params: { phase } }).then(r => r.data);
export const fetchDecisions     = (phase?: string): Promise<Decision[]> =>
  api.get(`/projects/${PID}/decisions`, { params: { phase } }).then(r => r.data);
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

// ── Timeline types ────────────────────────────────────────────────────────────

export interface TimelineTask {
  id: number;
  task_name: string;
  start_date?: string;
  end_date?: string;
  progress?: number;   // 0.0 – 1.0
}

export interface TimelinePhase {
  id: number;
  site: string;
  phase: string;
  start_date?: string;
  end_date?: string;
  progress?: number;
  tasks: TimelineTask[];
}

export interface TimelineSite {
  site: string;
  phases: TimelinePhase[];
}

export interface TimelineData {
  sites: string[];
  data: TimelineSite[];
}

export const fetchTimeline = (): Promise<TimelineData> =>
  api.get(`/projects/${PID}/timeline`).then(r => r.data);
