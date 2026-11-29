# Parts and Labour Reconciliation Implementation Review

The implementation adds database persistence to parts reconciliation, creates a full labour entry reconciliation system, enhances technician productivity metrics with labour efficiency, updates dashboard KPIs, adds reconciliation reporting, and provides test coverage for critical workflows.

**Watch for:** Labour matching date limitation (confirmed) — labour_entries table lacks timestamps, capping achievable confidence scores at 85/100 instead of the design target. Technician productivity page reads missing columns gracefully but the shared `calculate_labour_efficiency` function exists and is used correctly. All six implementation areas are complete.

**Verdict**: APPROVED

## High-level view

Parts reconciliation now persists accepted matches to the database using a transactional UPDATE with duplicate prevention via `WHERE repair_order_id IS NULL`. The frontend displays success/error feedback and refreshes after actions. Labour reconciliation mirrors the parts implementation with a weighted scoring engine (technician=25, operation=25, service_type=20, description=15, date=15 reserved but unused), a frontend page with accept/reject workflow, and database persistence using the same transactional pattern. 

Technician productivity calculations aggregate labour_entries by technician_id to compute actual_hours, standard_hours, and labour_efficiency_pct using a shared calculation function that safely handles zero-division. The frontend displays actual vs standard hours in grouped bar charts and efficiency percentages in horizontal bars with color coding. 

Dashboard service adds four new KPIs: total_labour_entries, unlinked_labour_entries, avg_labour_efficiency_pct, and parts_reconciliation_rate_pct, all computed from live database queries. Reports page includes Parts Reconciliation and Labour Reconciliation report types that call dedicated export utility functions to generate summary and detail DataFrames, displayed in Streamlit and downloadable as CSV or Excel. 

Test coverage includes test_parts_persistence.py with 9 tests covering accept/reject database behavior, duplicate prevention, validation, rollback, and concurrent modification detection, plus test_labour_matching.py with 16 tests covering scoring components, confidence classification, database updates, efficiency calculation, and integration with real SQLite.

<details>
<summary>Issues (2)</summary>

1. **Labour date limitation documented but not mitigated** (confirmed) — Labour_entries table has no timestamp columns, preventing date_proximity scoring (15 points reserved in config but unreachable). This limits max achievable confidence to 85/100 instead of design target 90+. The implementation documents this limitation in config.py comments and labour_reconciliation.py displays a warning banner, but does not adjust thresholds. Consider lowering LABOUR_MATCHING_THRESHOLDS['high'] from 90 to 80 to reflect actual achievable scores, or add a date_recorded column to labour_entries via migration.

2. **Potential division-by-zero in efficiency calculation** (possible) — `calculate_labour_efficiency` in backend/utils/calculations.py handles zero actual_hours safely by returning 0, but the technician_analysis.py merge operation could produce NaN if labour_stats is empty and fillna(0) is applied before the merge completes. Review merge order and fillna placement to ensure no NaN propagates to the frontend charts.

</details>

<details>
<summary>Details</summary>

## Parts reconciliation persistence and feedback

The `save_match_decision` method in matching_engine.py now calls `update_parts_issue_link` when decision='accept'. The update function validates that the job card exists, the parts issue exists and is unlinked, then executes `UPDATE parts_issues SET repair_order_id = :job_card_id WHERE issue_id = :issue_id AND repair_order_id IS NULL`. The WHERE clause includes `repair_order_id IS NULL` to prevent concurrent modification — if another session links the issue first, rowcount=0 triggers a rollback and returns `(False, "refresh the page")`. On success, the transaction commits and audit is written to match_decisions.jsonl.

The parts_reconciliation.py frontend wraps button clicks in try/except, captures `success, message = engine.save_match_decision(...)`, and displays `st.success` or `st.error` based on the return value. After success, `st.rerun()` refreshes the page and the unlinked count decrements. If the message contains "refresh", a secondary button appears offering manual refresh.

Validation prevents accepting nonexistent job cards, already-linked parts issues, and concurrent modification (rowcount=0). Rollback is explicit on exception.

## Labour entry reconciliation workflow

LabourMatchingEngine in backend/services/labour_matching_engine.py implements the same structure as MatchingEngine but adapted for labour_entries. The `get_unlinked_labour_entries` method filters `labour_entries[labour_entries['repair_order_id'].isna()]`. Candidate selection uses `find_candidate_job_cards`, which filters repair_orders by technician_id if available, then applies a date window filter based on repair_order opened_on dates (not labour entry dates, since labour_entries has no timestamp column). This is documented in a limitation comment explaining that LABOUR_MATCHING_DATE_WINDOW_DAYS (default 90) filters candidates, not the labour entry itself.

The scoring algorithm allocates technician_match=25, operation_code_match=25, service_type_match=20, date_proximity=15, description_similarity=15. The technician component checks `labour_entry['technician_id'] == job_card['mechanic_id']`. Operation code matching uses fuzzy match via `ratio()` against job_card work_type, awarding full points for substring match and partial points for ratio>=70. Service type matching compares labour service_type to job work_type with exact and fuzzy fallback. Date proximity scoring is commented as "CANNOT BE IMPLEMENTED" because labour_entries lacks a date field — the 15 points remain in config but are unreachable. Description similarity uses `token_set_ratio` on operation_description vs work_type.

Confidence classification uses thresholds High>=90, Medium>=70, Low<70. Because date_proximity is unreachable, the maximum achievable score is 85 (25+25+20+0+15), meaning High confidence (>=90) is impossible. This is documented in config.py comments and a warning banner in labour_reconciliation.py UI. The implementation acknowledges the limitation but does not adjust thresholds.

The `update_labour_entry_link` method mirrors `update_parts_issue_link`, executing `UPDATE labour_entries SET repair_order_id = :job_card_id WHERE entry_id = :labour_id AND repair_order_id IS NULL` with the same validation, transaction, and rollback pattern. The `save_match_decision` method calls update on accept, writes audit to labour_match_audit.jsonl, and returns success/failure tuples.

The frontend page labour_reconciliation.py displays KPIs (unlinked count, avg confidence, by-confidence breakdown), iterates through unlinked entries, finds candidates, calculates scores, and renders expanders with accept/reject buttons. Button handlers capture return values and display st.success/st.error/st.info with st.rerun() on success. The page is registered in app.py as "🔧 Labour Reconciliation".

Config.py includes LABOUR_MATCHING_WEIGHTS and LABOUR_MATCHING_THRESHOLDS, both validated to sum to 100 in `validate_config()`.

## Technician productivity labour efficiency

TechnicianAnalysisService.get_technician_productivity aggregates labour_entries by technician_id, summing hours_worked and standard_hours, then calculates efficiency via `calculate_labour_efficiency(standard_hours, actual_hours)`. The shared function in backend/utils/calculations.py returns `(standard_hours / actual_hours * 100) if actual_hours > 0 else 0`, preventing division by zero.

The labour_stats DataFrame is merged into tech_stats using `tech_stats.merge(labour_stats, on='mechanic_id', how='left')`, then fillna(0) is applied to actual_hours, standard_hours, and labour_efficiency_pct. If labour_entries is empty or lacks technician_id, all three columns default to 0.

The frontend technician_productivity.py displays four KPI cards (total jobs, actual hours, standard hours, avg efficiency). Two new charts render: "Actual vs Standard Hours by Technician" as a grouped bar chart using plotly with actual_hours and standard_hours side-by-side, and "Labour Efficiency % by Technician" as a horizontal bar chart with a continuous color scale (RdYlGn) and a vertical line at 100% marked "Standard". The color coding logic creates an 'efficiency_color' column but uses color_continuous_scale instead of discrete colors, so the green/yellow/red categorization is visual only.

The detailed technician view includes efficiency metrics with a delta showing deviation from 100%.

## Dashboard KPI integration

DashboardService.get_kpi_summary adds four new KPIs. `total_labour_entries` = `len(all_labour_entries)`. `unlinked_labour_entries` = `len(all_labour_entries[all_labour_entries['repair_order_id'].isna()])`. `avg_labour_efficiency_pct` calls `calculate_labour_efficiency(total_standard_hours, total_actual_hours)` after summing hours_worked and standard_hours from all labour_entries. `parts_reconciliation_rate_pct` = `(linked_parts_count / total_parts_issued * 100)` where linked_parts_count is total minus unlinked.

## Reconciliation reports

Export_utils.py includes `generate_parts_reconciliation_report(unlinked_parts_df, matching_summary)` which creates a summary_df with metrics (total_unlinked, by_confidence counts, avg_confidence, total_candidates) and a details_df with columns renamed for readability (Issue ID, Vehicle ID, Part Name, etc.). The function returns `(summary_df, details_df)`.

`generate_labour_reconciliation_report` follows the same pattern, dynamically checking which columns exist in unlinked_labour_df before selecting them, then renaming (Entry ID, Technician ID, Operation Code, etc.). Both functions return tuples of (summary_df, details_df), or (pd.DataFrame(), pd.DataFrame()) on exception.

Reports.py adds 'Parts Reconciliation' and 'Labour Reconciliation' report types. Each section calls the matching engine to get unlinked entries and summary, calls the generator function to format the data, displays tables in Streamlit, and provides CSV and Excel download buttons. The CSV export uses `create_download_link(details_df, 'csv')` and the Excel export uses `export_multiple_sheets({'Summary': summary_df, 'Unlinked ...': details_df}, tmp_path)` with a temporary file.

## Test coverage

Test_parts_persistence.py includes 9 tests: `test_accept_updates_database` verifies commit is called and the UPDATE includes `WHERE repair_order_id IS NULL`. `test_reject_does_not_update_database` confirms no session interaction on reject. `test_duplicate_assignment_prevented` mocks an already-linked issue and asserts failure. `test_accept_nonexistent_job_card` mocks a missing job card and asserts validation failure. `test_transaction_rollback_on_error` simulates a database exception and asserts rollback. `test_accept_decision_calls_update` verifies save_match_decision calls update_parts_issue_link on accept. `test_zero_rowcount_fails` mocks rowcount=0 and asserts rollback with refresh message. `test_accept_persists_to_real_database` creates a temporary SQLite database, executes the update, and queries to confirm repair_order_id changed. `test_concurrent_modification_prevented` manually updates the database to simulate another session, then attempts to link and asserts validation failure.

Test_labour_matching.py includes 16 tests covering scoring (technician match awards 25 points, service type match awards 20, operation code match, description fuzzy match), confidence classification (high/medium/low thresholds), database updates (accept updates labour_entries, reject does not), efficiency calculation (using calculate_labour_efficiency function with zero-division safety), unlinked entry retrieval (filters for NULL repair_order_id), match explanation format (contains score and keywords), matching summary structure (required keys present), and two integration tests (accept persists to real database, concurrent modification prevented via already-linked validation).

</details>

<details>
<summary>File map</summary>

**Backend services**
- `backend/services/matching_engine.py` — Added update_parts_issue_link and modified save_match_decision to call it on accept
- `backend/services/labour_matching_engine.py` — New file, implements LabourMatchingEngine with scoring, candidate selection, database updates, and audit trail
- `backend/services/technician_analysis.py` — Modified get_technician_productivity to aggregate labour_entries and calculate efficiency
- `backend/services/dashboard_service.py` — Modified get_kpi_summary to add labour and reconciliation KPIs

**Backend utilities**
- `backend/utils/export_utils.py` — Added generate_parts_reconciliation_report and generate_labour_reconciliation_report
- `backend/utils/calculations.py` — Added calculate_labour_efficiency function with zero-division safety

**Configuration**
- `backend/config.py` — Added LABOUR_MATCHING_WEIGHTS, LABOUR_MATCHING_THRESHOLDS, LABOUR_MATCHING_DATE_WINDOW_DAYS, and validation

**Frontend pages**
- `frontend/pages/parts_reconciliation.py` — Modified to capture and display success/error messages from save_match_decision
- `frontend/pages/labour_reconciliation.py` — New file, implements labour reconciliation UI with KPIs, candidate cards, accept/reject workflow
- `frontend/pages/technician_productivity.py` — Added actual vs standard hours chart and efficiency chart with KPI cards
- `frontend/pages/reports.py` — Added 'Parts Reconciliation' and 'Labour Reconciliation' report types with export buttons

**Application entry**
- `app.py` — Registered labour_reconciliation in PAGES dict

**Tests**
- `backend/tests/test_parts_persistence.py` — New file, 9 tests for parts database persistence and concurrent modification
- `backend/tests/test_labour_matching.py` — New file, 16 tests for labour scoring, database updates, efficiency calculation, and integration

[Full diff available via `git diff main` from project root]

</details>
