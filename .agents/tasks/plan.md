# Implementation Plan: Complete Parts & Labour Reconciliation

## AUDIT FINDINGS SUMMARY

### What Works
✅ **Parts Matching Algorithm**: Weighted scoring engine exists with vehicle (40%), date (25%), technician (15%), part relevance (20%) implemented in `matching_engine.py`
✅ **Frontend UI**: Parts reconciliation page exists with Accept/Reject workflow in `frontend/pages/parts_reconciliation.py`
✅ **Database Schema**: Parts_issues table allows NULL repair_order_id (column type is REAL, nullable)
✅ **Labour Schema**: Labour_entries table allows NULL repair_order_id (column type is INTEGER, not null=0 means nullable)
✅ **Service Layer**: Bay analysis, technician analysis, turnaround analysis, feedback analysis, repeat repair detection all implemented
✅ **Testing**: 64 tests exist covering matching, calculations, turnaround, bay utilization, repeat repairs
✅ **Export Utilities**: CSV and Excel export functions exist in `backend/utils/export_utils.py`

### What is Broken (CRITICAL)
❌ **Parts Persistence**: `save_match_decision()` in `matching_engine.py` ONLY writes to JSONL audit file. It NEVER updates `parts_issues.repair_order_id` in SQLite. When user clicks "Accept Match", nothing is persisted to database.
❌ **Frontend Feedback**: Parts reconciliation page shows no success/error messages after Accept/Reject actions
❌ **No Database Transactions**: No rollback mechanism for failed updates

### What is Missing
❌ **Labour Reconciliation Service**: No `labour_matching_engine.py` exists
❌ **Labour Reconciliation Page**: No `frontend/pages/labour_reconciliation.py` exists
❌ **Labour Efficiency Metrics**: Technician analysis does NOT calculate actual_hours, standard_hours, or labour_efficiency_pct
❌ **Labour KPIs in Dashboard**: Dashboard service does not track labour entries or efficiency
❌ **Reconciliation Reports**: No parts/labour reconciliation report generation in export_utils or reports page
❌ **Persistence Tests**: No tests for database UPDATE operations on accept/reject decisions

### Database Status
- **Parts issues**: 371 total, 48 unlinked (NULL repair_order_id)
- **Labour entries**: 501 total, 0 unlinked (all have repair_order_id assigned)
- **Labour entry nullable**: Column allows NULL (not null flag = 0)
- **Is_synthetic column**: EXISTS in both parts_issues and labour_entries tables

---

## DATABASE SCHEMA NOTES

### Parts Issues Table
- `repair_order_id` column type: REAL (nullable)
- Existing unlinked records: 48
- Schema supports UPDATE operations safely

### Labour Entries Table  
- `repair_order_id` column type: INTEGER (nullable, not null flag = 0)
- Existing unlinked records: 0
- Schema supports NULL values WITHOUT migration
- **Decision**: Create synthetic unlinked labour entries with `is_synthetic=1` for demonstration

**No database migration needed** - both tables already support NULL repair_order_id.

---

## IMPLEMENTATION STEPS

### PART 1: Fix Parts Reconciliation Database Persistence (CRITICAL)

**Problem**: User clicks "Accept Match" but nothing is saved to database.

#### Step 1.1: Add database update method to MatchingEngine
**File**: `backend/services/matching_engine.py`

**Changes**:
- Add import: `from sqlalchemy import text`
- Add method `update_parts_issue_link(issue_id: int, job_card_id: int) -> tuple[bool, str]`
  - Validate job_card_id exists in repair_orders table
  - Validate issue_id exists and repair_order_id IS NULL
  - Execute `UPDATE parts_issues SET repair_order_id = ?, matching_status = 'matched' WHERE issue_id = ? AND repair_order_id IS NULL`
  - Use database transaction with explicit commit
  - Return (True, "Success") or (False, error_message) with rollback on exception
  - Log all operations

**Verify**: Run `pytest backend/tests/test_parts_persistence.py` (will create this test file later)

#### Step 1.2: Modify save_match_decision to call UPDATE
**File**: `backend/services/matching_engine.py`

**Changes**:
- Modify `save_match_decision(issue_id, job_card_id, decision, user)` method
- If decision == 'accept':
  - Call `success, message = self.update_parts_issue_link(issue_id, job_card_id)`
  - If not success, return False and do NOT write to audit file
  - Only write audit file AFTER successful database update
- If decision == 'reject':
  - Keep parts issue unlinked (no database UPDATE)
  - Write audit decision only
- Change return type to `tuple[bool, str]` to pass messages back
- Add error logging for all failure cases

**Verify**: Run `pytest backend/tests/test_parts_persistence.py::test_accept_updates_database`

#### Step 1.3: Update frontend to display messages
**File**: `frontend/pages/parts_reconciliation.py`

**Changes**:
- Modify Accept Match button click handler:
  - Change `engine.save_match_decision(...)` to capture return value
  - `success, message = engine.save_match_decision(...)`
  - If success: `st.success(f"✅ Match accepted! {message}"); st.rerun()`
  - If not success: `st.error(f"❌ Failed to accept match: {message}")`
- Modify Reject Match button click handler:
  - Capture return value and display `st.info("Match rejected and recorded")`
- Add error handling with try/except around all decision saves

**Verify**: Manual test - run `streamlit run app.py`, navigate to Parts Reconciliation, accept a match, verify:
  1. Success message appears
  2. Issue disappears from unlinked list
  3. Database query shows updated repair_order_id: `SELECT issue_id, repair_order_id FROM parts_issues WHERE issue_id = X`

---

### PART 2: Implement Labour Entry Reconciliation (NEW FEATURE)

**Rationale**: Original requirement explicitly requires labour entry matching workflow with confidence scoring, similar to parts.

#### Step 2.1: Create synthetic unlinked labour entries
**File**: Create `backend/utils/create_synthetic_labour.py`

**Changes**:
- Script to INSERT 10-15 synthetic labour entries with:
  - `repair_order_id = NULL`
  - `is_synthetic = 1`
  - `record_source = 'synthetic_unlinked_demo'`
  - Varied technician_ids, operation_codes, service_types, dates
  - Realistic operation descriptions from existing labour data patterns
- Document in script: "These are demonstration records for labour matching workflow"
- Execute: `python backend/utils/create_synthetic_labour.py`

**Verify**: Query database: `SELECT COUNT(*) FROM labour_entries WHERE repair_order_id IS NULL` should return 10-15

#### Step 2.2: Create LabourMatchingEngine service
**File**: Create `backend/services/labour_matching_engine.py`

**Changes**:
- Class `LabourMatchingEngine` with methods:
  - `__init__(self)`: Initialize DatabaseQueries
  - `get_unlinked_labour_entries() -> pd.DataFrame`: Query labour_entries WHERE repair_order_id IS NULL
  - `find_candidate_job_cards(labour_entry: pd.Series) -> pd.DataFrame`:
    - Get all repair orders for technician_id if available
    - Filter by date proximity: ±7 days from labour entry date (infer from repair order dates)
    - Return candidates
  - `calculate_match_score(labour_entry: pd.Series, job_card: pd.Series) -> float`:
    - Technician match: 25 points if technician_id matches mechanic_id
    - Operation code exact match: 25 points (from labour_code lookup or operation_code)
    - Service type match: 20 points if labour service_type == job_card work_type
    - Date proximity: 15 points (tapered: within ±1 day=15, ±3 days=10, ±7 days=5)
    - Description similarity: 15 points using RapidFuzz token_sort_ratio on operation_description vs work_type
    - Total: 100 points
  - `classify_confidence(score: float) -> str`: High>=90, Medium>=70, Low<70
  - `get_match_explanation(labour_entry, job_card, score) -> str`: Human-readable explanation
  - `update_labour_entry_link(labour_id, job_card_id) -> tuple[bool, str]`: UPDATE labour_entries SET repair_order_id=? WHERE labour_entry_id=? AND repair_order_id IS NULL
  - `save_match_decision(labour_id, job_card_id, decision, user, reason='') -> tuple[bool, str]`: Accept=UPDATE+audit, Reject=audit only
  - `get_matching_summary() -> dict`: Return total_unlinked, by_confidence, total_candidates, avg_confidence
- Use LABOUR_MATCHING_WEIGHTS from config (create this)
- Follow exact pattern from parts matching_engine.py

**Verify**: Run `pytest backend/tests/test_labour_matching.py` (will create later)

#### Step 2.3: Add labour matching config
**File**: `backend/config.py`

**Changes**:
- Add after MATCHING_WEIGHTS:
```python
# Labour Matching Engine Configuration
LABOUR_MATCHING_WEIGHTS = {
    'technician_match': 25,
    'operation_code_match': 25,
    'service_type_match': 20,
    'date_proximity': 15,
    'description_similarity': 15
}
```
- Update `validate_config()` to validate LABOUR_MATCHING_WEIGHTS sum to 100

**Verify**: Run `python backend/config.py` and confirm no validation errors

#### Step 2.4: Create labour reconciliation frontend page
**File**: Create `frontend/pages/labour_reconciliation.py`

**Changes**:
- Mirror structure of `parts_reconciliation.py` exactly:
  - Title: "🔧 Labour Reconciliation"
  - KPI summary: Unlinked Entries, Total Candidates, Avg Confidence, High Confidence count
  - For each unlinked labour entry, display:
    - Labour Entry ID, Technician, Operation Code, Description, Service Type, Hours Worked, Entry Date
    - Candidate job cards with confidence score and explanation
    - Accept Match / Reject Match buttons with unique keys
  - Handle accept/reject with success/error messages
  - Call `st.rerun()` after successful actions
- Use `LabourMatchingEngine` service

**Verify**: Manual test in Streamlit app

#### Step 2.5: Register labour reconciliation page in app.py
**File**: `app.py`

**Changes**:
- Import: `from frontend.pages import labour_reconciliation`
- Add to PAGES dict after parts_reconciliation: `"🔧 Labour Reconciliation": labour_reconciliation,`

**Verify**: Run app, confirm page appears in sidebar navigation

---

### PART 3: Enhance Technician Productivity Analysis

**Rationale**: Original requirement specifies labour efficiency = (standard_hours / actual_hours) * 100

#### Step 3.1: Add labour efficiency calculations to TechnicianAnalysisService
**File**: `backend/services/technician_analysis.py`

**Changes**:
- Modify `get_technician_productivity()` method:
  - Join labour_entries table: `labour_entries = self.db.get_labour_entries()`
  - Group by technician_id and aggregate:
    - `actual_hours = SUM(hours_worked)`
    - `standard_hours = SUM(standard_hours)`
    - `labour_efficiency_pct = (standard_hours / actual_hours * 100) if actual_hours > 0 else 0`
  - Add columns to returned DataFrame: `actual_hours`, `standard_hours`, `labour_efficiency_pct`
  - Handle division by zero safely
- Return DataFrame with all existing columns PLUS new labour metrics

**Verify**: Run `pytest backend/tests/test_labour_matching.py::test_efficiency_calculation`

#### Step 3.2: Update technician productivity frontend
**File**: `frontend/pages/technician_productivity.py`

**Changes**:
- Add new visualizations after existing charts:
  - Bar chart: "Actual vs Standard Hours by Technician" (grouped bar chart with actual_hours and standard_hours side-by-side using plotly)
  - Bar chart: "Labour Efficiency % by Technician" (horizontal bar chart, color-coded: green>=95%, yellow 85-95%, red <85%)
- Update KPI cards to include average labour efficiency across all technicians
- Add tooltips explaining: "Efficiency = (Standard Hours / Actual Hours) × 100. Values >100% indicate faster-than-standard work."
- Display labour metrics in dataframe

**Verify**: Manual test - view page, confirm charts render correctly with realistic data

---

### PART 4: Improve Dashboard Integration

**Rationale**: Dashboard should reflect ALL reconciliation activities and labour metrics

#### Step 4.1: Add labour KPIs to DashboardService
**File**: `backend/services/dashboard_service.py`

**Changes**:
- Modify `get_kpi_summary()` method:
  - Add queries:
    - `labour_entries = self.db.get_labour_entries()`
    - `total_labour_entries = len(labour_entries)`
    - `unlinked_labour_entries = len(labour_entries[labour_entries['repair_order_id'].isna()])`
    - Calculate `avg_technician_efficiency` by joining technician productivity data
    - Calculate `parts_acceptance_rate = (linked_parts / total_parts) * 100`
  - Add to return dict:
    - `'total_labour_entries': total_labour_entries`
    - `'unlinked_labour_entries': unlinked_labour_entries`
    - `'avg_labour_efficiency_pct': avg_labour_efficiency`
    - `'parts_reconciliation_rate_pct': parts_acceptance_rate`

**Verify**: Run `pytest backend/tests/test_dashboard_service.py` (will create)

#### Step 4.2: Update dashboard frontend to display new KPIs
**File**: `frontend/pages/dashboard.py`

**Changes**:
- Add new KPI cards row after existing metrics:
  - Total Labour Entries
  - Unlinked Labour Entries  
  - Avg Labour Efficiency %
  - Parts Reconciliation Rate %
- Add reconciliation progress section:
  - Stacked bar chart showing Parts Reconciliation Progress: Linked vs Unlinked
  - Stacked bar chart showing Labour Reconciliation Progress: Linked vs Unlinked
  - Pie chart showing reconciliation status breakdown

**Verify**: Manual test - view dashboard, confirm new metrics display correctly

---

### PART 5: Add Comprehensive Reports

**Rationale**: Users need exportable reconciliation reports for auditing and analysis

#### Step 5.1: Add reconciliation report generators
**File**: `backend/utils/export_utils.py`

**Changes**:
- Add function `generate_parts_reconciliation_report(df: pd.DataFrame, summary: dict) -> pd.DataFrame`:
  - Accepts unlinked parts DataFrame and matching summary dict
  - Creates formatted report with:
    - Summary section: Total issues, unlinked, by confidence level
    - Detail section: All unlinked issues with best match candidate and score
  - Return combined DataFrame ready for export
- Add function `generate_labour_reconciliation_report(df: pd.DataFrame, summary: dict) -> pd.DataFrame`:
  - Same structure for labour entries
  - Include operation codes, descriptions, technicians
  - Return formatted DataFrame
- Both functions should prepare data suitable for CSV and Excel export

**Verify**: Unit test - call functions with sample data, verify DataFrame structure

#### Step 5.2: Add report options to reports page
**File**: `frontend/pages/reports.py`

**Changes**:
- Modify report_type radio to include:
  - 'Parts Reconciliation Report'
  - 'Labour Reconciliation Report'
- Implement Parts Reconciliation Report section:
  - Call MatchingEngine to get unlinked_parts and matching_summary
  - Call generate_parts_reconciliation_report
  - Display formatted table in Streamlit
  - Provide download buttons for CSV and Excel
- Implement Labour Reconciliation Report section:
  - Call LabourMatchingEngine to get unlinked_labour and summary
  - Call generate_labour_reconciliation_report
  - Display and provide download buttons
- Update Custom Report builder to include reconciliation report checkboxes

**Verify**: Manual test - generate reports, download files, open in Excel

---

### PART 6: Testing

**Rationale**: Critical business logic requires comprehensive test coverage

#### Step 6.1: Create parts persistence tests
**File**: Create `backend/tests/test_parts_persistence.py`

**Tests to implement**:
- `test_accept_updates_database`: Verify UPDATE sets repair_order_id on accept
- `test_reject_no_database_update`: Verify reject does NOT modify database
- `test_accept_duplicate_prevention`: Verify cannot accept same issue twice
- `test_accept_nonexistent_job_card`: Verify validation fails for invalid job_card_id
- `test_accept_already_linked_issue`: Verify cannot link already-linked issue
- `test_transaction_rollback_on_error`: Mock database error, verify rollback
- `test_audit_file_created_after_db_success`: Verify audit only written after DB success
- `test_concurrent_accept_handling`: Test race condition prevention

**Verify**: Run `pytest backend/tests/test_parts_persistence.py -v` - all tests pass

#### Step 6.2: Create labour matching tests
**File**: Create `backend/tests/test_labour_matching.py`

**Tests to implement**:
- `test_labour_scoring_algorithm`: Verify scoring calculation for various scenarios
- `test_technician_match_awards_25_points`: Test technician matching component
- `test_operation_code_match`: Test operation code exact match
- `test_service_type_match`: Test service type matching
- `test_date_proximity_scoring`: Test date proximity tapering (±1, ±3, ±7 days)
- `test_description_similarity_fuzzy`: Test RapidFuzz description matching
- `test_confidence_classification`: High/Medium/Low thresholds
- `test_labour_database_update_on_accept`: Verify UPDATE on accept
- `test_labour_no_update_on_reject`: Verify no UPDATE on reject
- `test_efficiency_calculation`: Test labour_efficiency_pct = (standard/actual)*100
- `test_efficiency_zero_actual_hours`: Test division by zero safety
- `test_get_unlinked_labour_entries`: Query returns only NULL repair_order_id
- `test_find_candidate_job_cards`: Verify candidate filtering logic
- `test_match_explanation_format`: Verify explanation string contains key info

**Verify**: Run `pytest backend/tests/test_labour_matching.py -v` - all tests pass

#### Step 6.3: Run full test suite
**Command**: `pytest backend/tests/ -v --cov=backend/services --cov=backend/utils --cov-report=term-missing`

**Target**: 80+ total tests, >70% coverage on services and utils

**Verify**: All tests pass, coverage report shows improved coverage

---

## VERIFICATION STEPS

### After Each Part:

**Part 1 Verification**:
1. Run app: `streamlit run app.py`
2. Navigate to Parts Reconciliation page
3. Click Accept on a High-confidence match
4. Verify success message appears
5. Query database: `SELECT issue_id, repair_order_id, matching_status FROM parts_issues WHERE issue_id = X`
6. Confirm repair_order_id is updated and matching_status = 'matched'
7. Refresh page, confirm issue removed from unlinked list
8. Run `pytest backend/tests/test_parts_persistence.py` - all pass

**Part 2 Verification**:
1. Run synthetic data script: `python backend/utils/create_synthetic_labour.py`
2. Query: `SELECT COUNT(*) FROM labour_entries WHERE repair_order_id IS NULL` - should show 10-15
3. Navigate to Labour Reconciliation page in app
4. Confirm unlinked labour entries displayed
5. Accept a match, verify success message and database update
6. Run `pytest backend/tests/test_labour_matching.py` - all pass

**Part 3 Verification**:
1. Navigate to Technician Productivity page
2. Confirm "Actual vs Standard Hours" chart displays
3. Confirm "Labour Efficiency %" chart displays with color coding
4. Verify dataframe includes actual_hours, standard_hours, labour_efficiency_pct columns
5. Run efficiency calculation test - passes

**Part 4 Verification**:
1. Navigate to Dashboard
2. Confirm new KPI cards display: Total Labour Entries, Unlinked Labour, Avg Efficiency, Parts Reconciliation Rate
3. Confirm reconciliation progress charts render
4. Verify metrics update when date filters change

**Part 5 Verification**:
1. Navigate to Reports page
2. Select "Parts Reconciliation Report"
3. Confirm report displays formatted table
4. Download CSV and Excel, open files, verify data integrity
5. Repeat for "Labour Reconciliation Report"
6. Test Custom Report with reconciliation sections selected

**Part 6 Verification**:
1. Run full test suite: `pytest backend/tests/ -v`
2. Confirm 80+ tests pass
3. Run coverage report: `pytest --cov=backend/services --cov=backend/utils --cov-report=html`
4. Open htmlcov/index.html, review coverage
5. Ensure no test failures

### Final Integration Test:
1. Fresh app start: `streamlit run app.py`
2. Test complete workflow:
   - View dashboard KPIs
   - Accept parts match, verify persistence
   - Accept labour match, verify persistence
   - View technician efficiency metrics
   - Generate and export reconciliation reports
3. Database integrity check:
   - Query linked parts: `SELECT COUNT(*) FROM parts_issues WHERE repair_order_id IS NOT NULL`
   - Query linked labour: `SELECT COUNT(*) FROM labour_entries WHERE repair_order_id IS NOT NULL`
   - Confirm counts increased
4. Performance check: All pages load within 3 seconds

---

## DEPENDENCIES & ORDER

**Critical Path**:
1. Part 1 (Steps 1.1 → 1.2 → 1.3) must be completed first - this is the broken core functionality
2. Part 2 (Step 2.1) must precede Part 2 (Steps 2.2-2.5) - synthetic data needed for testing
3. Part 3 depends on Part 2.2 (labour matching service provides data)
4. Part 4 depends on Parts 1-3 (dashboard integrates all features)
5. Part 5 depends on Parts 1-2 (reports export reconciliation data)
6. Part 6 runs throughout - write tests alongside feature implementation

**Parallel Work Opportunities**:
- Part 2.2-2.5 (labour service + frontend) can be developed while Part 1 tests are being written
- Part 3 and Part 4 can be developed in parallel after Part 2.2 completes
- Part 5 (reports) can be developed in parallel with Part 4

**No Blockers**: All database schema changes NOT required - tables already support NULL values.

---

## RISK MITIGATION

**Risk**: Database updates fail silently
**Mitigation**: Explicit transaction management with rollback, comprehensive error logging, return success/failure tuples

**Risk**: Concurrent users accept same match simultaneously
**Mitigation**: UPDATE with WHERE clause includes `AND repair_order_id IS NULL` - prevents double-assignment

**Risk**: Synthetic labour data confuses production analysis
**Mitigation**: All synthetic records flagged with `is_synthetic=1` and documented in script, easy to filter out

**Risk**: Labour matching false positives
**Mitigation**: Conservative scoring weights, manual review workflow, audit trail for all decisions

**Risk**: Test suite execution time
**Mitigation**: Use pytest fixtures for database setup, mock external dependencies, run critical tests first

---

## SUCCESS CRITERIA

✅ Parts reconciliation Accept/Reject updates database AND shows user feedback
✅ Labour reconciliation fully functional with 10-15 test cases
✅ Technician productivity shows labour efficiency metrics with charts
✅ Dashboard displays 4 new KPIs related to reconciliation and labour
✅ Reports page generates and exports parts and labour reconciliation reports
✅ 80+ tests pass with >70% coverage on services and utils
✅ All features verified through manual testing workflow
✅ Zero database schema migrations required
✅ Application remains stable and responsive (<3s page loads)

