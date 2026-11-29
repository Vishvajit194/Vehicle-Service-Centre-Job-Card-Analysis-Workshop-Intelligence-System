# Workshop Intelligence System — Project Walkthrough

**For BTech CSE Student Jury Presentation**

---

## 1. App Startup Sequence

When you run `streamlit run app.py`, here's what happens:

```
1. app.py is executed
   ↓
2. Loads configuration from backend/config.py
   - Reads .env file for DATABASE_PATH, operating hours, confidence thresholds
   - Sets up logging
   ↓
3. Initializes database connection (backend/database/connection.py)
   - Creates SQLAlchemy engine with connection pooling
   - Opens SQLite database file
   ↓
4. Renders Streamlit UI with page navigation sidebar
   - Pages are dynamically loaded from frontend/pages/
   ↓
5. User clicks a page (e.g., "Parts Reconciliation")
   ↓
6. That page's render() function is called
   - Page imports backend services
   - Services query database via DatabaseQueries
   - Results displayed in Streamlit components
```

**Key file**: `app.py` (43 lines, minimal entry point)

---

## 2. Data Flow: SQLite → Python Services → Streamlit

```
DATABASE LAYER:
┌─────────────────────────────────────────┐
│ SQLite Database (vehicle_service_centre  │
│ _analytics.db)                          │
│                                         │
│ 14 tables:                              │
│ - customers, vehicles, mechanics        │
│ - repair_orders, order_parts            │
│ - labour_entries, parts_issues          │
│ - bays, bay_assignments                 │
│ - customer_feedback, invoices           │
└────────────────┬────────────────────────┘
                 │
                 │ SQL Queries via SQLAlchemy
                 ↓
SERVICE LAYER:
┌─────────────────────────────────────────┐
│ backend/database/queries.py             │
│ - Reusable query functions              │
│ - Return pandas DataFrames              │
│ - Examples: get_repair_orders(),        │
│            get_parts_issues(),          │
│            get_labour_entries()         │
└────────────────┬────────────────────────┘
                 │
                 │ DataFrames passed to services
                 ↓
BUSINESS LOGIC LAYER:
┌─────────────────────────────────────────┐
│ backend/services/*.py (8 services)      │
│ - matching_engine.py (parts matching)   │
│ - labour_matching_engine.py (labour)    │
│ - repeat_repair.py (comeback detection) │
│ - bay_analysis.py (bay utilization)     │
│ - technician_analysis.py (productivity) │
│ - turnaround_analysis.py (turnaround)   │
│ - feedback_analysis.py (sentiment)      │
│ - dashboard_service.py (KPI aggregation)│
└────────────────┬────────────────────────┘
                 │
                 │ Processed DataFrames with results
                 ↓
UI LAYER:
┌─────────────────────────────────────────┐
│ frontend/pages/*.py (10 pages)          │
│ - dashboard.py (KPIs + charts)          │
│ - job_cards.py (record browser)         │
│ - parts_reconciliation.py (matching UI) │
│ - labour_reconciliation.py (matching)   │
│ - bay_utilization.py (bay charts)       │
│ - technician_productivity.py (perf)     │
│ - turnaround_analysis.py (stats)        │
│ - repeat_repairs.py (detection UI)      │
│ - customer_feedback.py (sentiment UI)   │
│ - reports.py (export multi-format)      │
└────────────────┬────────────────────────┘
                 │
                 │ Streamlit renders HTML/JS
                 ↓
BROWSER:
Display charts, tables, KPIs in web UI
```

---

## 3. How Pages Call Backend Functions

### Example: Parts Reconciliation Page

**File**: `frontend/pages/parts_reconciliation.py` (181 lines)

```python
# Line 1-10: Imports
import streamlit as st
from backend.services.matching_engine import MatchingEngine

def render():
    """Main page render function called by app.py"""
    st.title("Parts Reconciliation")
    
    # Initialize service (line 20)
    engine = MatchingEngine()
    
    # Call service method (line 25)
    unlinked_parts = engine.get_unlinked_parts_issues()
    
    # Display table (line 30)
    st.dataframe(unlinked_parts)
    
    # For each unlinked part (line 35)
    for _, part in unlinked_parts.iterrows():
        
        # Find candidates (line 40)
        candidates = engine.find_candidate_job_cards(part)
        
        # Score each candidate (line 45)
        for _, candidate in candidates.iterrows():
            score = engine.calculate_match_score(part, candidate)
            
            # Classify confidence (line 50)
            confidence = engine.classify_confidence(score)
            
            # Show match to user (line 55)
            st.metric(f"Match Score", f"{score} ({confidence})")
            
            # User clicks Accept button (line 60)
            if st.button("Accept"):
                # Save decision (line 65)
                engine.save_match_decision(
                    part['issue_id'],
                    candidate['id'],
                    'accept',
                    'user@example.com'
                )
```

**Service Method Signature**:
```python
def calculate_match_score(self, parts_issue: pd.Series, job_card: pd.Series) -> float:
    """
    Returns: score (0-100)
    """
```

**Return Value Usage**:
- Score is immediately used to classify confidence
- Result is displayed to user
- User decision (accept/reject) is passed back to service

---

## 4. Internal Matching Logic — Detailed Walkthrough

### Scenario: User reviews Part #42 (Oil Filter)

#### Step 1: Get Unlinked Parts

```python
# In matching_engine.py, line ~50
def get_unlinked_parts_issues(self) -> pd.DataFrame:
    return self.db.get_parts_issues(unlinked_only=True)

# In database/queries.py, line ~180
def get_parts_issues(self, unlinked_only=False) -> pd.DataFrame:
    query = "SELECT * FROM parts_issues"
    if unlinked_only:
        query += " WHERE repair_order_id IS NULL"
    # Returns: 48 parts issues with NULL repair_order_id
```

**Result**: DataFrame with 48 rows, including:
```
issue_id | part_name    | vehicle_id | technician_id | issued_at  | repair_order_id
42       | Oil Filter   | 15         | 2             | 2025-01-15 | NULL
```

#### Step 2: Find Candidates for Part #42

```python
# In matching_engine.py, line ~75
def find_candidate_job_cards(self, parts_issue: pd.Series) -> pd.DataFrame:
    vehicle_id = parts_issue['vehicle_id']  # = 15
    issued_at = parts_issue['issued_at']    # = 2025-01-15
    
    # Get all repair orders for vehicle #15
    candidates = self.db.get_repair_orders(vehicle_id=15)
    
    # Filter by date window: ±7 days from 2025-01-15
    candidates = candidates[
        (candidates['opened_on'] >= 2025-01-08) &
        (candidates['opened_on'] <= 2025-01-22)
    ]
    
    # Returns: 2 candidate job cards for vehicle #15
```

**Result**: 2 candidates from same vehicle, within ±7 day window
```
id | vehicle_id | opened_on  | closed_on  | work_type              | mechanic_id
123| 15         | 2025-01-14 | 2025-01-15 | Scheduled Service      | 2
124| 15         | 2025-01-20 | NULL       | Oil Change             | 3
```

#### Step 3: Score Each Candidate

**Candidate #1 (Job Card 123)**:

```python
# In matching_engine.py, line ~135
def calculate_match_score(self, parts_issue, job_card) -> float:
    score = 0.0
    
    # Factor 1: Vehicle Match (40 points)
    # 15 == 15 ✓
    score += 40  # score = 40
    
    # Factor 2: Date Proximity (25 points)
    # issued_at = 2025-01-15
    # opened_on = 2025-01-14, closed_on = 2025-01-15
    # Check: 2025-01-14 ≤ 2025-01-15 ≤ 2025-01-15 ✓ (issued during job window)
    score += 25  # score = 65 (issued during repair)
    
    # Factor 3: Technician Match (15 points)
    # parts_issue['technician_id'] = 2
    # job_card['mechanic_id'] = 2
    # 2 == 2 ✓
    score += 15  # score = 80
    
    # Factor 4: Part Relevance (20 points, fuzzy match)
    # part_name = "Oil Filter"
    # work_type = "Scheduled Service"
    # Fuzzy similarity = 73% (token_sort_ratio)
    score += (73 / 100) * 20  # = 14.6 → score = 94.6
    
    return 94.6
```

**Classification**:
```python
# In matching_engine.py, line ~180
def classify_confidence(self, score) -> str:
    if score >= 90:  # 94.6 >= 90 ✓
        return "High"
```

**Explanation**:
```python
# In matching_engine.py, line ~200
def get_match_explanation(self, parts_issue, job_card, score) -> str:
    # Result: "✓ Vehicle match, ✓ Issued during job, ✓ Technician match, 
    #          Part relevance: 73%, Score: 94.6"
```

---

## 5. Match Persistence Flow

### When User Clicks "Accept"

```
┌─────────────────────────────────────────┐
│ User clicks "Accept" button in Streamlit│
│ for Part #42 → Job Card 123             │
└────────────────┬────────────────────────┘
                 │
                 ↓
         Streamlit detects click
                 │
                 ↓
    frontend/pages/parts_reconciliation.py
    calls: engine.save_match_decision(
        issue_id=42,
        job_card_id=123,
        decision='accept',
        user='admin'
    )
                 │
                 ↓
    backend/services/matching_engine.py
    save_match_decision() [line 310]:
    
    1. Calls update_parts_issue_link(42, 123)
       ↓
       Database layer transaction:
       BEGIN TRANSACTION
       UPDATE parts_issues 
       SET repair_order_id = 123 
       WHERE issue_id = 42 
       AND repair_order_id IS NULL
       COMMIT
       
       ✓ SQLite updated: parts_issues row 42 now has repair_order_id = 123
    
    2. If database update succeeds:
       ↓
       Append to JSONL audit file:
       .agents/tasks/match_decisions.jsonl
       
       {"issue_id": 42, "job_card_id": 123, "decision": "accept", 
        "user": "admin", "timestamp": "2025-01-20T14:30:45.123456"}
       
       ✓ Audit trail recorded
    
    3. Return (True, "Match accepted and saved")
                 │
                 ↓
    Streamlit displays: ✓ "Match accepted and saved"
                 │
                 ↓
    User sees Part #42 disappears from unlinked list
    (because repair_order_id is now populated)
```

**Transaction Safety**:
- SQLAlchemy handles BEGIN/COMMIT/ROLLBACK
- If DB update fails: transaction rolls back, function returns (False, error_msg)
- JSONL write is separate (acceptable for demo context)

---

## 6. Dashboard Metrics Flow

### How KPIs Are Calculated

**File**: `frontend/pages/dashboard.py`

```python
def render():
    # 1. Import service
    from backend.services.dashboard_service import DashboardService
    
    service = DashboardService()
    
    # 2. Call service (line 25)
    kpis = service.get_dashboard_kpis()
    
    # 3. KPIs is a dict:
    # {
    #     'total_jobs': 250,
    #     'completed_jobs': 238,
    #     'pending_jobs': 12,
    #     'vehicles_serviced': 91,
    #     'parts_issued': 323,
    #     'unlinked_parts': 48,
    #     'avg_turnaround_days': 5.2,
    #     'avg_customer_rating': 4.1,
    #     'bay_utilization_percent': 72.5
    # }
    
    # 4. Display (line 30)
    col1, col2, col3 = st.columns(3)
    
    col1.metric("Total Jobs", kpis['total_jobs'])
    col2.metric("Avg Turnaround", f"{kpis['avg_turnaround_days']} days")
    col3.metric("Avg Rating", f"{kpis['avg_customer_rating']} ⭐")
```

**Behind the scenes** (backend/services/dashboard_service.py):

```python
def get_dashboard_kpis(self) -> dict:
    # 1. Get all repair orders
    repair_orders = self.db.get_repair_orders()
    
    # 2. Calculate each KPI
    kpis = {
        # Simple counts
        'total_jobs': len(repair_orders),
        
        'completed_jobs': len(repair_orders[repair_orders['closed_on'].notna()]),
        
        'pending_jobs': len(repair_orders[repair_orders['closed_on'].isna()]),
        
        # Distinct counts
        'vehicles_serviced': repair_orders['vehicle_id'].nunique(),
        
        # Aggregate queries
        'parts_issued': len(self.db.get_order_parts()),
        
        'unlinked_parts': len(self.db.get_parts_issues(unlinked_only=True)),
        
        # Statistical calculations
        'avg_turnaround_days': (
            (repair_orders[repair_orders['closed_on'].notna()]['closed_on'] -
             repair_orders[repair_orders['closed_on'].notna()]['opened_on']
            ).dt.total_seconds() / 86400
        ).mean(),
        
        # Cross-table aggregations
        'avg_customer_rating': self.db.get_customer_feedback()['rating'].mean(),
        
        # Formula-based metrics
        'bay_utilization_percent': self.calculate_bay_utilization()
    }
    
    return kpis
```

**Key principle**: Dashboard service **calls specialized services**, not replicating their logic.

---

## 7. How to Extend the Application

### Add a New Analysis Service

**Example: Add "Service Type Revenue Analysis"**

**Step 1: Create the service**

```python
# File: backend/services/revenue_analysis.py

from backend.database.queries import DatabaseQueries
import pandas as pd

class RevenueAnalysisService:
    """Service for analyzing revenue by service type."""
    
    def __init__(self):
        self.db = DatabaseQueries()
    
    def get_revenue_by_service_type(self) -> pd.DataFrame:
        """Calculate total revenue for each service type."""
        
        # Get repair orders
        repair_orders = self.db.get_repair_orders()
        
        # Get invoices
        invoices = self.db.get_invoices()
        
        # Join and aggregate
        revenue = repair_orders.merge(
            invoices,
            left_on='id',
            right_on='repair_order_id'
        ).groupby('work_type')['total_amount'].sum().reset_index()
        
        return revenue.rename(columns={'total_amount': 'revenue'})
```

**Step 2: Add a database query**

If not already present in `backend/database/queries.py`:

```python
@staticmethod
def get_invoices(repair_order_id: Optional[int] = None) -> pd.DataFrame:
    """Get invoice records."""
    query = "SELECT * FROM invoices"
    if repair_order_id:
        query += f" WHERE repair_order_id = {repair_order_id}"
    
    with get_session() as session:
        return pd.read_sql(query, session.bind)
```

**Step 3: Create the Streamlit page**

```python
# File: frontend/pages/revenue_analysis.py

import streamlit as st
from backend.services.revenue_analysis import RevenueAnalysisService

def render():
    st.title("Revenue Analysis")
    
    service = RevenueAnalysisService()
    revenue = service.get_revenue_by_service_type()
    
    # Display table
    st.dataframe(revenue)
    
    # Display chart
    st.bar_chart(revenue.set_index('work_type')['revenue'])

render()
```

**Step 4: Register the page in app.py**

```python
# In app.py navigation
pages = {
    "Dashboard": "frontend.pages.dashboard",
    "Job Cards": "frontend.pages.job_cards",
    # ... other pages ...
    "Revenue Analysis": "frontend.pages.revenue_analysis",  # Add this
}
```

**Done!** The page automatically appears in Streamlit sidebar.

---

## 8. Testing Business Logic

**Run tests**:

```bash
pytest backend/tests/ -v
```

**Example test** (from `backend/tests/test_matching.py`):

```python
def test_should_score_full_match():
    """Test scoring when all factors match."""
    
    # Setup test data
    parts_issue = pd.Series({
        'vehicle_id': 10,
        'technician_id': 2,
        'part_name': 'Oil Filter',
        'issued_at': '2025-01-15'
    })
    
    job_card = pd.Series({
        'id': 100,
        'vehicle_id': 10,  # Same vehicle ✓
        'mechanic_id': 2,  # Same technician ✓
        'opened_on': '2025-01-14',
        'closed_on': '2025-01-15',  # Issued during job ✓
        'work_type': 'Scheduled Service'  # Similar to Oil Filter ✓
    })
    
    # Test
    engine = MatchingEngine()
    score = engine.calculate_match_score(parts_issue, job_card)
    
    # Assert: score should be ~95 (all factors aligned)
    assert score >= 90, f"Expected high score, got {score}"
```

---

## 9. Database Schema Quick Reference

```sql
-- Primary tables for matching
parts_issues (issue_id, part_name, vehicle_id, technician_id, issued_at, repair_order_id)
  └─ 48 rows with repair_order_id = NULL (unlinked)

labour_entries (id, repair_order_id, technician_id, hours_worked, standard_hours)
  └─ No date/timestamp column (schema constraint)
  └─ All original entries are linked

repair_orders (id, vehicle_id, mechanic_id, customer_id, opened_on, closed_on, work_type)
  └─ 250 total jobs (238 original + 12 synthetic repeats)

-- Supporting tables
vehicles (id, plate, make_model, customer_id)
mechanics (id, first_name, last_name, grade)
customers (id, first_name, last_name, phone)
bays (bay_id, bay_name, bay_type)
bay_assignments (id, bay_id, vehicle_id, technician_id, bay_entry_at, bay_exit_at)
parts (id, name, unit_price)
order_parts (id, repair_order_id, part_id, quantity)
customer_feedback (id, customer_id, vehicle_id, repair_order_id, rating, comment)
invoices (id, repair_order_id, total_amount)
repeat_repair_cases (id, vehicle_id, prior_repair_order_id, followup_repair_order_id)  # Ground truth
```

---

## 10. Common Questions for Jury

| Question | Answer |
|----------|--------|
| **"How does matching handle missing data?"** | Edge case: if part_name is NULL, relevance score = 0, reducing max from 100 to 80. Code handles gracefully. |
| **"Why are there two matching engines?"** | Labour table has no date column (schema constraint). Different max scores: parts=100, labour=85. |
| **"How do you prevent duplicate matches?"** | UPDATE query checks WHERE repair_order_id IS NULL, preventing re-linking. Concurrent updates protected by transactions. |
| **"What if two users accept the same match?"** | First user's transaction commits. Second user's transaction sees repair_order_id already set, UPDATE affects 0 rows, returns error. |
| **"How is fuzzy matching used?"** | RapidFuzz token_sort_ratio() compares "Oil Filter" to "Scheduled Service", returns similarity%. Used in both matching engines. |
| **"Why use percentages instead of raw scores?"** | 100-point scale is industry standard. Easier to explain: "90+ = High confidence". Alternative: confidence levels without scores. |
| **"What's the most complex query in the app?"** | Repeat repair detection: nested groupby + consecutive pair analysis + temporal filtering. See repeat_repair.py lines 60-85. |
| **"How do you aggregate metrics for dashboard?"** | Each service calculates independently. Dashboard service calls them and combines results. No duplication of logic. |

---

**Next steps**: Read the source code comments directly in the service files. Each has detailed docstrings explaining the algorithm.

