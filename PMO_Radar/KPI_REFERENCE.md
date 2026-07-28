# PMO Radar — KPI Reference Guide

> Tous les KPIs sont calculés **automatiquement** depuis les fichiers Excel.  
> Aucune saisie manuelle. Toute modification d'un fichier Excel déclenche un recalcul en temps réel.

---

## Légende RAG

| Couleur | Signification |
|---------|---------------|
| 🟢 **Vert**   | Objectif atteint |
| 🟠 **Orange** | Attention — risque de dérapage |
| 🔴 **Rouge**  | Critique — action correctrice requise |

---

## 1. KPIs Phase PREPARE

### 1.1 Planning Adherence
| Attribut | Valeur |
|----------|--------|
| **ID** | `planning_adherence` |
| **Nom** | Planning Adherence |
| **Catégorie** | Planning |
| **Unité** | % |
| **Formule** | `(Tâches avec Statut = "Terminé") / (Total tâches) × 100` |
| **Source Excel** | `Prepare/02_Master_Project_Plan.xlsx` |
| **Onglet** | `Macro-planning` |
| **Colonne clé** | `Statut` → valeur attendue : `Terminé` |
| 🟢 Vert | ≥ 90% |
| 🟠 Orange | ≥ 75% |
| 🔴 Rouge | < 75% |

---

### 1.2 Resource Utilization
| Attribut | Valeur |
|----------|--------|
| **ID** | `resource_utilization` |
| **Nom** | Resource Utilization |
| **Catégorie** | Resources |
| **Unité** | % |
| **Formule** | `(Somme Charge réelle j/h) / (Somme Charge planifiée j/h) × 100` |
| **Source Excel** | `Prepare/02_Master_Project_Plan.xlsx` |
| **Onglet** | `Plan de charge` |
| **Colonnes clés** | `Charge planifiée (j/h)` · `Charge réelle (j/h)` |
| 🟢 Vert | ≥ 80% |
| 🟠 Orange | ≥ 60% |
| 🔴 Rouge | < 60% |

---

## 2. KPIs Risques & Gouvernance (toutes phases)

### 2.1 Risk Exposure
| Attribut | Valeur |
|----------|--------|
| **ID** | `risk_exposure` |
| **Nom** | Risk Exposure (Open %) |
| **Catégorie** | Risk |
| **Unité** | % |
| **Formule** | `(Risques ouverts) / (Total risques) × 100` |
| **Risque "ouvert"** | Statut ≠ `Clos` / `Résolu` / `Fermé` |
| **Source Excel** | `Prepare/03_RID_Log.xlsx` · `Realize/05_RID_Log_Realize.xlsx` · `Deploy/05_RID_Log_Deploy.xlsx` |
| **Onglet** | `Risques` |
| **Colonnes clés** | `Statut` |
| **Sens** | Plus bas = meilleur (lower is better) |
| 🟢 Vert | ≤ 30% |
| 🟠 Orange | ≤ 60% |
| 🔴 Rouge | > 60% |

---

### 2.2 Critical Open Risks
| Attribut | Valeur |
|----------|--------|
| **ID** | `open_critical_risks` |
| **Nom** | Critical Open Risks |
| **Catégorie** | Risk |
| **Unité** | count (nombre) |
| **Formule** | Risques avec `Impact = "Élevé"` ET statut ouvert |
| **Source Excel** | Même RID Logs que ci-dessus |
| **Onglet** | `Risques` |
| **Colonnes clés** | `Impact` (valeur : `Élevé`) · `Statut` |
| **Sens** | Lower is better |
| 🟢 Vert | 0 |
| 🟠 Orange | ≤ 2 |
| 🔴 Rouge | > 2 |

---

### 2.3 Issue Closure Rate
| Attribut | Valeur |
|----------|--------|
| **ID** | `issue_closure_rate` |
| **Nom** | Issue Closure Rate |
| **Catégorie** | Governance |
| **Unité** | % |
| **Formule** | `(Issues avec Statut = "Résolu" ou "Clos") / (Total issues) × 100` |
| **Source Excel** | `Prepare/03_RID_Log.xlsx` · `Realize/05_RID_Log_Realize.xlsx` · `Deploy/05_RID_Log_Deploy.xlsx` |
| **Onglet** | `Issues` |
| **Colonnes clés** | `Statut` → valeurs : `Résolu` · `Clos` |
| 🟢 Vert | ≥ 80% |
| 🟠 Orange | ≥ 60% |
| 🔴 Rouge | < 60% |

---

### 2.4 Action Closure Rate
| Attribut | Valeur |
|----------|--------|
| **ID** | `action_closure_rate` |
| **Nom** | Action Closure Rate |
| **Catégorie** | Governance |
| **Unité** | % |
| **Formule** | `(Actions clôturées) / (Total actions) × 100` |
| **Statuts "clôturé"** | `Terminé` · `Clos` · `Résolu` · `Validé` · `Done` · `Fermé` |
| **Source Excel** | Même RID Logs |
| **Onglet** | `Plan d'actions` |
| **Colonnes clés** | `Statut` |
| 🟢 Vert | ≥ 80% |
| 🟠 Orange | ≥ 60% |
| 🔴 Rouge | < 60% |

---

### 2.5 Decisions Logged
| Attribut | Valeur |
|----------|--------|
| **ID** | `decision_velocity` |
| **Nom** | Decisions Logged |
| **Catégorie** | Governance |
| **Unité** | count |
| **Formule** | Nombre total de lignes dans l'onglet Décisions |
| **Source Excel** | Même RID Logs |
| **Onglet** | `Décisions` |
| **Note** | KPI informatif — pas de seuil RAG |

---

## 3. KPIs Phase EXPLORE

### 3.1 Workshop Progress
| Attribut | Valeur |
|----------|--------|
| **ID** | `workshop_progress` |
| **Nom** | Workshop Progress |
| **Catégorie** | Functional |
| **Unité** | % |
| **Formule** | `(Ateliers avec Statut = "Terminé" ou "Réalisé") / (Total ateliers) × 100` |
| **Fallback** | Si aucun statut renseigné : compte les ateliers dont la date est ≤ aujourd'hui |
| **Source Excel** | `Explore/01_Workshop_Management_Workbook.xlsx` |
| **Onglet** | `Planning ateliers` |
| **Colonnes clés** | `Statut` · `Date` |
| 🟢 Vert | ≥ 80% |
| 🟠 Orange | ≥ 60% |
| 🔴 Rouge | < 60% |

---

### 3.2 Fit-to-Standard %
| Attribut | Valeur |
|----------|--------|
| **ID** | `fit_standard_pct` |
| **Nom** | Fit-to-Standard % |
| **Catégorie** | Functional |
| **Unité** | % |
| **Formule** | `(Besoins = "Fit") / (Total besoins) × 100` |
| **Source Excel** | `Explore/02_Fit_Gap_Register.xlsx` |
| **Onglet** | `Fit-Gap` |
| **Colonnes clés** | `Fit/Gap` → valeur : `Fit` |
| 🟢 Vert | ≥ 70% |
| 🟠 Orange | ≥ 50% |
| 🔴 Rouge | < 50% |

---

### 3.3 Open Gaps Count
| Attribut | Valeur |
|----------|--------|
| **ID** | `open_gaps` |
| **Nom** | Open Gaps Count |
| **Catégorie** | Functional |
| **Unité** | count |
| **Formule** | `Total besoins − Besoins "Fit"` |
| **Source Excel** | `Explore/02_Fit_Gap_Register.xlsx` |
| **Onglet** | `Fit-Gap` |
| **Note** | KPI informatif — pas de seuil RAG |

---

### 3.4 WRICEF Completion
| Attribut | Valeur |
|----------|--------|
| **ID** | `wricef_progress` |
| **Nom** | WRICEF Completion |
| **Catégorie** | Development |
| **Unité** | % |
| **Formule** | `(WRICEF avec Statut = "Terminé" ou "Livré" ou "Validé") / (Total WRICEF) × 100` |
| **Source Excel** | `Explore/02_Fit_Gap_Register.xlsx` · `Realize/01_Development_Configuration_Tracker.xlsx` |
| **Onglets** | `WRICEF` · `Développements WRICEF` |
| **Colonnes clés** | `Statut` → valeurs : `Terminé` · `Livré` · `Validé` |
| 🟢 Vert | ≥ 80% |
| 🟠 Orange | ≥ 60% |
| 🔴 Rouge | < 60% |

---

### 3.5 Deliverable Validation Rate
| Attribut | Valeur |
|----------|--------|
| **ID** | `deliverable_validation_rate` |
| **Nom** | Deliverable Validation Rate |
| **Catégorie** | Quality |
| **Unité** | % |
| **Formule** | `(Livrables = "Validé" ou "Signé") / (Total livrables) × 100` |
| **Source Excel** | `Explore/03_Deliverable_Register.xlsx` |
| **Onglets** | `SFG` · `SFD` |
| **Colonnes clés** | `Statut` → valeurs : `Validé` · `Signé` |
| 🟢 Vert | ≥ 80% |
| 🟠 Orange | ≥ 60% |
| 🔴 Rouge | < 60% |

---

## 4. KPIs Phase REALIZE

### 4.1 Configuration Progress
| Attribut | Valeur |
|----------|--------|
| **ID** | `config_progress` |
| **Nom** | Configuration Progress |
| **Catégorie** | Development |
| **Unité** | % |
| **Formule** | `(Paramétrages avec Statut = "Terminé") / (Total paramétrages) × 100` |
| **Source Excel** | `Realize/01_Development_Configuration_Tracker.xlsx` |
| **Onglet** | `Paramétrages` |
| **Colonnes clés** | `Statut` → valeur : `Terminé` |
| 🟢 Vert | ≥ 80% |
| 🟠 Orange | ≥ 60% |
| 🔴 Rouge | < 60% |

---

### 4.2 Test Pass Rate (Realize)
| Attribut | Valeur |
|----------|--------|
| **ID** | `test_pass_rate` |
| **Nom** | Test Pass Rate (Realize) |
| **Catégorie** | Quality |
| **Unité** | % |
| **Formule** | `(Tests avec Résultat = "OK") / (Total tests REALIZE) × 100` |
| **Source Excel** | `Realize/02_Test_Management_Workbook_Realize.xlsx` |
| **Onglets** | `Tests unitaires` · `Tests intégration` · `Régression` |
| **Colonnes clés** | `Résultat` → valeur : `OK` |
| 🟢 Vert | ≥ 90% |
| 🟠 Orange | ≥ 75% |
| 🔴 Rouge | < 75% |

---

### 4.3 Defect Density
| Attribut | Valeur |
|----------|--------|
| **ID** | `defect_density` |
| **Nom** | Defect Density |
| **Catégorie** | Quality |
| **Unité** | % |
| **Formule** | `(Nombre d'anomalies REALIZE) / (Total tests REALIZE) × 100` |
| **Source Excel** | `Realize/02_Test_Management_Workbook_Realize.xlsx` |
| **Onglets** | `Anomalies` · `Anomalies UAT` |
| **Sens** | Lower is better |
| 🟢 Vert | ≤ 5% |
| 🟠 Orange | ≤ 10% |
| 🔴 Rouge | > 10% |

---

### 4.4 Data Migration Success Rate
| Attribut | Valeur |
|----------|--------|
| **ID** | `migration_success_rate` |
| **Nom** | Data Migration Success Rate |
| **Catégorie** | Data |
| **Unité** | % |
| **Formule** | Moyenne des valeurs de la colonne `Taux réussite` sur tous les mocks |
| **Source Excel** | `Realize/03_Data_Migration_Workbook_Realize.xlsx` · `Explore/04_Data_Migration_Workbook_Explore.xlsx` |
| **Onglet** | `Chargements (Mock)` |
| **Colonnes clés** | `Taux réussite` (valeur numérique ou %) |
| 🟢 Vert | ≥ 98% |
| 🟠 Orange | ≥ 95% |
| 🔴 Rouge | < 95% |

---

## 5. KPIs Phase DEPLOY

### 5.1 UAT Sign-Off Rate
| Attribut | Valeur |
|----------|--------|
| **ID** | `uat_signoff_rate` |
| **Nom** | UAT Sign-Off Rate |
| **Catégorie** | Quality |
| **Unité** | % |
| **Formule** | `(Tests UAT avec Signoff = "Signé" ou "OK") / (Total tests UAT) × 100` |
| **Source Excel** | `Deploy/02_Test_Management_Workbook_Deploy.xlsx` |
| **Onglet** | `UAT` |
| **Colonnes clés** | `Signoff` → valeurs : `Signé` · `OK` |
| 🟢 Vert | ≥ 90% |
| 🟠 Orange | ≥ 75% |
| 🔴 Rouge | < 75% |

---

### 5.2 Cutover Readiness
| Attribut | Valeur |
|----------|--------|
| **ID** | `cutover_readiness` |
| **Nom** | Cutover Readiness |
| **Catégorie** | Deployment |
| **Unité** | % |
| **Formule** | `(Tâches cutover = "Terminé" ou "OK") / (Total tâches cutover) × 100` |
| **Source Excel** | `Deploy/01_Deployment_Cutover_Workbook.xlsx` |
| **Onglet** | `Plan de cutover` |
| **Colonnes clés** | `Statut` → valeurs : `Terminé` · `OK` |
| 🟢 Vert | ≥ 90% |
| 🟠 Orange | ≥ 75% |
| 🔴 Rouge | < 75% |

---

### 5.3 Go-Live Readiness
| Attribut | Valeur |
|----------|--------|
| **ID** | `golive_readiness` |
| **Nom** | Go-Live Readiness |
| **Catégorie** | Deployment |
| **Unité** | % |
| **Formule** | `(Items checklist = "OK") / (Total items checklist) × 100` |
| **Source Excel** | `Deploy/01_Deployment_Cutover_Workbook.xlsx` |
| **Onglet** | `Checklist Go-Live` |
| **Colonnes clés** | `Statut` → valeur : `OK` (insensible à la casse) |
| 🟢 Vert | ≥ 90% |
| 🟠 Orange | ≥ 75% |
| 🔴 Rouge | < 75% |

---

## 6. KPIs Phase RUN

### 6.1 SLA Compliance Rate
| Attribut | Valeur |
|----------|--------|
| **ID** | `sla_compliance` |
| **Nom** | SLA Compliance Rate |
| **Catégorie** | Operations |
| **Unité** | % |
| **Formule** | `(Tickets avec SLA respecté = "O") / (Total tickets) × 100` |
| **Source Excel** | `Run/01_Hypercare_Support_Tracker.xlsx` |
| **Onglets** | `Tickets-Incidents` · `Suivi SLA` |
| **Colonnes clés** | `Respecté (O/N)` dans `Suivi SLA` — jointure sur `Ticket lié` |
| 🟢 Vert | ≥ 90% |
| 🟠 Orange | ≥ 75% |
| 🔴 Rouge | < 75% |

---

### 6.2 User Adoption
| Attribut | Valeur |
|----------|--------|
| **ID** | `user_adoption` |
| **Nom** | User Adoption (avg) |
| **Catégorie** | Operations |
| **Unité** | % |
| **Formule** | Moyenne des valeurs de la colonne `Taux adoption` par module |
| **Source Excel** | `Run/03_KPI_Operations_Dashboard.xlsx` |
| **Onglet** | `Adoption utilisateurs` |
| **Colonnes clés** | `Taux adoption` (valeur numérique ou %) · `Module` |
| 🟢 Vert | ≥ 80% |
| 🟠 Orange | ≥ 60% |
| 🔴 Rouge | < 60% |

---

### 6.3 CI Delivery Rate
| Attribut | Valeur |
|----------|--------|
| **ID** | `ci_delivery_rate` |
| **Nom** | CI Delivery Rate |
| **Catégorie** | Operations |
| **Unité** | % |
| **Formule** | `(Améliorations avec Date livrée renseignée) / (Total améliorations) × 100` |
| **Source Excel** | `Run/02_Continuous_Improvement_Register.xlsx` |
| **Onglet** | `Backlog évolutions` |
| **Colonnes clés** | `Date livrée` — toute valeur non vide compte comme livrée |
| 🟢 Vert | ≥ 70% |
| 🟠 Orange | ≥ 40% |
| 🔴 Rouge | < 40% |

---

## 7. KPI Executive — Programme Health Index (PHI)

| Attribut | Valeur |
|----------|--------|
| **ID** | `programme_health_index` |
| **Nom** | Programme Health Index |
| **Catégorie** | Executive |
| **Unité** | % |
| **Phase** | ALL |

### Formule de calcul (moyenne pondérée)

```
PHI = Σ (valeur_kpi_normalisée × poids) / Σ poids
```

Les KPIs "lower is better" sont inversés : `valeur_normalisée = max(0, 100 − valeur)`

| KPI contributeur | Poids |
|------------------|-------|
| Planning Adherence | 15% |
| Risk Exposure | 15% |
| Issue Closure Rate | 10% |
| Workshop Progress | 10% |
| WRICEF Completion | 10% |
| Test Pass Rate | 10% |
| Migration Success Rate | 10% |
| UAT Sign-Off Rate | 10% |
| User Adoption | 10% |
| **Total** | **100%** |

> Note : Le PHI n'est calculé qu'avec les KPIs effectivement disponibles dans la base. Si un KPI est absent (données manquantes), son poids est retiré du dénominateur.

| 🟢 Vert | ≥ 75% |
|---------|-------|
| 🟠 Orange | ≥ 55% |
| 🔴 Rouge | < 55% |

---

## 8. Résumé rapide — tous les seuils

| KPI | Vert | Orange | Rouge | Sens |
|-----|------|--------|-------|------|
| Planning Adherence | ≥ 90% | ≥ 75% | < 75% | ↑ |
| Resource Utilization | ≥ 80% | ≥ 60% | < 60% | ↑ |
| Risk Exposure | ≤ 30% | ≤ 60% | > 60% | ↓ |
| Critical Open Risks | = 0 | ≤ 2 | > 2 | ↓ |
| Issue Closure Rate | ≥ 80% | ≥ 60% | < 60% | ↑ |
| Action Closure Rate | ≥ 80% | ≥ 60% | < 60% | ↑ |
| Workshop Progress | ≥ 80% | ≥ 60% | < 60% | ↑ |
| Fit-to-Standard % | ≥ 70% | ≥ 50% | < 50% | ↑ |
| WRICEF Completion | ≥ 80% | ≥ 60% | < 60% | ↑ |
| Deliverable Validation Rate | ≥ 80% | ≥ 60% | < 60% | ↑ |
| Configuration Progress | ≥ 80% | ≥ 60% | < 60% | ↑ |
| Test Pass Rate | ≥ 90% | ≥ 75% | < 75% | ↑ |
| Defect Density | ≤ 5% | ≤ 10% | > 10% | ↓ |
| Migration Success Rate | ≥ 98% | ≥ 95% | < 95% | ↑ |
| UAT Sign-Off Rate | ≥ 90% | ≥ 75% | < 75% | ↑ |
| Cutover Readiness | ≥ 90% | ≥ 75% | < 75% | ↑ |
| Go-Live Readiness | ≥ 90% | ≥ 75% | < 75% | ↑ |
| SLA Compliance Rate | ≥ 90% | ≥ 75% | < 75% | ↑ |
| User Adoption | ≥ 80% | ≥ 60% | < 60% | ↑ |
| CI Delivery Rate | ≥ 70% | ≥ 40% | < 40% | ↑ |
| **Programme Health Index** | **≥ 75%** | **≥ 55%** | **< 55%** | ↑ |

↑ = plus haut est meilleur · ↓ = plus bas est meilleur

---

## 9. Pourquoi un KPI affiche 0% ou n'apparaît pas ?

| Symptôme | Cause probable | Correction |
|----------|---------------|------------|
| KPI = 0% | La colonne `Statut` existe mais les valeurs ne correspondent pas aux valeurs attendues | Vérifier l'orthographe exacte (accents, majuscules) dans le fichier Excel |
| KPI absent | Onglet Excel introuvable (warning dans les logs) | Vérifier que le nom d'onglet correspond exactement à celui indiqué dans la colonne "Onglet" ci-dessus |
| Valeur figée | Le fichier Excel n'a pas été sauvegardé après modification | Ctrl+S dans Excel pour déclencher la resynchronisation |
| KPI inattendu | Fichier temporaire `~$nom_fichier.xlsx` présent | Fermer le fichier dans Excel pour supprimer le fichier temporaire |

### Valeurs acceptées par colonne `Statut`

| Contexte | Valeurs valides |
|----------|----------------|
| Tâches planning | `Terminé` |
| Risques (ouvert) | tout sauf `Clos` · `Résolu` · `Fermé` |
| Issues (clos) | `Résolu` · `Clos` |
| Actions (clos) | `Terminé` · `Clos` · `Résolu` · `Validé` · `Done` · `Fermé` |
| Ateliers (terminé) | `Terminé` · `Réalisé` |
| Fit-Gap (fit) | `Fit` (insensible à la casse) |
| WRICEF (terminé) | `Terminé` · `Livré` · `Validé` |
| Tests (passé) | `OK` (majuscules) |
| UAT Sign-Off | `Signé` · `OK` |
| Cutover | `Terminé` · `OK` |
| Go-Live Checklist | `OK` |
| SLA respecté | `O` (la lettre O, pas le chiffre 0) |

---

## 10. Arborescence des fichiers sources

```
projectkiro/
├── Prepare/
│   ├── 01_Project_Management_Plan.xlsx     → Gouvernance · RACI · Staffing
│   ├── 02_Master_Project_Plan.xlsx         → Macro-planning · Plan de charge
│   ├── 03_RID_Log.xlsx                     → Risques · Issues · Décisions · Plan d'actions
│   └── 04_PAQSI.xlsx                       → Indicateurs qualité · Validation livrables
│
├── Explore/
│   ├── 01_Workshop_Management_Workbook.xlsx → Planning ateliers · Présence
│   ├── 02_Fit_Gap_Register.xlsx            → Fit-Gap · WRICEF
│   ├── 03_Deliverable_Register.xlsx        → SFG · SFD
│   └── 04_Data_Migration_Workbook_Explore.xlsx → Objets de migration · Chargements (Mock)
│
├── Realize/
│   ├── 01_Development_Configuration_Tracker.xlsx → Paramétrages · Développements WRICEF · Transports
│   ├── 02_Test_Management_Workbook_Realize.xlsx  → Tests unitaires · Tests intégration · Régression · Anomalies
│   ├── 03_Data_Migration_Workbook_Realize.xlsx   → Chargements (Mock)
│   └── 05_RID_Log_Realize.xlsx                   → Risques · Issues · Décisions · Plan d'actions
│
├── Deploy/
│   ├── 01_Deployment_Cutover_Workbook.xlsx → Plan de cutover · Checklist Go-Live
│   ├── 02_Test_Management_Workbook_Deploy.xlsx → UAT · Régression · Anomalies UAT
│   ├── 03_Data_Migration_Workbook_Deploy.xlsx  → Migration finale
│   └── 05_RID_Log_Deploy.xlsx                  → Risques · Issues · Décisions · Plan d'actions
│
└── Run/
    ├── 01_Hypercare_Support_Tracker.xlsx       → Tickets-Incidents · Suivi SLA
    ├── 02_Continuous_Improvement_Register.xlsx → Backlog évolutions
    ├── 03_KPI_Operations_Dashboard.xlsx        → Adoption utilisateurs
    └── 04_Knowledge_Base_Lessons_Learned.xlsx  → Bonnes pratiques · Retours d'expérience
```

---

*Généré automatiquement depuis `backend/kpi/engine.py` et `config/settings.py` — PMO Radar v1.0*

---

## 11. Système de notifications d'alertes

### 11.1 Vue d'ensemble — le cycle complet

```
Fichier Excel modifié
        │
        ▼ (Watchdog détecte la sauvegarde, délai 3 s)
  Parser Excel
  (re-parse uniquement le fichier modifié)
        │
        ▼
  KPI Engine
  (recalcule les 23 KPIs depuis la base SQLite)
        │
        ▼
  Alert Engine
  (compare chaque KPI au seuil → génère alerte si Orange ou Rouge)
        │
        ├──► Base SQLite (table alerts)
        │
        └──► SSE Broadcast → frontend rafraîchi en temps réel
             (aucun rechargement de page)
```

---

### 11.2 Ce qui déclenche une alerte

Une alerte est créée **pour chaque KPI dont le statut RAG est Orange ou Rouge** après chaque recalcul.

Le moteur parcourt la liste des KPISnapshot fraîchement calculés et applique cette règle :

```
si KPI.rag == "Orange"  →  alerte de sévérité Orange
si KPI.rag == "Rouge"   →  alerte de sévérité Rouge
si KPI.rag == "Vert"    →  aucune alerte (alerte précédente résolue automatiquement)
```

**Résolution automatique :** avant de créer une nouvelle alerte pour un KPI, le moteur clôture toutes les alertes ouvertes précédentes pour ce même KPI en renseignant `resolved_at = maintenant`. Il n'y a donc jamais de doublon : une seule alerte active par KPI à tout moment.

---

### 11.3 Structure d'une alerte (table `alerts`)

| Champ | Contenu | Exemple |
|-------|---------|---------|
| `phase` | Phase SAP Activate concernée | `REALIZE` |
| `kpi_id` | Identifiant technique du KPI | `test_pass_rate` |
| `kpi_name` | Libellé lisible | `Test Pass Rate (Realize)` |
| `severity` | Niveau de gravité | `Rouge` ou `Orange` |
| `message` | Message automatique | `Test Pass Rate (Realize) est à 57.1% [Rouge] — Phase: REALIZE` |
| `corrective_action` | Action corrective recommandée (voir §11.5) | `Prioriser les corrections des scénarios KO...` |
| `is_read` | Lu ou non dans l'interface | `false` |
| `created_at` | Horodatage de création | `2026-07-27 08:53:56` |
| `resolved_at` | Horodatage de résolution (null = encore active) | `null` |

Le message est construit automatiquement selon ce modèle :
```
"{kpi_name} est à {valeur}{unité} [{rag}] — Phase: {phase}"
```

---

### 11.4 Transport en temps réel — SSE (Server-Sent Events)

Le backend n'utilise **pas** de WebSocket. Il utilise SSE (HTTP unidirectionnel, serveur → navigateur) :

1. Le frontend s'abonne à `/api/v1/stream/events` au chargement de la page
2. Dès qu'un fichier Excel est modifié et re-parsé, le backend envoie un événement JSON :
   ```json
   { "type": "kpi_update", "data": { "file": "nom_fichier.xlsx", "kpi_count": 23 } }
   ```
3. Le frontend reçoit cet événement et recharge automatiquement les données KPI et alertes via les endpoints REST
4. Le badge "alertes non lues" dans la sidebar se met à jour sans rechargement de page

**Délai de debounce :** 3 secondes après la dernière modification détectée avant de déclencher le pipeline. Cela évite plusieurs recalculs si Excel sauvegarde plusieurs fois en rafale (autosave).

**Fichiers exclus :** les fichiers temporaires Excel (`~$nom_fichier.xlsx`) sont ignorés.

---

### 11.5 Actions correctives — d'où viennent-elles ?

Les actions correctives sont **statiques et prédéfinies** dans le code (`backend/alerts/engine.py`). Elles ne sont pas générées par IA — ce sont des recommandations PMO basées sur les bonnes pratiques SAP Activate.

Chaque `kpi_id` est associé à une recommandation précise :

| KPI | Action corrective associée |
|-----|---------------------------|
| **planning_adherence** | Revoir le planning avec le chef de projet et identifier les tâches bloquées. |
| **milestone_adherence** | Organiser un COPROJ d'urgence pour analyser les retards de jalons. |
| **issue_closure_rate** | Augmenter la fréquence des points RAID et assigner des responsables uniques. |
| **risk_exposure** | Activer les plans d'atténuation des risques prioritaires. |
| **open_critical_risks** | Escalader les risques critiques au COPIL immédiatement. |
| **workshop_progress** | Replanifier les ateliers manquants et confirmer la disponibilité des Key Users. |
| **fit_standard_pct** | Analyser les Gaps et évaluer le coût/délai des développements spécifiques. |
| **open_gaps** | Organiser des sessions de décision Fit/Gap avec le client. |
| **wricef_progress** | Revoir la charge de développement ABAP et envisager des ressources supplémentaires. |
| **config_progress** | Identifier les dépendances bloquantes entre objets de configuration. |
| **test_pass_rate** | Prioriser les corrections des scénarios KO et organiser des sessions de re-test. |
| **defect_density** | Renforcer les revues de code et la phase de test unitaire. |
| **migration_success_rate** | Analyser les erreurs de migration et organiser un atelier de nettoyage données. |
| **uat_signoff_rate** | Relancer les Key Users pour les signoffs en attente. Vérifier les blocages. |
| **cutover_readiness** | Vérifier la liste des prérequis Go-Live et escalader les points bloquants. |
| **golive_readiness** | Compléter la checklist Go-Live et confirmer les ressources hypercare. |
| **sla_compliance** | Analyser les tickets hors-SLA et renforcer l'équipe support si nécessaire. |
| **user_adoption** | Organiser des sessions de formation complémentaires et du support utilisateur. |
| **ci_delivery_rate** | Prioriser le backlog d'évolutions et allouer des ressources dédiées. |
| **resource_utilization** | Vérifier la disponibilité des ressources et les congés planifiés. |
| **action_closure_rate** | Organiser un suivi hebdomadaire des actions ouvertes avec les responsables. |
| **programme_health_index** | Tenir une réunion COPIL de crise pour analyser les KPIs sous les seuils. |

> Si un KPI n'a pas d'action corrective définie (cas impossible en pratique mais géré par le code), le message de fallback est : `"Analyser la situation et prendre les mesures correctives appropriées."`

---

### 11.6 Cycle de vie d'une alerte

```
[Créée]
   │  KPI passe Orange ou Rouge
   │
   ├──► is_read = false  → badge rouge visible dans la sidebar
   │
   │  L'utilisateur ouvre le panneau Alertes
   │
   ├──► is_read = true   → badge disparaît
   │
   │  Recalcul suivant : KPI repasse Vert
   │
   └──► resolved_at = NOW  → alerte archivée, disparaît de la liste active
```

**Comportement si le KPI reste en Orange/Rouge au recalcul suivant :**
- L'ancienne alerte est clôturée (`resolved_at` renseigné)
- Une nouvelle alerte est créée avec l'horodatage actuel
- Cela crée un historique des alertes permettant de voir combien de fois un KPI a déclenché une alerte

---

### 11.7 Accès aux alertes via l'API

| Endpoint | Description |
|----------|-------------|
| `GET /api/v1/alerts` | Liste toutes les alertes actives (non résolues) |
| `GET /api/v1/alerts?unread_only=true` | Alertes non lues uniquement |
| `PATCH /api/v1/alerts/{id}/read` | Marquer une alerte comme lue |
| `GET /api/v1/stream/events` | Flux SSE temps réel |

---

### 11.8 Comment modifier une action corrective

Pour personnaliser les actions correctives, éditer le dictionnaire dans :

```
PMO_Radar/backend/alerts/engine.py
```

```python
CORRECTIVE_ACTIONS = {
    "planning_adherence": "Votre action corrective personnalisée ici.",
    ...
}
```

Le backend redémarre automatiquement (Uvicorn `--reload`) et la nouvelle action est active immédiatement.

---

*Sections 1–10 : KPIs et seuils · Section 11 : Alertes — PMO Radar v1.0*


---

# Architecture — PMO Radar

## 1. Vue d'ensemble

PMO Radar est une application **full-stack locale** composée de deux services indépendants qui communiquent via HTTP et SSE.

```
┌─────────────────────────────────────────────────────────────────────┐
│                        Poste de travail local                       │
│                                                                     │
│   Fichiers Excel (.xlsx)         Base de données                    │
│   C:\...\projectkiro\            C:\...\PMO_Radar\database\         │
│   ├── Prepare\                   └── PMO.db  (SQLite WAL mode)      │
│   ├── Explore\                                                      │
│   ├── Realize\          ┌──────────────────────────────┐            │
│   ├── Deploy\           │     BACKEND   :8000          │            │
│   └── Run\              │     FastAPI + Uvicorn        │            │
│         │               │                              │            │
│         │  Watchdog      │  ┌──────────────────────┐   │            │
│         └──(fs events)──►│  │   Excel Parser       │   │            │
│                          │  │   (pandas/openpyxl)  │   │            │
│                          │  └──────────┬───────────┘   │            │
│                          │             │ SQLAlchemy ORM │            │
│                          │  ┌──────────▼───────────┐   │            │
│                          │  │   KPI Engine         │   │            │
│                          │  │   (23 KPIs calculés) │   │            │
│                          │  └──────────┬───────────┘   │            │
│                          │             │                │            │
│                          │  ┌──────────▼───────────┐   │            │
│                          │  │   Alert Engine       │   │            │
│                          │  │   (RAG → alertes)    │   │            │
│                          │  └──────────┬───────────┘   │            │
│                          │             │ SSE broadcast  │            │
│                          │  ┌──────────▼───────────┐   │            │
│                          │  │   REST API /api/v1   │   │            │
│                          │  │   + SSE /events      │   │            │
│                          │  └──────────────────────┘   │            │
│                          └──────────────┬───────────────┘            │
│                                         │ HTTP / SSE                 │
│                          ┌──────────────▼───────────────┐            │
│                          │     FRONTEND   :5173          │            │
│                          │     React + Vite              │            │
│                          │     (proxy → :8000)           │            │
│                          └───────────────────────────────┘            │
└─────────────────────────────────────────────────────────────────────┘
```

---

## 2. Structure des dossiers

```
PMO_Radar/
│
├── backend/                        ← Service Python (FastAPI)
│   ├── main.py                     ← Point d'entrée, lifespan, CORS, routeur
│   ├── api/
│   │   ├── routes.py               ← Tous les endpoints REST + SSE
│   │   └── schemas.py              ← Schémas Pydantic (validation I/O)
│   ├── models/
│   │   └── base_models.py          ← 22 tables ORM SQLAlchemy
│   ├── database/
│   │   └── engine.py               ← Engine SQLite, SessionLocal, Base
│   ├── excel/
│   │   └── parser.py               ← Parsers par fichier/onglet → ORM
│   ├── kpi/
│   │   └── engine.py               ← Calcul des 23 KPIs depuis la DB
│   ├── alerts/
│   │   └── engine.py               ← Génération alertes + actions correctives
│   ├── services/
│   │   └── watcher.py              ← Watchdog filesystem + SSE broadcaster
│   └── requirements.txt
│
├── config/
│   └── settings.py                 ← Chemins, seuils RAG, config API
│
├── database/
│   └── PMO.db                      ← SQLite (unique source persistée)
│
├── frontend/                       ← Service TypeScript (React + Vite)
│   ├── index.html
│   ├── vite.config.ts              ← Proxy /api → :8000, /events → :8000
│   ├── package.json
│   └── src/
│       ├── main.tsx                ← Bootstrap React, providers
│       ├── App.tsx                 ← Router, Sidebar, layout principal
│       ├── theme/
│       │   └── theme.ts            ← Thème MUI personnalisé
│       ├── api/
│       │   └── client.ts           ← Axios + tous les appels API typés
│       ├── hooks/
│       │   └── useSSE.ts           ← EventSource → invalide React Query cache
│       ├── components/
│       │   ├── layout/
│       │   │   └── Sidebar.tsx     ← Navigation + badge alertes
│       │   ├── kpi/
│       │   │   └── KPICard.tsx     ← Carte KPI avec couleur RAG
│       │   ├── charts/
│       │   │   ├── KPIRadarChart.tsx   ← Recharts RadarChart
│       │   │   ├── PhasePieChart.tsx   ← Recharts PieChart
│       │   │   └── RAGBarChart.tsx     ← Recharts BarChart
│       │   ├── alerts/
│       │   │   └── AlertsPanel.tsx ← Liste alertes avec actions correctives
│       │   └── tables/             ← (tables de données détaillées)
│       └── pages/
│           ├── ExecutiveDashboard.tsx   ← /
│           ├── PlanningDashboard.tsx    ← /planning
│           ├── GovernanceDashboard.tsx  ← /governance
│           ├── RiskRadar.tsx            ← /risks
│           ├── FunctionalDashboard.tsx  ← /functional
│           ├── TestingDashboard.tsx     ← /testing
│           ├── DataMigrationDashboard.tsx ← /migration
│           ├── GoLiveDashboard.tsx      ← /golive
│           ├── OperationsDashboard.tsx  ← /operations
│           └── AlertsPage.tsx           ← /alerts
│
├── exports/                        ← Répertoire exports (PDF, Excel)
├── KPI_REFERENCE.md                ← Ce fichier
├── start_all.bat                   ← Démarrage en un clic
├── start_backend.ps1               ← Démarrage backend seul
└── start_frontend.ps1              ← Démarrage frontend seul
```

---

## 3. Stack technique

### Backend

| Composant | Technologie | Version | Rôle |
|-----------|-------------|---------|------|
| Framework API | FastAPI | 0.111.0 | REST + SSE endpoints |
| Serveur ASGI | Uvicorn | 0.29.0 | HTTP server avec hot-reload |
| ORM | SQLAlchemy | 2.0.30 | Mapping Python ↔ SQLite |
| Validation | Pydantic | 2.7.1 | Schémas requête/réponse |
| Excel | pandas + openpyxl | 2.2.2 / 3.1.2 | Lecture et parsing .xlsx |
| Filesystem | watchdog | 4.0.0 | Surveillance des dossiers Excel |
| Base de données | SQLite (WAL mode) | — | Persistance locale |
| Config | Python module | — | `config/settings.py` |

### Frontend

| Composant | Technologie | Version | Rôle |
|-----------|-------------|---------|------|
| Framework UI | React | 18.3.1 | Composants et rendu |
| Build tool | Vite | 5.2.12 | Dev server + bundler (proxy inclus) |
| Langage | TypeScript | 5.4.5 | Typage statique |
| Design System | MUI (Material UI) | 5.15.18 | Composants UI + thème |
| Data Grid | @mui/x-data-grid | 7.4.0 | Tableaux avec tri/filtre |
| Graphiques | Recharts | 2.12.7 | Radar, Pie, Bar charts |
| État serveur | TanStack React Query | 5.37.1 | Cache + invalidation auto |
| HTTP client | Axios | 1.7.2 | Appels REST typés |
| Routing | React Router DOM | 6.23.1 | Navigation SPA |
| Animations | Framer Motion | 11.2.6 | Transitions UI |

---

## 4. Flux de données — séquence complète

```
[1] Démarrage
    main.py lifespan()
        → create_all()       (crée les 22 tables si inexistantes)
        → sync_all_phases()  (parse tous les .xlsx de toutes les phases)
        → recalculate_all_kpis()
        → process_alerts()
        → ExcelWatcher.start()

[2] Requête dashboard (navigateur)
    GET /api/v1/projects/1/dashboard
        → routes.py → query SQLite (KPISnapshot, Alert, Risque, Issue)
        → DashboardSummary (Pydantic) → JSON → React Query cache

[3] Modification Excel (utilisateur)
    Sauvegarde fichier.xlsx
        → Watchdog on_modified()
        → Timer debounce 3s
        → sync_file(path)         (re-parse uniquement ce fichier)
        → recalculate_all_kpis()  (recalcule tous les KPIs)
        → process_alerts()        (résout anciens, crée nouveaux)
        → _broadcast("kpi_update", {...})
        → SSE → useSSE.ts → qc.invalidateQueries()
        → React Query refetch → UI mise à jour

[4] Alerte lue (utilisateur)
    PATCH /api/v1/alerts/{id}/read
        → alert.is_read = True → badge décrémenté
```

---

## 5. Base de données — 22 tables

```
projects            ← 1 ligne = 1 projet SAP
│
├── gouvernance          (PMP — instances de gouvernance)
├── raci                 (PMP — matrice RACI)
├── staffing             (PMP — équipe projet)
├── macro_planning       (Master Plan — tâches/jalons)
├── plan_de_charge       (Master Plan — charge planifiée vs réelle)
├── risques              (RID Log — risques toutes phases)
├── issues               (RID Log — issues toutes phases)
├── decisions            (RID Log — décisions prises)
├── action_plans         (RID Log — plan d'actions)
├── indicateurs_qualite  (PAQSI)
├── validation_livrables (PAQSI)
├── workshops            (Workshop Management)
├── workshop_presence    (Workshop Management — feuilles présence)
├── fit_gap              (Fit-Gap Register)
├── wricef               (Fit-Gap Register + Dev Config Tracker)
├── deliverables         (Deliverable Register — SFG/SFD)
├── migration_objets     (Data Migration — objets toutes phases)
├── migration_mocks      (Data Migration — runs de chargement)
├── parametrages         (Dev Config Tracker)
├── transport_logs       (Dev Config Tracker — transports SAP)
├── test_cases           (Test Management — Realize + Deploy)
├── anomalies            (Test Management — anomalies/bugs)
├── cutover_tasks        (Cutover Workbook)
├── golive_checklist     (Cutover Workbook — checklist)
├── support_tickets      (Hypercare Support Tracker)
├── continuous_improvements (CI Register)
├── adoption_utilisateurs   (KPI Operations Dashboard)
├── lessons_learned         (Knowledge Base)
│
├── kpi_snapshots        ← calculé automatiquement (jamais saisi manuellement)
├── alerts               ← généré automatiquement par l'Alert Engine
└── audit_logs           ← traçabilité des modifications
```

> **Règle d'or :** aucune donnée n'est saisie directement dans la base. Tout passe par les fichiers Excel → parser → ORM.

---

## 6. API REST — endpoints disponibles

| Méthode | Endpoint | Description |
|---------|----------|-------------|
| GET | `/api/v1/projects` | Liste des projets |
| GET | `/api/v1/projects/{id}` | Détail projet |
| GET | `/api/v1/projects/{id}/dashboard` | Résumé exécutif complet |
| GET | `/api/v1/projects/{id}/kpis` | Tous les KPI snapshots |
| GET | `/api/v1/projects/{id}/alerts` | Alertes actives |
| PATCH | `/api/v1/alerts/{id}/read` | Marquer une alerte comme lue |
| GET | `/api/v1/projects/{id}/risks` | Risques (filtrable par phase) |
| GET | `/api/v1/projects/{id}/workshops` | Ateliers |
| GET | `/api/v1/projects/{id}/tests` | Cas de test |
| GET | `/api/v1/projects/{id}/planning` | Macro-planning |
| GET | `/api/v1/projects/{id}/fitgap` | Registre Fit-Gap |
| GET | `/api/v1/projects/{id}/wricef` | WRICEF |
| GET | `/api/v1/projects/{id}/tickets` | Tickets support |
| POST | `/api/v1/projects/{id}/sync` | Forcer re-sync Excel |
| GET | `/api/v1/stream/events` | Flux SSE temps réel |
| GET | `/health` | Health check |
| GET | `/docs` | Swagger UI |
| GET | `/redoc` | ReDoc |

---

## 7. Communication Frontend ↔ Backend

```
Frontend :5173                            Backend :8000
     │                                         │
     │  Vite proxy /api/** ──────────────────► │ FastAPI /api/v1/**
     │                                         │   (JSON REST)
     │  Vite proxy /events ──────────────────► │ SSE endpoint
     │  EventSource (keep-alive)               │   (text/event-stream)
     │                                         │
     │  React Query cache                      │
     │  (staleTime: 30s, retry: 2)             │
     │                                         │
     │◄── kpi_update event ────────────────────│
     │    qc.invalidateQueries()               │
     │    → refetch automatique                │
```

Le proxy Vite évite tout problème CORS en développement : le frontend appelle `/api/v1/...` et Vite redirige vers `http://localhost:8000/api/v1/...` de façon transparente.

---

## 8. Démarrage des services

```
start_all.bat
├── start "PMO Radar Backend" → start_backend.ps1
│       python -m venv .venv
│       pip install -r requirements.txt
│       uvicorn backend.main:app --host 0.0.0.0 --port 8000 --reload
│
└── start "PMO Radar Frontend" → start_frontend.ps1 (après 5s)
        npm install
        npm run dev  (Vite sur :5173)
```

Pour démarrer manuellement sans les scripts :
```powershell
# Terminal 1 — depuis PMO_Radar/
python -m uvicorn backend.main:app --host 0.0.0.0 --port 8000 --reload

# Terminal 2 — depuis PMO_Radar/frontend/
npm run dev
```

---

*Architecture documentée depuis le code source — PMO Radar v1.0*
