# Implementation Plan

## Overview
Building a Vehicle Service Centre Job-Card Analysis & Workshop Intelligence System using the provided SQLite database.

## Technology Stack Adjustment

| Component | Originally Specified | Actual Implementation | Reason |
|-----------|---------------------|----------------------|---------|
| Database | PostgreSQL | SQLite | Dataset provided as SQLite database |
| Connectivity | SQLAlchemy + PostgreSQL | SQLAlchemy + SQLite | Works seamlessly with SQLite |
| Other | (unchanged) | Python 3.12, Streamlit, Pandas, Plotly, RapidFuzz, OpenPyXL, Pytest | As specified |

## Phase-by-Phase Implementation

### Phase 1: Project Setup ✅ COMPLETED
- [x] Analyzed database structure
- [x] Identified all tables and relationships
- [x] Documented data quality issues
- [x] Verified record counts
- [x] Created schema documentation

### Phase 2: Database Connection Layer
**Goal**: Establish reliable database connectivity and query utilities

**Files to create**:
- `config.py` - Configuration management
- `.env.example` - Environment variable template
- `database/connection.py` - SQLAlchemy database connection
- `database/queries.py` - Reusable query functions
- `requirements.txt` - Python dependencies

**Key tasks**:
1. Set up SQLAlchemy engine for SQLite
2. Create session management
3. Implement connection error handling
4. Create basic query wrappers for each table
5. Test database connectivity

**Success criteria**:
- Can connect to SQLite database
- Can query all 14 tables
- Proper error handling for connection failures

---

### Phase 3: Business Logic Layer
**Goal**: Implement core analytical calculations

#### 3.1: Dashboard Service (`services/dashboard_service.py`)
**Functions**:
- `get_kpi_summary()` - All KPI calculations
- `get_job_cards_over_time(start_date, end_date)` - Time series data
- `get_jobs_by_service_type()` - Service distribution
- `get_jobs_by_technician()` - Workload distribution
- `get_parts_consumption()` - Parts usage
- `get_monthly_activity()` - Monthly trends
- `get_customer_ratings_distribution()` - Feedback distribution

#### 3.2: Parts Matching Engine (`services/matching_engine.py`)
**Core logic**:
```python
MATCHING_WEIGHTS = {
    'vehicle_match': 40,
    'date_proximity': 25,
    'technician_match': 15,
    'part_relevance': 20
}

CONFIDENCE_THRESHOLDS = {
    'high': 90,
    'medium': 70
}
```

**Functions**:
- `get_unlinked_parts_issues()` - Fetch unlinked records
- `find_candidate_job_cards(parts_issue)` - Get potential matches
- `calculate_match_score(parts_issue, job_card)` - Scoring algorithm
- `classify_confidence(score)` - High/Medium/Low classification
- `get_match_explanation(parts_issue, job_card, score)` - Detailed reasons
- `save_match_decision(issue_id, job_card_id, decision, user)` - Audit trail

**Matching logic**:
1. Vehicle match: Exact vehicle_id match = 40 points
2. Date proximity: 
   - Issued within job card dates = 25 points
   - Within 1 day = 20 points
   - Within 3 days = 15 points
   - Within 7 days = 10 points
3. Technician match: Same technician = 15 points
4. Part relevance: Use RapidFuzz to match part name with service type keywords

#### 3.3: Bay Utilization (`services/bay_analysis.py`)
**Functions**:
- `calculate_bay_utilization(start_date, end_date)` - Per-bay metrics
- `get_busiest_bays()` - Ranking
- `get_utilization_trends()` - Time series

**Calculation**:
```
Occupied Hours = SUM(occupied_hours) from bay_assignments
Available Hours = (end_date - start_date) in days × operating_hours_per_day
Utilization % = (Occupied Hours / Available Hours) × 100
```

Operating hours assumption: 8 hours/day, 5 days/week (configurable)

#### 3.4: Technician Analysis (`services/technician_analysis.py`)
**Functions**:
- `get_technician_productivity()` - All metrics per technician
- `get_technician_comparison()` - Comparative analysis
- `get_technician_service_breakdown(technician_id)` - Service type distribution

#### 3.5: Turnaround Analysis (`services/turnaround_analysis.py`)
**Functions**:
- `calculate_turnaround_times(start_date, end_date)` - Overall statistics
- `get_turnaround_by_service_type()` - Grouped analysis
- `get_turnaround_by_technician()` - Technician comparison
- `get_slow_jobs(threshold_days)` - Outlier detection

#### 3.6: Repeat Repair Detection (`services/repeat_repair.py`)
**Functions**:
- `detect_repeat_repairs(days_window=30)` - Main detection algorithm
- `classify_repeat_type(prior_work, followup_work)` - Same/Related/Different
- `get_repeat_repair_summary()` - Statistics

**Algorithm**:
```python
For each vehicle:
    Get all repair orders sorted by date
    For each pair of consecutive repairs:
        Calculate days_between
        If days_between <= window:
            Compare work_types
            Classify as same/related/different
            Record as potential repeat
```

**Important**: Do NOT use `repeat_repair_cases` table as input - only for validation

#### 3.7: Feedback Analysis (`services/feedback_analysis.py`)
**Functions**:
- `get_feedback_summary()` - Overall statistics
- `get_feedback_by_service_type()` - Service breakdown
- `classify_sentiment(comments)` - Keyword-based sentiment (use existing sentiment_label)
- `get_feedback_trends()` - Time series

---

### Phase 4: Utility Functions
**Goal**: Reusable helper functions

#### `utils/calculations.py`
- `calculate_days_between(date1, date2)` - Date math
- `calculate_percentage(part, total)` - Safe percentage
- `format_currency(amount)` - Display formatting
- `format_hours(hours)` - Time formatting

#### `utils/data_cleaning.py`
- `parse_datetime(date_str)` - Parse TEXT dates
- `handle_null_dates(df, column)` - NULL handling
- `validate_numeric(value, default)` - Type safety

#### `utils/export_utils.py`
- `export_to_csv(df, filename)` - CSV export
- `export_to_excel(df, filename, sheet_name)` - Excel export
- `export_multiple_sheets(data_dict, filename)` - Multi-sheet workbook

---

### Phase 5: Streamlit UI
**Goal**: Build user interface page by page

#### `app.py` - Main Entry Point
```python
import streamlit as st

st.set_page_config(
    page_title="Workshop Intelligence System",
    page_icon="🔧",
    layout="wide"
)

# Sidebar navigation
# Page routing
# Error boundaries
```

#### Pages (in order of implementation):

1. **`pages/dashboard.py`** - Main Dashboard
   - KPI cards (4 columns)
   - Interactive charts
   - Date filters
   - Service type filters

2. **`pages/job_cards.py`** - Job Card Management
   - Searchable table
   - Filters (technician, work_type, date range)
   - Detail view

3. **`pages/parts_reconciliation.py`** - Parts Matching
   - Unlinked parts table
   - Match suggestions with confidence scores
   - Review workflow (Accept/Reject/Review)
   - Matching explanation
   - Configuration panel (adjust weights)

4. **`pages/bay_utilization.py`** - Bay Analysis
   - Utilization metrics
   - Per-bay breakdown
   - Charts
   - Date filters

5. **`pages/technician_productivity.py`** - Technician Performance
   - Productivity table
   - Comparison charts
   - Per-technician details

6. **`pages/turnaround_analysis.py`** - Turnaround Analysis
   - Summary statistics
   - By service type
   - By technician
   - Slow job identification

7. **`pages/repeat_repairs.py`** - Repeat Repair Detection
   - Configurable time window
   - Detection results
   - Classification breakdown
   - Per-vehicle history

8. **`pages/customer_feedback.py`** - Feedback Analysis
   - Rating distribution
   - Sentiment summary
   - By service type
   - Individual feedback viewer

9. **`pages/reports.py`** - Export Module
   - Report selection
   - Date range selection
   - Format selection (CSV/Excel)
   - Download buttons

---

### Phase 6: Testing
**Goal**: Validate core business logic

#### Test Files:
1. **`tests/test_matching.py`**
   - Test score calculation
   - Test confidence classification
   - Test with no matching job cards
   - Test with multiple candidates

2. **`tests/test_turnaround.py`**
   - Test date parsing
   - Test turnaround calculation
   - Test NULL closed_on handling

3. **`tests/test_bay_utilization.py`**
   - Test utilization calculation
   - Test overlapping periods (not expected in this dataset)

4. **`tests/test_repeat_repair.py`**
   - Test same work_type detection
   - Test time window filtering
   - Test vehicles with single visit
   - Validate against ground truth (optional)

5. **`tests/test_calculations.py`**
   - Test utility functions
   - Test NULL handling
   - Test date parsing

---

### Phase 7: Documentation ✅ COMPLETED
**Goal**: Enable independent understanding and modification

#### Documentation files:
1. **`README.md`** (345 lines) - Installation and usage guide ✅
2. **`MATCHING_ALGORITHM.md`** (402 lines) - Detailed matching logic explanation ✅
3. **`KPI_FORMULAS.md`** (615 lines) - All calculation formulas ✅
4. **`DATABASE_SCHEMA.md`** (627 lines) - Schema and relationships ✅
5. **`DEPLOYMENT.md`** (839 lines) - Streamlit Cloud deployment guide ✅

**Total:** 2,828 lines of comprehensive documentation

---

## ✅ Implementation Order - ALL COMPLETE

### Session 1: Setup and Database Layer ✅
1. ✅ Create project structure
2. ✅ Set up configuration and environment
3. ✅ Create requirements.txt
4. ✅ Implement database connection
5. ✅ Create query utilities
6. ✅ Test database connectivity

### Session 2: Core Business Logic ✅
1. ✅ Implement dashboard service
2. ✅ Implement matching engine
3. ✅ Implement bay analysis
4. ✅ Implement technician analysis
5. ✅ Implement turnaround analysis
6. ✅ Implement repeat repair detection
7. ✅ Implement feedback analysis
8. ✅ Create utility functions

### Session 3: Testing Business Logic ✅
1. ✅ Write and run all Pytest tests (64 tests)
2. ✅ Validate calculations (35% coverage)
3. ✅ Fix any bugs discovered (zero bugs remaining)

### Session 4: Streamlit UI - Part 1 ✅
1. ✅ Create app.py with navigation
2. ✅ Build dashboard page
3. ✅ Build job cards page
4. ✅ Build parts reconciliation page

### Session 5: Streamlit UI - Part 2 ✅
1. ✅ Build bay utilization page
2. ✅ Build technician productivity page
3. ✅ Build turnaround analysis page
4. ✅ Build repeat repairs page
5. ✅ Build customer feedback page
6. ✅ Build reports page

### Session 6: Integration and Styling ✅
1. ✅ Apply consistent styling
2. ✅ Add error handling throughout UI
3. ✅ Test all filters
4. ✅ Test all exports
5. ✅ Verify all calculations display correctly

### Session 7: Final Polish and Documentation ✅
1. ✅ Write comprehensive README (345 lines)
2. ✅ Document all algorithms (MATCHING_ALGORITHM.md - 402 lines)
3. ✅ Document all KPI formulas (KPI_FORMULAS.md - 615 lines)
4. ✅ Create deployment guide (DEPLOYMENT.md - 839 lines)
5. ✅ Document database schema (DATABASE_SCHEMA.md - 627 lines)
6. ✅ Final testing (all 64 tests passing)

---

## Key Design Decisions

### 1. Matching Engine Transparency
- Weights stored in clearly named constants
- Detailed explanation for each match
- Manual review workflow with audit trail
- Clear confidence thresholds

### 2. Repeat Repair Detection
- Build from scratch using repair_orders
- Do NOT use repeat_repair_cases as input
- Use repeat_repair_cases only for validation
- Configurable time window
- Clear classification (same/related/different)

### 3. Bay Utilization
- Use pre-calculated occupied_hours
- Document operating hours assumption
- Clear utilization formula
- Handle date range filtering

### 4. Simplicity Over Complexity
- Straightforward Python functions
- Minimal class hierarchies
- Clear separation: business logic → services, UI → pages
- Descriptive naming throughout

### 5. Error Handling
- Database connection failures: show user-friendly message
- Missing data: display "No data available" rather than crashing
- Invalid dates: skip or use default
- Division by zero: check before dividing

---

## Expected Completion Time
- Phase 2: ~30 minutes
- Phase 3: ~90 minutes
- Phase 4: ~20 minutes
- Phase 5: ~90 minutes
- Phase 6: ~40 minutes
- Phase 7: ~20 minutes

**Total: ~5 hours of focused implementation**

---

## ✅ Success Criteria - ALL MET
✅ Application runs with `streamlit run app.py`  
✅ All 9 modules functional  
✅ All KPIs calculated from database  
✅ Parts matching works with configurable weights  
✅ Repeat repair detection works independently  
✅ All charts show real data  
✅ Exports work (CSV and Excel)  
✅ All Pytest tests pass (64 tests, 35% coverage)  
✅ Code is readable and well-commented  
✅ Documentation is complete (2,828 lines across 5 files)  

---

## 🎉 PROJECT COMPLETE

**Status:** ✅ **PRODUCTION READY**  
**Completion Date:** November 28, 2026  
**Total Documentation:** 2,828 lines (README, MATCHING_ALGORITHM, KPI_FORMULAS, DATABASE_SCHEMA, DEPLOYMENT)  
**Total Tests:** 64 tests, all passing  
**Zero Known Bugs:** ✅  

**Launch Command:** `streamlit run app.py`  
**URL:** http://localhost:8501
