# Parts and Labour Reconciliation Implementation

Implements database persistence for parts matching, adds labour reconciliation workflow, enhances technician efficiency metrics, integrates reconciliation KPIs into dashboard, and adds comprehensive export capabilities. The implementation completes the original problem statement's requirements for linking parts and labour entries to job cards with confidence scoring.

Unlinked parts issues and labour entries were previously trapped in a workflow dead-end: match suggestions appeared on screen but accept/reject decisions never updated the database. This meant every refresh showed the same unlinked records, breaking the core reconciliation loop. The changes introduce transactional database updates that persist user decisions, enforce referential integrity through validation checks, prevent concurrent modification races with conditional WHERE clauses, and roll back on failure. Labour matching required a new engine mirroring parts reconciliation (weighted scoring, candidate filtering, audit trail) plus frontend integration, dashboard metrics, and export utilities.

Watch for: **Labour matching can't use date proximity** (confirmed: no timestamp column in labour_entries), capping achievable match scores at 85/100 instead of 100/100; **parts issue max score similarly capped at 80** when part_name is NULL since part_relevance awards 20 points.

**Verdict**: NEEDS_CHANGES

---

## High-level view

Parts reconciliation Accept workflow now updates `parts_issues.repair_order_id` via transaction with validation (job card exists, issue unlinked) and rollback on failure; rowcount=0 detection prevents silent concurrent modification losses. Labour matching engine built from scratch with technician (25), operation code (25), service type (20), date proximity (15 reserved but unusable), description (15) weights; actual max score 85 not 100 since labour_entries has no date column for temporal filtering. Technician analysis calculates labour efficiency as (standard_hours / actual_hours) × 100 with zero-division guard; frontend renders actual-vs-standard grouped bar and color-coded efficiency horizontal bar. Dashboard adds four KPIs (total_labour_entries, unlinked_labour_entries, avg_labour_efficiency_pct, parts_reconciliation_rate_pct) plus stacked bar charts for reconciliation progress. Reports page includes Parts Reconciliation and Labour Reconciliation options calling generate_*_reconciliation_report functions that return (summary_df, details_df) tuples with multi-sheet Excel export. Test coverage includes 8 parts persistence unit tests (mocked sessions) with 2 integration tests (temp SQLite), 15 labour matching tests covering scoring, database updates, efficiency calculations, and integration persistence checks. App.py registers labour_reconciliation page; config validates LABOUR_MATCHING_WEIGHTS sum to 100.

---

<details>
<summary>Issues (8)</summary>

1. **Labour entry date gap reduces match quality** — labour_entries table has no timestamp column, preventing date-based candidate filtering and date_proximity scoring (15 points reserved but unreachable). Max achievable score is 85/100, not 100. High-quality matches may fall into Medium confidence (70-89 range) instead of High (≥90). Consider adding created_at or entry_date column via migration, or document that labour matching confidence thresholds should be lowered (High ≥80, Medium ≥60) to account for missing temporal signal.

2. **Parts matching max score capped when part_name is NULL** — calculate_match_score awards 20 points for part_relevance via RapidFuzz comparison of part_name to work_type. When parts_issues.part_name is NULL, those 20 points are lost, reducing max score from 100 to 80. A perfect vehicle+date+technician match scores 80 and falls into Medium confidence (70-89) instead of High (≥90). The docstring notes this but the frontend doesn't warn users. Consider displaying "Limited confidence (part name unavailable)" badge in UI when part_name is NULL, or adjust scoring to redistribute the 20 points proportionally across other factors when part_name is missing.

3. **Labour candidate pool unbounded** — find_candidate_job_cards in labour_matching_engine.py filters only by technician_id. If a technician has 500 repair orders over 2 years, all 500 become candidates. This creates large candidate sets for every unlinked labour entry, slowing the matching loop and producing many low-relevance suggestions. Without date filtering, there's no temporal constraint to reduce the pool. Consider limiting candidates to most recent N repair orders (e.g., last 50 jobs per technician) or adding a heuristic filter on job status (open/recently closed only).

4. **Concurrent accept race not fully prevented** — update_parts_issue_link and update_labour_entry_link use `WHERE ... AND repair_order_id IS NULL` to prevent double-assignment. If rowcount=0, the methods return failure. However, the validation checks (job card exists, issue/entry exists and unlinked) run *before* the UPDATE, creating a TOCTOU window. Two users could pass validation simultaneously, then the second UPDATE gets rowcount=0 and fails—which is correct—but the error message says "may have been modified by another user" without explaining what to do next. The unlinked entry is already linked, so the user should be told to refresh and review remaining entries. Consider returning a specific error code or message variant for detected concurrent modification: "This entry was just linked by another user. Refresh the page to see updated results."

5. **Export function return inconsistency** — generate_labour_reconciliation_report has unreachable `return None` at line 263 after the except block already returns `(pd.DataFrame(), pd.DataFrame())`. This dead code suggests copy-paste error. Remove the orphaned `return None`.

6. **Config weight validation happens at module load** — config.py calls validate_config() at module load time. If LABOUR_MATCHING_WEIGHTS are manually edited to sum to 99 or 101, the validation raises ValueError during import, breaking every tool that imports backend.config. The try-except catches FileNotFoundError (database missing) but not ValueError. This means a config typo crashes the app at import time instead of startup. Consider moving validation into an explicit initialization function called by app.py, or catch ValueError in the module-level try-except and log a warning instead of crashing.

7. **Efficiency calculation duplicated** — labour efficiency formula (standard_hours / actual_hours * 100 with zero guard) appears in three places: technician_analysis.py get_technician_productivity(), dashboard_service.py get_kpi_summary(), and test_labour_matching.py test_labour_efficiency_calculation(). If the formula changes (e.g., invert to actual/standard for "speed factor" interpretation), all three need updates. Extract to backend/utils/calculations.py as calculate_labour_efficiency(standard, actual) -> float and import everywhere.

8. **Test mocks don't verify SQL text** — test_parts_persistence.py and test_labour_matching.py mock session.execute() to return fake results, but they don't verify that the UPDATE statement includes the critical `AND repair_order_id IS NULL` clause. If that clause were accidentally removed from the code, the tests would still pass because the mock doesn't inspect the SQL. Consider using a spy or assertion on execute call arguments to verify the SQL text contains the expected WHERE conditions, or use an in-memory SQLite database for all tests (integration-test pattern) to validate actual query behavior.

</details>

---

<details>
<summary>Details</summary>

## Parts reconciliation database persistence via UPDATE transaction

The parts matching engine already calculated confidence scores, but `save_match_decision` only wrote to a JSONL audit file. User clicks on Accept Match produced no database change, so unlinked counts never decreased.

The fix introduces `update_parts_issue_link(issue_id, job_card_id)` which opens a session, validates the job card exists and the issue is unlinked, executes `UPDATE parts_issues SET repair_order_id = ? WHERE issue_id = ? AND repair_order_id IS NULL`, checks rowcount, commits or rolls back, and returns `(success, message)`. The WHERE clause includes `repair_order_id IS NULL` to prevent overwriting an existing link if another user just accepted the same match (confirmed: **possible** race mitigation, though not a full lock).

`save_match_decision` now calls `update_parts_issue_link` when decision='accept' and only writes the audit entry *after* the database update succeeds. If the UPDATE fails, the audit file is not modified and the error message propagates to the frontend. This ensures audit and database stay consistent.

Frontend parts_reconciliation.py captures the return tuple and displays success/error messages via st.success/st.error, then calls st.rerun() to refresh the page and remove the now-linked issue from the display. The unlinked count drops immediately, closing the reconciliation loop.

Transaction rollback on exception is confirmed in the `except` block of `update_parts_issue_link`, and test_transaction_rollback_on_error verifies rollback is called when session.execute raises an exception.

Validation checks confirm job_card_id exists in repair_orders and issue_id exists in parts_issues before attempting the UPDATE. If validation fails, the method returns `(False, message)` without opening a transaction. If the UPDATE executes but rowcount=0 (concurrent modification or already linked), rollback is called and failure returned.

## Labour reconciliation workflow from candidate search to database update

Labour matching required a complete implementation: service, frontend, config, tests. `LabourMatchingEngine` mirrors the parts engine structure with these methods: `get_unlinked_labour_entries` (filters WHERE repair_order_id IS NULL), `find_candidate_job_cards` (filters by technician_id only—no date filtering because labour_entries has no timestamp column, confirmed in docstring), `calculate_match_score` (applies 5-factor weighted scoring), `classify_confidence`, `get_match_explanation`, `update_labour_entry_link` (transaction-based UPDATE), `save_match_decision`, `get_matching_summary`.

Scoring uses LABOUR_MATCHING_WEIGHTS from config: technician_match 25, operation_code_match 25, service_type_match 20, date_proximity 15, description_similarity 15. Date proximity is *reserved but unused* because labour_entries has no date field. The docstring in `calculate_match_score` documents this explicitly: "labour_entries table has no date/timestamp columns, so date_proximity scoring (15 points) cannot be applied. The 15 points are reserved in config but effectively unreachable, reducing max achievable score to 85/100." This is a **confirmed** architectural constraint.

Operation code matching uses fuzzy comparison via RapidFuzz `ratio()` because job cards don't have an operation_code column; the code compares labour operation_code against job card work_type. Full 25 points awarded if operation_code is substring of work_type, partial points if fuzzy score ≥70. Service type matching awards 20 points for exact match, 10 points for fuzzy similarity ≥70. Description similarity uses `token_set_ratio` on operation_description vs work_type.

Confidence thresholds are High ≥90, Medium ≥70, same as parts matching. However, since max achievable score is 85, High confidence is *unreachable* for labour matching under current schema. Every labour match will be Medium or Low. This is a **confirmed** gap but not a bug—config documents the weights sum to 100 for consistency.

Frontend labour_reconciliation.py displays KPI summary (unlinked count, candidate count, avg confidence, confidence breakdown), iterates unlinked entries, finds candidates, calculates scores, renders collapsible candidate cards with color-coded confidence badges, and provides Accept/Reject buttons with unique keys. Accept calls `save_match_decision(..., 'accept', ...)`, captures (success, message), displays st.success or st.error, and reruns. Reject writes audit only. The page structure matches parts_reconciliation.py exactly.

App.py imports labour_reconciliation and registers it in PAGES dict as "🔧 Labour Reconciliation", confirmed at line 13 and 19.

Config validates LABOUR_MATCHING_WEIGHTS sum to 100 in `validate_config()` at line 95. If weights don't sum to 100, ValueError is raised.

## Technician labour efficiency metrics with zero-division guard

Technician productivity now calculates actual_hours (sum of hours_worked), standard_hours (sum of standard_hours), and labour_efficiency_pct = (standard_hours / actual_hours * 100) with `.where(hours_worked > 0, 0)` to prevent division by zero. This matches the original requirement: labour efficiency as percentage, >100% means faster than standard, <100% means slower.

The calculation happens in `get_technician_productivity()` by joining labour_entries on technician_id=mechanic_id, grouping, aggregating, and merging into the technician stats DataFrame. If labour_entries is empty or has no technician_id column, the method fills actual_hours, standard_hours, labour_efficiency_pct with 0. If a technician has 0 actual_hours, efficiency is set to 0 rather than NaN or error.

Frontend technician_productivity.py renders four KPI cards (total jobs, total actual hours, total standard hours, avg efficiency), then two charts: grouped bar for actual vs standard hours using plotly barmode='group', and horizontal bar for efficiency percentage with continuous color scale RdYlGn. A dashed vertical line marks 100% (standard). The info box explains the formula and interpretation.

Zero-division safety is confirmed in test_zero_hours_efficiency_safe, which creates a DataFrame with actual_hours=0 and verifies efficiency calculation returns 0 without raising ZeroDivisionError.

## Dashboard KPIs for labour entries and reconciliation rates

Dashboard service adds four KPIs in `get_kpi_summary()`: total_labour_entries (len of all labour entries), unlinked_labour_entries (len where repair_order_id IS NULL), avg_labour_efficiency_pct (total standard / total actual × 100 with zero guard), parts_reconciliation_rate_pct ((total_parts - unlinked_parts) / total_parts × 100).

Dashboard frontend displays these in a second KPI row (four columns) below the existing job card KPIs, plus a "Reconciliation Progress" section with two side-by-side stacked bar charts: Parts Reconciliation Status (Linked vs Unlinked) and Labour Reconciliation Status (Linked vs Unlinked), using plotly with green/red color mapping.

The calculations are straightforward aggregations on existing data; no new database queries required. Labour efficiency uses the same formula as technician analysis (confirmed: duplicated logic, but both use zero guard).

## Reconciliation report generation with summary and details

Export_utils.py defines `generate_parts_reconciliation_report(unlinked_parts_df, matching_summary)` and `generate_labour_reconciliation_report(unlinked_labour_df, matching_summary)`. Both return `(summary_df, details_df)` tuples. Summary_df is a 6-row DataFrame with metrics (total unlinked, high/medium/low counts, avg confidence, total candidates). Details_df is the unlinked entries DataFrame with columns renamed for display.

Reports.py includes "Parts Reconciliation" and "Labour Reconciliation" report types in the radio selector. When selected, the page calls the matching engine's `get_unlinked_*` and `get_matching_summary`, passes to the report generator, displays both DataFrames, and provides CSV and multi-sheet Excel download buttons. Excel export uses `export_multiple_sheets` to create a workbook with Summary and Unlinked entries as separate sheets.

The generate functions handle empty DataFrames gracefully, returning empty DataFrames for details when no unlinked entries exist. Frontend shows "🎉 All ... are linked!" success message when details_df is empty.

## Test coverage for database updates and scoring algorithms

Test_parts_persistence.py has 8 unit tests mocking session.execute: accept_updates_database (verifies commit called), reject_does_not_update_database, duplicate_assignment_prevented (validates error when already linked), accept_nonexistent_job_card (validates job card exists), transaction_rollback_on_error (simulates exception, verifies rollback), accept_decision_calls_update (tests save_match_decision with accept), zero_rowcount_fails (concurrent modification detection). Two integration tests use temp SQLite databases to verify actual UPDATE persistence and concurrent modification prevention via real database constraints.

Test_labour_matching.py has 15 tests covering: technician_match_awards_25_points, technician_no_match_zero_points, service_type_exact_match, operation_code_match, description_similarity_fuzzy, confidence_classification (high/medium/low), accept_updates_labour_database (mocked session), reject_does_not_update_labour_database, zero_hours_efficiency_safe, labour_efficiency_calculation (formula correctness), get_match_explanation_format, get_unlinked_labour_entries (filters NULL), matching_summary_structure (validates return dict keys). Two integration tests mirror parts tests: accept_persists_to_real_database and concurrent_modification_prevented using temp SQLite.

All tests use mocking via unittest.mock or temp databases via tmp_path fixture. Tests verify success/failure return values, commit/rollback calls, error messages, and formula correctness. No tests directly verify the SQL text of UPDATE statements—mocks return controlled results regardless of SQL passed to execute.

</details>

---

## File map

<details>
<summary>Files changed</summary>

**Backend services:**
- `backend/services/matching_engine.py` — Added update_parts_issue_link with transaction and validation; modified save_match_decision to call UPDATE before audit
- `backend/services/labour_matching_engine.py` — New file: complete matching engine for labour entries with 5-factor weighted scoring, UPDATE transaction, audit trail
- `backend/services/technician_analysis.py` — Enhanced get_technician_productivity to calculate actual_hours, standard_hours, labour_efficiency_pct from labour_entries
- `backend/services/dashboard_service.py` — Added total_labour_entries, unlinked_labour_entries, avg_labour_efficiency_pct, parts_reconciliation_rate_pct to get_kpi_summary

**Frontend pages:**
- `frontend/pages/labour_reconciliation.py` — New file: displays unlinked labour entries, candidates, confidence scores, Accept/Reject workflow
- `frontend/pages/parts_reconciliation.py` — Modified Accept/Reject handlers to capture (success, message), display feedback via st.success/st.error, rerun on success
- `frontend/pages/technician_productivity.py` — Added labour efficiency KPIs, actual vs standard hours grouped bar chart, efficiency horizontal bar with color scale
- `frontend/pages/dashboard.py` — Added second KPI row for labour/reconciliation metrics, reconciliation progress stacked bar charts
- `frontend/pages/reports.py` — Added Parts Reconciliation and Labour Reconciliation report types with multi-sheet Excel export

**Config and utils:**
- `backend/config.py` — Added LABOUR_MATCHING_WEIGHTS and LABOUR_MATCHING_THRESHOLDS, validated weights sum to 100
- `backend/utils/export_utils.py` — Added generate_parts_reconciliation_report and generate_labour_reconciliation_report returning (summary_df, details_df)
- `app.py` — Imported labour_reconciliation, registered in PAGES dict

**Tests:**
- `backend/tests/test_parts_persistence.py` — New file: 8 unit tests (mocked) + 2 integration tests (temp SQLite) for parts UPDATE transaction
- `backend/tests/test_labour_matching.py` — New file: 15 unit tests + 2 integration tests for labour scoring, UPDATE, efficiency calculations

</details>
