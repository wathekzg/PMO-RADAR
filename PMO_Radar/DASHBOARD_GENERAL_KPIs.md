# Dashboard General — KPIs : Sources, Calcul et Seuils

> Ce document décrit **uniquement** les KPIs affichés sur le dashboard General (Executive Dashboard).
> Chaque KPI est calculé automatiquement depuis les fichiers Excel — aucune saisie manuelle.

---

## Ce que le dashboard affiche

```
┌─────────────────────────────────────────────────────────────────┐
│  Project Timeline  (sélecteur de site + phases + tâches)        │
├─────────────────────────────────────────────────────────────────┤
│  Programme Health Index (PHI)  — indicateur central             │
│  + Risques critiques · Issues ouvertes · Alertes non lues       │
│  + Chips : Planning · Tests · Migration · Adoption              │
├────────────┬────────────┬────────────┬────────────┬─────────────┤
│  KPI Card  │  KPI Card  │  KPI Card  │  KPI Card  │  KPI Card   │
│  (×10)     │            │            │            │             │
├────────────┴────────────┴────────────┴────────────┴─────────────┤
│  Radar Chart  │  Pie Chart (phases)  │  Bar Chart (RAG)         │
└───────────────┴──────────────────────┴──────────────────────────┘
```

Les **10 KPI Cards** affichées sont (filtre appliqué dans `ExecutiveDashboard.tsx`) :

| # | kpi_id | Nom affiché |
|---|--------|-------------|
| 1 | `planning_adherence` | Planning Adherence |
| 2 | `risk_exposure` | Risk Exposure (Open %) |
| 3 | `issue_closure_rate` | Issue Closure Rate |
| 4 | `workshop_progress` | Workshop Progress |
| 5 | `wricef_progress` | WRICEF Completion |
| 6 | `test_pass_rate` | Test Pass Rate (Realize) |
| 7 | `migration_success_rate` | Data Migration Success Rate |
| 8 | `uat_signoff_rate` | UAT Sign-Off Rate |
| 9 | `user_adoption` | User Adoption (avg) |
| 10 | `programme_health_index` | Programme Health Index |

---

## Flux complet : de l'Excel à la carte KPI

```
Fichier Excel (.xlsx)
      │
      ▼  backend/excel/parser.py
Table SQLite (ex: macro_planning, test_cases…)
      │
      ▼  backend/kpi/engine.py  →  recalculate_all_kpis()
Table kpi_snapshots
      │
      ▼  GET /api/v1/projects/1/dashboard
JSON → React Query cache
      │
      ▼  ExecutiveDashboard.tsx  →  filtre strategicKpis
KPI Cards + Radar + Bar + Pie Charts
```

---

## KPI 1 — Planning Adherence

| | |
|---|---|
| **kpi_id** | `planning_adherence` |
| **Fichier source** | `Prepare/02_Master_Project_Plan.xlsx` |
| **Onglet** | `Macro-planning` |
| **Table SQLite** | `macro_planning` |
| **Colonne clé** | `Statut` |
| **Formule** | `tâches avec Statut = "Terminé"` ÷ `total tâches` × 100 |
| **Unité** | % |
| 🟢 Vert | ≥ 90% |
| 🟠 Orange | ≥ 75% |
| 🔴 Rouge | < 75% |

**Code de calcul (`kpi/engine.py`) :**
```python
tasks = db.query(MacroPlanning).filter(project_id).all()
done  = sum(1 for t in tasks if t.statut.strip() == "Terminé")
value = done / len(tasks) * 100
```

---

## KPI 2 — Risk Exposure

| | |
|---|---|
| **kpi_id** | `risk_exposure` |
| **Fichier source** | `Prepare/03_RID_Log.xlsx` · `Realize/05_RID_Log_Realize.xlsx` · `Deploy/05_RID_Log_Deploy.xlsx` |
| **Onglet** | `Risques` |
| **Table SQLite** | `risques` |
| **Colonne clé** | `Statut` |
| **Formule** | `risques ouverts` ÷ `total risques` × 100 |
| **Risque "ouvert"** | Statut ≠ `Clos` / `Résolu` / `Fermé` |
| **Unité** | % |
| **Sens** | ↓ Lower is better |
| 🟢 Vert | ≤ 30% |
| 🟠 Orange | ≤ 60% |
| 🔴 Rouge | > 60% |

---

## KPI 3 — Issue Closure Rate

| | |
|---|---|
| **kpi_id** | `issue_closure_rate` |
| **Fichier source** | `Prepare/03_RID_Log.xlsx` · `Realize/05_RID_Log_Realize.xlsx` · `Deploy/05_RID_Log_Deploy.xlsx` |
| **Onglet** | `Issues` |
| **Table SQLite** | `issues` |
| **Colonne clé** | `Statut` |
| **Formule** | `issues avec Statut = "Résolu" ou "Clos"` ÷ `total issues` × 100 |
| **Unité** | % |
| 🟢 Vert | ≥ 80% |
| 🟠 Orange | ≥ 60% |
| 🔴 Rouge | < 60% |

---

## KPI 4 — Workshop Progress

| | |
|---|---|
| **kpi_id** | `workshop_progress` |
| **Fichier source** | `Explore/01_Workshop_Management_Workbook.xlsx` |
| **Onglet** | `Planning ateliers` |
| **Table SQLite** | `workshops` |
| **Colonne clé** | `Statut` · `Date` |
| **Formule** | `ateliers avec Statut = "Terminé" ou "Réalisé"` ÷ `total ateliers` × 100 |
| **Fallback** | Si aucun statut : compte les ateliers dont la `Date` ≤ aujourd'hui |
| **Unité** | % |
| 🟢 Vert | ≥ 80% |
| 🟠 Orange | ≥ 60% |
| 🔴 Rouge | < 60% |

---

## KPI 5 — WRICEF Completion

| | |
|---|---|
| **kpi_id** | `wricef_progress` |
| **Fichier source** | `Explore/02_Fit_Gap_Register.xlsx` · `Realize/01_Development_Configuration_Tracker.xlsx` |
| **Onglets** | `WRICEF` · `Développements WRICEF` |
| **Table SQLite** | `wricef` |
| **Colonne clé** | `Statut` |
| **Formule** | `WRICEF avec Statut = "Terminé" / "Livré" / "Validé"` ÷ `total WRICEF` × 100 |
| **Unité** | % |
| 🟢 Vert | ≥ 80% |
| 🟠 Orange | ≥ 60% |
| 🔴 Rouge | < 60% |

---

## KPI 6 — Test Pass Rate (Realize)

| | |
|---|---|
| **kpi_id** | `test_pass_rate` |
| **Fichier source** | `Realize/02_Test_Management_Workbook_Realize.xlsx` |
| **Onglets** | `Tests unitaires` · `Tests intégration` · `Régression` |
| **Table SQLite** | `test_cases` (phase = REALIZE) |
| **Colonne clé** | `Résultat` |
| **Formule** | `tests avec Résultat = "OK"` ÷ `total tests REALIZE` × 100 |
| **Unité** | % |
| 🟢 Vert | ≥ 90% |
| 🟠 Orange | ≥ 75% |
| 🔴 Rouge | < 75% |

---

## KPI 7 — Data Migration Success Rate

| | |
|---|---|
| **kpi_id** | `migration_success_rate` |
| **Fichier source** | `Realize/03_Data_Migration_Workbook_Realize.xlsx` · `Explore/04_Data_Migration_Workbook_Explore.xlsx` |
| **Onglet** | `Chargements (Mock)` |
| **Table SQLite** | `migration_mocks` |
| **Colonne clé** | `Taux réussite` |
| **Formule** | Moyenne de tous les `taux_reussite` (valeur numérique ou %) |
| **Unité** | % |
| 🟢 Vert | ≥ 98% |
| 🟠 Orange | ≥ 95% |
| 🔴 Rouge | < 95% |

---

## KPI 8 — UAT Sign-Off Rate

| | |
|---|---|
| **kpi_id** | `uat_signoff_rate` |
| **Fichier source** | `Deploy/02_Test_Management_Workbook_Deploy.xlsx` |
| **Onglet** | `UAT` |
| **Table SQLite** | `test_cases` (phase = DEPLOY, test_type = UAT) |
| **Colonne clé** | `Signoff` |
| **Formule** | `tests UAT avec Signoff = "Signé" ou "OK"` ÷ `total tests UAT` × 100 |
| **Unité** | % |
| 🟢 Vert | ≥ 90% |
| 🟠 Orange | ≥ 75% |
| 🔴 Rouge | < 75% |

---

## KPI 9 — User Adoption

| | |
|---|---|
| **kpi_id** | `user_adoption` |
| **Fichier source** | `Run/03_KPI_Operations_Dashboard.xlsx` |
| **Onglet** | `Adoption utilisateurs` |
| **Table SQLite** | `adoption_utilisateurs` |
| **Colonne clé** | `Taux adoption` |
| **Formule** | Moyenne de toutes les valeurs `taux_adoption` par module |
| **Unité** | % |
| 🟢 Vert | ≥ 80% |
| 🟠 Orange | ≥ 60% |
| 🔴 Rouge | < 60% |

---

## KPI 10 — Programme Health Index (PHI)

Le PHI est l'**indicateur central** du dashboard. C'est une moyenne pondérée des 9 KPIs précédents.

| | |
|---|---|
| **kpi_id** | `programme_health_index` |
| **Source** | Calculé en mémoire depuis les autres KPISnapshot — pas de table Excel directe |
| **Table SQLite** | `kpi_snapshots` (kpi_id = programme_health_index) |
| **Unité** | % |

### Formule de pondération

```
PHI = Σ (valeur_normalisée × poids) / Σ poids
```

Les KPIs "lower is better" sont inversés avant calcul : `valeur_normalisée = max(0, 100 − valeur)`

| KPI | Poids | Sens |
|-----|-------|------|
| Planning Adherence | 15 | ↑ |
| Risk Exposure | 15 | ↓ inversé |
| Issue Closure Rate | 10 | ↑ |
| Workshop Progress | 10 | ↑ |
| WRICEF Completion | 10 | ↑ |
| Test Pass Rate | 10 | ↑ |
| Migration Success Rate | 10 | ↑ |
| UAT Sign-Off Rate | 10 | ↑ |
| User Adoption | 10 | ↑ |
| **Total** | **100** | |

> Si un KPI est absent (données manquantes dans l'Excel), son poids est retiré du dénominateur — le PHI reste cohérent.

### Seuils PHI

| 🟢 Vert | ≥ 75% |
|---------|-------|
| 🟠 Orange | ≥ 55% |
| 🔴 Rouge | < 55% |

---

## Compteurs dans le bloc PHI (non-KPI)

Ces 3 valeurs s'affichent à côté du PHI — elles ne sont **pas** des KPISnapshot mais des requêtes SQL directes dans `/api/v1/projects/{id}/dashboard`.

| Compteur | Source | Requête SQL |
|----------|--------|-------------|
| **Risques critiques** | Table `risques` | `Impact = "Élevé"` ET `Statut ∉ {Clos, Résolu}` |
| **Issues ouvertes** | Table `issues` | `Statut ∉ {Résolu, Clos}` |
| **Alertes non lues** | Table `alerts` | `is_read = false` ET `resolved_at = null` |

---

## Chips de résumé (sous le PHI)

| Chip | kpi_id source |
|------|--------------|
| Planning: X% | `planning_adherence` |
| Tests: X% | `test_pass_rate` |
| Migration: X% | `migration_success_rate` |
| Adoption: X% | `user_adoption` |

Ces valeurs viennent du même objet `DashboardSummary` retourné par l'API — pas de requête supplémentaire.

---

## Tableau récapitulatif — tous les seuils

| KPI | Fichier Excel | Onglet | Vert | Orange | Rouge | Sens |
|-----|--------------|--------|------|--------|-------|------|
| Planning Adherence | `02_Master_Project_Plan.xlsx` | Macro-planning | ≥ 90% | ≥ 75% | < 75% | ↑ |
| Risk Exposure | `03_RID_Log.xlsx` (×3) | Risques | ≤ 30% | ≤ 60% | > 60% | ↓ |
| Issue Closure Rate | `03_RID_Log.xlsx` (×3) | Issues | ≥ 80% | ≥ 60% | < 60% | ↑ |
| Workshop Progress | `01_Workshop_Management_Workbook.xlsx` | Planning ateliers | ≥ 80% | ≥ 60% | < 60% | ↑ |
| WRICEF Completion | `02_Fit_Gap_Register.xlsx` | WRICEF | ≥ 80% | ≥ 60% | < 60% | ↑ |
| Test Pass Rate | `02_Test_Management_Workbook_Realize.xlsx` | Tests unitaires/intégration | ≥ 90% | ≥ 75% | < 75% | ↑ |
| Migration Success Rate | `03_Data_Migration_Workbook_Realize.xlsx` | Chargements (Mock) | ≥ 98% | ≥ 95% | < 95% | ↑ |
| UAT Sign-Off Rate | `02_Test_Management_Workbook_Deploy.xlsx` | UAT | ≥ 90% | ≥ 75% | < 75% | ↑ |
| User Adoption | `03_KPI_Operations_Dashboard.xlsx` | Adoption utilisateurs | ≥ 80% | ≥ 60% | < 60% | ↑ |
| **Programme Health Index** | *(calculé)* | — | **≥ 75%** | **≥ 55%** | **< 55%** | ↑ |

---

## Où modifier les seuils

Tous les seuils sont définis dans un seul fichier :

```
PMO_Radar/config/settings.py
```

```python
KPI_THRESHOLDS = {
    "planning_adherence":     {"green": 90, "orange": 75},
    "risk_exposure":          {"green": 30, "orange": 60},   # lower is better
    "issue_closure_rate":     {"green": 80, "orange": 60},
    "workshop_progress":      {"green": 80, "orange": 60},
    "wricef_progress":        {"green": 80, "orange": 60},
    "test_pass_rate":         {"green": 90, "orange": 75},
    "migration_success_rate": {"green": 98, "orange": 95},
    "uat_signoff_rate":       {"green": 90, "orange": 75},
    "user_adoption":          {"green": 80, "orange": 60},
    "programme_health_index": {"green": 75, "orange": 55},
}
```

Modifier une valeur dans ce fichier suffit — le backend recharge automatiquement (Uvicorn `--reload`) et les couleurs RAG sont recalculées au prochain sync.

---

## Où modifier les poids du PHI

Dans `PMO_Radar/backend/kpi/engine.py`, fonction `_programme_health_index()` :

```python
weights = {
    "planning_adherence":    15,
    "risk_exposure":         15,
    "issue_closure_rate":    10,
    "workshop_progress":     10,
    "wricef_progress":       10,
    "test_pass_rate":        10,
    "migration_success_rate":10,
    "uat_signoff_rate":      10,
    "user_adoption":         10,
}
```

---

*DASHBOARD_GENERAL_KPIs.md — PMO Radar v1.0*


---

# Indicateurs Exécutifs — PHI & PSH

> Cette section est rédigée pour être intégrée directement dans un rapport de projet.  
> Elle décrit en détail les deux KPIs centraux du dashboard exécutif, leur logique de calcul, leurs sources de données et leur interprétation.

---

## KPI A — Programme Health Index (PHI)

### Définition

Le **Programme Health Index (PHI)** est l'indicateur de santé opérationnelle du programme SAP. Il mesure **la qualité d'exécution des livrables** du projet en agrégeant 9 KPIs fonctionnels issus de toutes les phases SAP Activate (Prepare → Run).

Il répond à la question : **"Est-ce que le travail est bien fait ?"**

### Nature

| Attribut | Valeur |
|----------|--------|
| **Type** | KPI synthétique — moyenne pondérée |
| **Domaine** | Qualité opérationnelle |
| **Périmètre** | Toutes phases (ALL) |
| **Unité** | % |
| **Fréquence de calcul** | À chaque synchronisation Excel (temps réel) |
| **Source de données** | 9 KPIs fonctionnels stockés dans la table `kpi_snapshots` |
| **Fichier de calcul** | `backend/kpi/engine.py` → `_programme_health_index()` |

### Formule mathématique

$$PHI = \frac{\sum_{i=1}^{n} (v_i^{norm} \times w_i)}{\sum_{i=1}^{n} w_i}$$

Où :
- $v_i^{norm}$ = valeur normalisée du KPI $i$ (voir règle d'inversion ci-dessous)
- $w_i$ = poids du KPI $i$
- $n$ = nombre de KPIs **disponibles** (les KPIs absents retirent leur poids du dénominateur)

**Règle d'inversion (lower is better) :**  
Pour les KPIs dont une valeur basse est meilleure (Risk Exposure), la valeur est inversée avant pondération :

$$v^{norm} = \max(0,\ 100 - v)$$

### Pondération des 9 KPIs contributeurs

| # | KPI | kpi_id | Poids | Source Excel | Sens |
|---|-----|--------|-------|-------------|------|
| 1 | Planning Adherence | `planning_adherence` | **15%** | `Prepare/02_Master_Project_Plan.xlsx` → Macro-planning | ↑ |
| 2 | Risk Exposure | `risk_exposure` | **15%** | `*/RID_Log*.xlsx` → Risques (toutes phases) | ↓ inversé |
| 3 | Issue Closure Rate | `issue_closure_rate` | **10%** | `*/RID_Log*.xlsx` → Issues (toutes phases) | ↑ |
| 4 | Workshop Progress | `workshop_progress` | **10%** | `Explore/01_Workshop_Management_Workbook.xlsx` → Planning ateliers | ↑ |
| 5 | WRICEF Completion | `wricef_progress` | **10%** | `Explore/02_Fit_Gap_Register.xlsx` → WRICEF | ↑ |
| 6 | Test Pass Rate | `test_pass_rate` | **10%** | `Realize/02_Test_Management_Workbook_Realize.xlsx` → Tests | ↑ |
| 7 | Migration Success Rate | `migration_success_rate` | **10%** | `Realize/03_Data_Migration_Workbook_Realize.xlsx` → Chargements | ↑ |
| 8 | UAT Sign-Off Rate | `uat_signoff_rate` | **10%** | `Deploy/02_Test_Management_Workbook_Deploy.xlsx` → UAT | ↑ |
| 9 | User Adoption | `user_adoption` | **10%** | `Run/03_KPI_Operations_Dashboard.xlsx` → Adoption | ↑ |
| | **Total** | | **100%** | | |

> **Poids adaptatif :** si un KPI est absent (données manquantes dans l'Excel), son poids est retiré du dénominateur. Le PHI reste cohérent même si certaines phases ne sont pas encore renseignées.

### Exemple de calcul

Pour le projet COFICAB (valeurs réelles) :

| KPI | Valeur brute | Valeur normalisée | Poids | Contribution |
|-----|-------------|-------------------|-------|-------------|
| Planning Adherence | 30.8% | 30.8% | 15 | 4.62 |
| Risk Exposure | 35.7% | 64.3% (inversé) | 15 | 9.64 |
| Issue Closure Rate | 40.0% | 40.0% | 10 | 4.00 |
| Workshop Progress | 100.0% | 100.0% | 10 | 10.00 |
| WRICEF Completion | 0.0% | 0.0% | 10 | 0.00 |
| Test Pass Rate | 57.1% | 57.1% | 10 | 5.71 |
| Migration Success Rate | 98.6% | 98.6% | 10 | 9.86 |
| UAT Sign-Off Rate | 28.6% | 28.6% | 10 | 2.86 |
| User Adoption | 83.0% | 83.0% | 10 | 8.30 |
| **TOTAL** | | | **100** | **55.0** |

$$PHI = \frac{55.0}{100} = \mathbf{55.0\%} \rightarrow \text{🟠 Orange}$$

### Seuils RAG

| Couleur | Condition | Interprétation |
|---------|-----------|----------------|
| 🟢 **Vert** | PHI ≥ 75% | Programme en bonne santé — livrables de qualité |
| 🟠 **Orange** | 55% ≤ PHI < 75% | Attention — des KPIs clés sont sous les objectifs |
| 🔴 **Rouge** | PHI < 55% | Critique — dégradation significative de la qualité programme |

### Limites du PHI

Le PHI mesure la qualité des livrables mais **ne mesure pas le respect des délais**. Un projet peut avoir un PHI élevé (livrables de qualité) tout en étant en retard sur le planning. C'est pourquoi le PSH a été introduit comme indicateur complémentaire.

---

## KPI B — Project Schedule Health (PSH)

### Définition

Le **Project Schedule Health (PSH)** est l'indicateur de respect du calendrier du projet. Il mesure **si l'avancement réel des tâches correspond à ce qui était prévu à la date d'aujourd'hui** selon le planning Excel.

Il répond à la question : **"Est-ce qu'on est dans les délais ?"**

Ce KPI s'inspire du **Schedule Performance Index (SPI)** du standard PMBOK (Project Management Body of Knowledge), adapté au contexte SAP Activate multi-sites.

### Nature

| Attribut | Valeur |
|----------|--------|
| **Type** | KPI calculé — moyenne des SPI par phase active |
| **Domaine** | Gestion du calendrier / respect des délais |
| **Périmètre** | Phases actives (date début ≤ aujourd'hui ≤ date fin) |
| **Unité** | % |
| **Fréquence de calcul** | À chaque synchronisation Excel (temps réel) |
| **Source de données** | Tables `timeline_phases` + `timeline_tasks` (parsées depuis la feuille `project plan`) |
| **Fichier source Excel** | `Prepare/02_Master_Project_Plan.xlsx` → onglet `project plan` |
| **Fichier de calcul** | `backend/kpi/engine.py` → `_project_schedule_health()` |

### Concept : Schedule Performance Index (SPI)

Pour chaque phase en cours, on compare deux avancements :

```
Temps ──────────────────────────────────────────────────►
       │                    │                    │
   Date début           Aujourd'hui           Date fin
       │                    │                    │
       ├────────────────────┤                    │
       │  Jours écoulés     │                    │
       ├────────────────────────────────────────┤
                    Durée totale prévue
```

**Avancement théorique** (ce qui aurait dû être fait) :

$$AT = \frac{\text{Jours écoulés}}{\text{Durée totale prévue}} \times 100$$

**Avancement réel** (moyenne des `progress` des tâches dans l'Excel) :

$$AR = \frac{\sum_{t=1}^{n} progress_t}{n} \times 100$$

**SPI de la phase** :

$$SPI_{phase} = \min\left(\frac{AR}{AT},\ 1.0\right)$$

> Le SPI est plafonné à 1.0 : une phase en avance ne compense pas une autre en retard.

### Formule du PSH global

$$PSH = \frac{\sum_{phases\ actives} SPI_{phase}}{N_{phases\ actives}} \times 100$$

Où $N_{phases\ actives}$ = nombre de phases dont la date de début est passée et la date de fin n'est pas dépassée de plus de 30 jours.

**Phases non incluses dans le calcul :**
- Phases non commencées (aujourd'hui < date début) → pas encore applicable
- Phases terminées depuis plus de 30 jours → archivées, non pertinentes
- Phases sans données de tâches dans l'Excel → ignorées

### Données sources dans l'Excel

La feuille `project plan` du fichier `02_Master_Project_Plan.xlsx` contient :

| Colonne Excel | Description | Utilisée pour |
|--------------|-------------|---------------|
| Colonne A | Nom de la tâche / phase / site | Identification |
| Colonne D | Date début (`Start date`) | Calcul AT |
| Colonne E | Date fin (`End date`) | Calcul AT |
| Colonne F | Progress (0.0 à 1.0) | Calcul AR |

Les **5 sites** disponibles sont : COFICAB EGYPT, COFICAB INDIA, COFICAB KENITRA, COFICAB MA & INT, COFICAB MAROCCO TANGIER.  
Les **6 phases** par site : Project Preparation → Fit to Coremodel → Realize → Deploy → Go-live → Hypercare and Guaranty.

### Exemple de calcul (données réelles — 6 août 2026)

**Phase : Fit to Coremodel — COFICAB EGYPT**

| Paramètre | Valeur |
|-----------|--------|
| Date début | 29 juin 2026 |
| Date fin | 31 août 2026 |
| Durée totale | 63 jours |
| Aujourd'hui | 6 août 2026 |
| Jours écoulés | 38 jours |
| **Avancement théorique (AT)** | 38 / 63 × 100 = **60.3%** |
| Tâches avec progress | 5 tâches à 60%, 1 à 30%, 1 à 0% |
| **Avancement réel (AR)** | moyenne = **52.9%** |
| **SPI** | 52.9 / 60.3 = **0.877** |
| **SPI × 100** | **87.7%** |

**PSH global (toutes phases actives, tous sites) :**

$$PSH = \frac{0.877 + ... }{N} \times 100 = \mathbf{92.3\%} \rightarrow \text{🟠 Orange}$$

Interprétation : le projet a consommé plus de temps qu'il n'a avancé sur les tâches — léger retard récupérable.

### Seuils RAG

| Couleur | Condition | Interprétation opérationnelle |
|---------|-----------|-------------------------------|
| 🟢 **Vert** | PSH ≥ 95% | Dans les temps — avancement réel conforme au calendrier |
| 🟠 **Orange** | 80% ≤ PSH < 95% | Léger retard — récupérable si actions correctrices immédiates |
| 🔴 **Rouge** | PSH < 80% | Retard critique — risque de dépassement de la date Go-Live |

### KPIs SPI par phase (affichés en chips sous le PSH)

En plus du PSH global, un SPI individuel est calculé pour chaque phase active :

| kpi_id | Phase | Affiché comme |
|--------|-------|--------------|
| `psh_project_preparation` | Project Preparation | Chip "Project Preparation: X%" |
| `psh_fit_to_coremodel` | Fit to Coremodel | Chip "Fit to Coremodel: X%" |
| `psh_realize` | Realize | Chip "Realize: X%" |
| `psh_deploy` | Deploy | Chip "Deploy: X%" |
| `psh_go_live` | Go-live | Chip "Go-live: X%" |
| `psh_hypercare_and_guaranty` | Hypercare | Chip "Hypercare and Guaranty: X%" |

Ces chips permettent d'identifier **quelle phase spécifique** est en retard sans avoir à naviguer dans la timeline.

---

## Comparaison PHI vs PSH

| Dimension | PHI | PSH |
|-----------|-----|-----|
| **Question** | Est-ce qu'on fait bien le travail ? | Est-ce qu'on est dans les délais ? |
| **Mesure** | Qualité des livrables | Respect du calendrier |
| **Base de calcul** | 9 KPIs fonctionnels | Dates de phases + progress tâches |
| **Standard de référence** | Bonne pratique PMO SAP Activate | SPI — PMBOK / ANSI 748 |
| **Mise à jour** | À chaque sync Excel | À chaque sync Excel |
| **Valeur actuelle** | **63.2%** 🟠 | **92.3%** 🟠 |
| **Seuil Vert** | ≥ 75% | ≥ 95% |
| **Seuil Orange** | ≥ 55% | ≥ 80% |
| **Seuil Rouge** | < 55% | < 80% |
| **Action si Rouge** | Réunion COPIL qualité | Révision planning + escalade délais |

### Matrice d'interprétation combinée

| PHI | PSH | Diagnostic | Action recommandée |
|-----|-----|-----------|-------------------|
| 🟢 | 🟢 | Projet en excellente santé | Maintenir le rythme |
| 🟢 | 🟠 | Qualité bonne mais léger retard | Revoir le planning, augmenter cadence |
| 🟢 | 🔴 | Qualité bonne mais retard critique | Escalader au COPIL, réviser Go-Live |
| 🟠 | 🟢 | Dans les délais mais qualité à surveiller | Renforcer revues qualité |
| 🟠 | 🟠 | Retard léger + qualité à surveiller | Réunion de suivi hebdomadaire |
| 🟠 | 🔴 | Retard critique + qualité dégradée | COPIL de crise urgent |
| 🔴 | 🟢 | Qualité critique malgré le respect des délais | Revoir les standards qualité |
| 🔴 | 🟠 | Dégradation multi-dimensionnelle | Plan de redressement |
| 🔴 | 🔴 | Projet en danger | Escalade direction + plan de crise |

> **Situation actuelle du projet :** PHI 🟠 (63.2%) + PSH 🟠 (92.3%)  
> Diagnostic : le projet est légèrement en retard sur le calendrier et la qualité opérationnelle est en dessous des objectifs. Des actions correctrices sur le WRICEF, le planning et les UAT sont prioritaires.

---

## Localisation des paramètres dans le code

### Modifier les poids du PHI

Fichier : `PMO_Radar/backend/kpi/engine.py` → fonction `_programme_health_index()`

```python
weights = {
    "planning_adherence":    15,   # ← modifier ici
    "risk_exposure":         15,
    "issue_closure_rate":    10,
    "workshop_progress":     10,
    "wricef_progress":       10,
    "test_pass_rate":        10,
    "migration_success_rate":10,
    "uat_signoff_rate":      10,
    "user_adoption":         10,
}
```

### Modifier les seuils PHI et PSH

Fichier : `PMO_Radar/config/settings.py`

```python
KPI_THRESHOLDS = {
    "programme_health_index":  {"green": 75, "orange": 55},   # PHI
    "project_schedule_health": {"green": 95, "orange": 80},   # PSH global
    "psh_fit_to_coremodel":    {"green": 95, "orange": 80},   # SPI par phase
    ...
}
```

### Modifier le plafond SPI

Fichier : `PMO_Radar/backend/kpi/engine.py` → fonction `_project_schedule_health()`

```python
spi = min(real_pct / theo_pct, 1.0)  # ← changer 1.0 pour autoriser "sur-avancement"
```

---

*Documentation générée depuis le code source — PMO Radar v1.0 — Projet SAP S/4HANA COFICAB*


---

# Pyramide de pilotage — Les 11 KPIs du Dashboard General

> Cette section décrit la structuration des KPIs en trois niveaux de pilotage.
> Elle est directement exploitable pour un rapport de projet.

---

## Vue d'ensemble — La pyramide des 11 KPIs

Les 11 KPIs du dashboard General se répartissent en trois niveaux de pilotage, dans l'ordre chronologique du projet (Prepare → Explore → Realize → Deploy → Run).

```
                    ┌─────────────────────────────┐
                    │      NIVEAU STRATÉGIQUE      │  ← Comité de Pilotage (COPIL)
                    │   PHI  ·  PSH               │     Vision synthétique programme
                    └──────────────┬──────────────┘
                                   │
          ┌────────────────────────┴────────────────────────┐
          │              NIVEAU TACTIQUE                     │  ← PMO & Chefs de workstream
          │  Planning · Risks · Issues · Workshops          │     Arbitrage et escalade
          │  WRICEF · UAT Sign-Off                          │     par phase ou domaine
          └───────────────────────┬─────────────────────────┘
                                  │
     ┌────────────────────────────┴──────────────────────────────┐
     │                   NIVEAU OPÉRATIONNEL                      │  ← Équipes terrain
     │           Test Pass Rate · Migration · Adoption           │     Exécution quotidienne
     └────────────────────────────────────────────────────────────┘
```

---

## Niveau 1 — Stratégique (Comité de Pilotage)

Ce niveau s'adresse au COPIL. Il fournit une **vue synthétique de l'état du programme** à travers deux indicateurs composites. Ces deux KPIs sont affichés en priorité sur le dashboard et occupent toute la largeur du premier bloc.

### KPI S1 — Programme Health Index (PHI)

| | |
|---|---|
| **kpi_id** | `programme_health_index` |
| **Phase** | ALL |
| **Catégorie** | Executive |
| **Objet** | Qualité opérationnelle — **"Est-ce qu'on fait bien le travail ?"** |
| **Calcul** | Moyenne pondérée de 9 KPIs fonctionnels (voir détail §KPI A) |
| **Seuil Vert** | ≥ 75% |
| **Seuil Orange** | ≥ 55% |
| **Seuil Rouge** | < 55% |
| **Valeur actuelle** | **63.2%** 🟠 |

### KPI S2 — Project Schedule Health (PSH)

| | |
|---|---|
| **kpi_id** | `project_schedule_health` |
| **Phase** | ALL |
| **Catégorie** | Executive |
| **Objet** | Respect des délais — **"Est-ce qu'on est dans les temps ?"** |
| **Calcul** | SPI global = moyenne des SPI de toutes les phases actives × 100 |
| **Seuil Vert** | ≥ 95% |
| **Seuil Orange** | ≥ 80% |
| **Seuil Rouge** | < 80% |
| **Valeur actuelle** | **92.3%** 🟠 |

---

## Niveau 2 — Tactique (PMO & Chefs de Workstream)

Ce niveau permet au PMO et aux chefs de workstream d'**arbitrer et d'escalader** par phase ou par domaine. Les 6 KPIs couvrent les phases Prepare, All, Explore et Deploy.

### KPI T1 — Planning Adherence

| | |
|---|---|
| **kpi_id** | `planning_adherence` |
| **Phase** | PREPARE |
| **Catégorie** | Planning |
| **Objet** | Avancement du macro-planning — tâches terminées vs prévues |
| **Source** | `Prepare/02_Master_Project_Plan.xlsx` → onglet `Macro-planning` · colonne `Statut = "Terminé"` |
| **Formule** | `(Tâches "Terminé") / (Total tâches) × 100` |
| **Seuil Vert** | ≥ 90% |
| **Seuil Orange** | ≥ 75% |
| **Seuil Rouge** | < 75% |

### KPI T2 — Risk Exposure

| | |
|---|---|
| **kpi_id** | `risk_exposure` |
| **Phase** | ALL |
| **Catégorie** | Risk |
| **Objet** | Exposition aux risques ouverts — % de risques non clôturés |
| **Source** | `*/RID_Log*.xlsx` → onglet `Risques` · colonne `Statut` (toutes phases) |
| **Formule** | `(Risques ouverts) / (Total risques) × 100` · lower is better |
| **Seuil Vert** | ≤ 30% |
| **Seuil Orange** | ≤ 60% |
| **Seuil Rouge** | > 60% |

### KPI T3 — Issue Closure Rate

| | |
|---|---|
| **kpi_id** | `issue_closure_rate` |
| **Phase** | ALL |
| **Catégorie** | Governance |
| **Objet** | Capacité à résoudre les blocages — issues clôturées vs total |
| **Source** | `*/RID_Log*.xlsx` → onglet `Issues` · colonne `Statut = "Résolu" / "Clos"` |
| **Formule** | `(Issues clôturées) / (Total issues) × 100` |
| **Seuil Vert** | ≥ 80% |
| **Seuil Orange** | ≥ 60% |
| **Seuil Rouge** | < 60% |

### KPI T4 — Workshop Progress

| | |
|---|---|
| **kpi_id** | `workshop_progress` |
| **Phase** | EXPLORE |
| **Catégorie** | Functional |
| **Objet** | Avancement des ateliers de cadrage Fit-to-Standard |
| **Source** | `Explore/01_Workshop_Management_Workbook.xlsx` → onglet `Planning ateliers` |
| **Formule** | `(Ateliers "Terminé" / "Réalisé") / (Total ateliers) × 100` |
| **Seuil Vert** | ≥ 80% |
| **Seuil Orange** | ≥ 60% |
| **Seuil Rouge** | < 60% |

### KPI T5 — WRICEF Completion

| | |
|---|---|
| **kpi_id** | `wricef_progress` |
| **Phase** | EXPLORE |
| **Catégorie** | Development |
| **Objet** | Avancement des développements spécifiques (WRICEF = Workflow, Report, Interface, Conversion, Enhancement, Form) |
| **Source** | `Explore/02_Fit_Gap_Register.xlsx` + `Realize/01_Development_Configuration_Tracker.xlsx` |
| **Formule** | `(WRICEF "Terminé" / "Livré" / "Validé") / (Total WRICEF) × 100` |
| **Seuil Vert** | ≥ 80% |
| **Seuil Orange** | ≥ 60% |
| **Seuil Rouge** | < 60% |

### KPI T6 — UAT Sign-Off Rate

| | |
|---|---|
| **kpi_id** | `uat_signoff_rate` |
| **Phase** | DEPLOY |
| **Catégorie** | Quality |
| **Objet** | Validation métier avant mise en production — % de scénarios UAT signés |
| **Source** | `Deploy/02_Test_Management_Workbook_Deploy.xlsx` → onglet `UAT` · colonne `Signoff = "Signé" / "OK"` |
| **Formule** | `(UAT signés) / (Total UAT) × 100` |
| **Seuil Vert** | ≥ 90% |
| **Seuil Orange** | ≥ 75% |
| **Seuil Rouge** | < 75% |

---

## Niveau 3 — Opérationnel (Exécution Terrain)

Ce niveau suit l'**exécution quotidienne** des équipes sur le terrain. Les 3 KPIs couvrent les phases Realize et Run — les deux phases d'exécution intensive.

### KPI O1 — Test Pass Rate

| | |
|---|---|
| **kpi_id** | `test_pass_rate` |
| **Phase** | REALIZE |
| **Catégorie** | Quality |
| **Objet** | Résultat des campagnes de test — % de cas de test validés |
| **Source** | `Realize/02_Test_Management_Workbook_Realize.xlsx` → onglets `Tests unitaires` · `Tests intégration` · `Régression` · colonne `Résultat = "OK"` |
| **Formule** | `(Tests "OK") / (Total tests REALIZE) × 100` |
| **Seuil Vert** | ≥ 90% |
| **Seuil Orange** | ≥ 75% |
| **Seuil Rouge** | < 75% |

### KPI O2 — Data Migration Success Rate

| | |
|---|---|
| **kpi_id** | `migration_success_rate` |
| **Phase** | REALIZE |
| **Catégorie** | Data |
| **Objet** | Résultat des chargements de données mock — taux de réussite moyen |
| **Source** | `Realize/03_Data_Migration_Workbook_Realize.xlsx` → onglet `Chargements (Mock)` · colonne `Taux réussite` |
| **Formule** | `Moyenne de toutes les valeurs "Taux réussite"` |
| **Seuil Vert** | ≥ 98% |
| **Seuil Orange** | ≥ 95% |
| **Seuil Rouge** | < 95% |

### KPI O3 — User Adoption

| | |
|---|---|
| **kpi_id** | `user_adoption` |
| **Phase** | RUN |
| **Catégorie** | Operations |
| **Objet** | Usage post-Go-Live — taux d'adoption des utilisateurs finaux par module |
| **Source** | `Run/03_KPI_Operations_Dashboard.xlsx` → onglet `Adoption utilisateurs` · colonne `Taux adoption` |
| **Formule** | `Moyenne des taux d'adoption par module` |
| **Seuil Vert** | ≥ 80% |
| **Seuil Orange** | ≥ 60% |
| **Seuil Rouge** | < 60% |

---

## Tableau récapitulatif des 11 KPIs par niveau

| Niveau | # | KPI | Phase | Valeur actuelle | RAG |
|--------|---|-----|-------|----------------|-----|
| **Stratégique** | S1 | Programme Health Index | ALL | 63.2% | 🟠 |
| **Stratégique** | S2 | Project Schedule Health | ALL | 92.3% | 🟠 |
| **Tactique** | T1 | Planning Adherence | PREPARE | 30.8% | 🔴 |
| **Tactique** | T2 | Risk Exposure | ALL | 35.7% | 🟠 |
| **Tactique** | T3 | Issue Closure Rate | ALL | 40.0% | 🔴 |
| **Tactique** | T4 | Workshop Progress | EXPLORE | 100.0% | 🟢 |
| **Tactique** | T5 | WRICEF Completion | EXPLORE | 0.0% | 🔴 |
| **Tactique** | T6 | UAT Sign-Off Rate | DEPLOY | 28.6% | 🔴 |
| **Opérationnel** | O1 | Test Pass Rate | REALIZE | 57.1% | 🔴 |
| **Opérationnel** | O2 | Migration Success Rate | REALIZE | 98.6% | 🟢 |
| **Opérationnel** | O3 | User Adoption | RUN | 83.0% | 🟢 |

---

## Asymétrie de la pyramide

La pyramide est **asymétrique** : seules les phases Realize et Run disposent d'un KPI opérationnel dédié, alors que Prepare, Explore et Deploy s'arrêtent au niveau tactique.

```
Phase         Stratégique   Tactique          Opérationnel
──────────────────────────────────────────────────────────
PREPARE       PHI · PSH     Planning Adh.     ✗ absent
EXPLORE       PHI · PSH     Workshop · WRICEF ✗ absent
REALIZE       PHI · PSH     —                 Test Pass · Migration ✓
DEPLOY        PHI · PSH     UAT Sign-Off       ✗ absent
RUN           PHI · PSH     —                 User Adoption ✓
```

**Recommandation pour combler les lacunes :**

| Phase | KPI opérationnel à ajouter | Source possible |
|-------|---------------------------|----------------|
| PREPARE | Taux de complétion des livrables SFG/SFD | `03_Deliverable_Register.xlsx` |
| EXPLORE | Taux de couverture des besoins documentés | `02_Fit_Gap_Register.xlsx` |
| DEPLOY | Cutover Readiness (déjà calculé) | `01_Deployment_Cutover_Workbook.xlsx` |

---

## Affichage dans le dashboard

Les 11 KPIs sont affichés sur le dashboard General (`/`) en trois blocs visuellement distincts, chacun précédé d'un en-tête coloré :

| Bloc | Couleur | Largeur des cards |
|------|---------|------------------|
| Niveau Stratégique | Indigo `#6366F1` | 2 cards × 50% largeur |
| Niveau Tactique | Bleu `#0070F3` | 6 cards × 33% largeur |
| Niveau Opérationnel | Cyan `#0891B2` | 3 cards × 33% largeur |

---

*Pyramide de pilotage — PMO Radar v1.0 — Projet SAP S/4HANA COFICAB*
