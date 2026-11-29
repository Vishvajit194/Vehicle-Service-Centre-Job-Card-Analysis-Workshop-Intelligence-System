# Workshop Intelligence System

A comprehensive Streamlit-based analytics dashboard for vehicle service centre job-card data analysis. This system transforms raw service records into actionable insights through intelligent data matching, performance tracking, and visual analytics.

## Purpose

The Workshop Intelligence System addresses critical operational challenges faced by vehicle service centres:

- **Parts Reconciliation**: Automatically links 48 unlinked parts issues to job cards using an intelligent multi-factor matching engine
- **Repeat Repair Detection**: Identifies comeback repairs within configurable time windows to spot quality issues
- **Performance Tracking**: Measures bay utilization, technician productivity, and job turnaround times
- **Customer Insights**: Analyzes feedback ratings and sentiment to track service quality
- **Comprehensive Reporting**: Generates executive summaries and detailed operational reports

## For Student Jury Presentation

This project demonstrates core BTech CSE concepts suitable for jury evaluation:

### Key Algorithms
1. **Parts Matching Engine** (`backend/services/matching_engine.py`)
   - Multi-factor weighted scoring (vehicle 40% + date 25% + technician 15% + part relevance 20%)
   - Fuzzy string matching for semantic similarity (using RapidFuzz library)
   - Confidence classification based on combined scores
   - **Line-by-line walkthrough**: Scoring factors are individually commented with examples

2. **Labour Matching Engine** (`backend/services/labour_matching_engine.py`)
   - Handles schema constraint: labour_entries table lacks date/timestamp columns
   - Adapts algorithm to 85-point maximum (vs 100 for parts) due to missing temporal evidence
   - Similar multi-factor scoring with recalibrated thresholds
   - **Line-by-line walkthrough**: Schema workaround clearly documented in comments

3. **Repeat Repair Detection** (`backend/services/repeat_repair.py`)
   - Pattern recognition algorithm: consecutive repair pair analysis
   - Time-window based classification (default 30 days)
   - Fuzzy similarity matching for work type classification (Same/Related/Different)
   - Validation against 12 ground-truth test cases

4. **Statistical Analysis** (Bay Utilization, Technician Productivity, Turnaround)
   - Utilization % = (Occupied Hours / Available Hours) × 100
   - Labour Efficiency % = (Standard Hours / Actual Hours) × 100
   - Mean/Median turnaround with aggregation by category

### Architecture
- **3-tier design**: SQLite (data) → Python services (business logic) → Streamlit (UI)
- **Service layer**: 8 independent analysis services, each handling one domain concern
- **Database layer**: Reusable query functions returning pandas DataFrames
- **Testing**: 100 passing tests covering all core algorithms

### Schema Constraint Handling
- Labour entries lack date column (documented limitation)
- System adapts by using 90-day recency filter instead of date proximity scoring
- Shows problem-solving: how to work within constraints of real-world imperfect data

### Questions You May Be Asked
- **"How does the matching engine work?"** → See `calculate_match_score()` method with detailed scoring comments
- **"What if data is incomplete?"** → Edge case handling with safe defaults shown in code
- **"Why are matching engines separate?"** → Schema constraint handling requires different logic
- **"How does the system handle concurrent updates?"** → SQLAlchemy transaction management with rollback
- **"Why fuzzy matching?"** → Part names may not exactly match work types; example: "Oil Filter" vs "Scheduled Service"

**Start Here for Explanation**: 
1. Read the high-level docstrings at the top of each service file
2. Review the inline comments explaining scoring factors and algorithms
3. Walk through test cases to see expected behavior

## Features

### 1. Dashboard
9 real-time KPI cards displaying:
- Total job cards, completed and pending jobs
- Vehicles serviced
- Parts issued and unlinked parts issues
- Average turnaround time and customer rating
- Bay utilization percentage

4 interactive Plotly charts:
- Job cards over time (line chart)
- Jobs by service type (bar chart)
- Jobs by technician (bar chart)
- Top 10 parts consumption (bar chart)

### 2. Job Card Management
- Searchable and filterable table with 250 repair orders
- Filters: date range, status (open/closed), work type, technician
- Expandable detail view showing parts, labour entries, and invoices
- CSV export functionality

### 3. Parts Reconciliation
Intelligent matching engine for 48 unlinked parts issues featuring:
- Weighted scoring algorithm (vehicle 40% + date 25% + technician 15% + part relevance 20%)
- **Maximum score**: 100 points when all factors match (vehicle match, issued during job, same technician, relevant part)
- Confidence classification (High ≥90%, Medium ≥70%, Low <70%)
- Detailed match explanations with visual indicators
- Accept/Reject workflow with audit trail
- Match decisions saved to `.agents/tasks/match_decisions.jsonl`
- **Database persistence**: Accepted matches update the `parts_issues.repair_order_id` field in SQLite with transaction safety
- **Non-atomic persistence**: SQLite updates and JSONL audit writes are separate operations (see Database Persistence)

### 3.5. Labour Reconciliation
Parallel matching engine for unlinked labour entries featuring:
- Weighted scoring algorithm (technician 25% + operation code 25% + service type 20% + description similarity 15%)
- **Schema limitation**: labour_entries table lacks date/timestamp columns, preventing genuine temporal matching
  - Unlike parts reconciliation which uses parts_issues.issued_at (±7 day window), labour matching has no entry date
  - The 90-day candidate filter uses repair_orders.opened_on as a heuristic, not actual labour entry dates
  - This is a repair order recency filter, not date proximity scoring
  - Maximum achievable score is 85/100 since date_proximity weight (15%) cannot be applied
  - Candidate pools are filtered by technician + 90-day repair order recency
- **Recalibrated confidence thresholds**: High ≥80%, Medium ≥60%, Low <60%
  - Thresholds adjusted to account for maximum achievable score of 85 points
  - High confidence requires strong match on all available factors (technician, operation code, service type, description)
- Accept/Reject workflow with database persistence
- Synthetic unlinked labour entries for demonstration (use `python backend/utils/create_synthetic_labour.py`)
- Match decisions saved to `.agents/tasks/labour_match_audit.jsonl`
- **Non-atomic persistence**: SQLite updates and JSONL audit writes are separate operations (see Database Persistence)

### 4. Bay Utilization
- Per-bay occupancy metrics with percentage calculations
- Top 3 busiest bays identification
- Utilization bar chart and monthly trends
- Configurable operating hours (default: 8 hours/day, 5 days/week)
- CSV export

### 5. Technician Productivity
- Comparative performance metrics across 6 technicians
- Jobs completed, average turnaround, customer ratings
- Service type distribution per technician
- Job volume and rating comparison charts
- Top performer identification

### 6. Turnaround Analysis
- Statistical summary: mean, median, min, max turnaround times
- Breakdown by service type (8 categories)
- Breakdown by technician
- Slow job identification with configurable threshold (default: 7 days)
- Turnaround distribution histogram
- CSV export for slow jobs

### 7. Repeat Repair Detection
- Algorithm-based detection from repair_orders table
- Configurable time window (default: 30 days)
- Classification: Same work type / Related / Different
- Gap days distribution histogram
- Detailed case viewer with prior and follow-up job details
- Validation against 12 ground-truth test cases

### 8. Customer Feedback Analysis
- 250 feedback records with ratings (1-5 stars)
- Sentiment distribution (positive/negative/neutral)
- Average rating by service type
- Monthly rating trends with dual y-axis chart
- Raw feedback viewer with expandable details
- Filter by rating threshold

### 9. Reports
Multi-format export with four report types:
- **Executive Summary**: KPIs, bay utilization, turnaround, feedback
- **Technician Performance**: Productivity and turnaround metrics
- **Parts Analysis**: Consumption data and matching summary
- **Custom Report**: User-selected sections

Formats: Multi-sheet Excel and CSV

## Technology Stack

| Component | Technology | Version |
|-----------|-----------|---------|
| Language | Python | 3.12 |
| Web Framework | Streamlit | 1.31.0 |
| ORM / DB Driver | SQLAlchemy | 2.0.25 |
| Database | SQLite | (Python stdlib) |
| Data Processing | Pandas | 2.2.0 |
| Numerical Computing | NumPy | 1.26.3 |
| Visualization | Plotly | 5.18.0 |
| Fuzzy Matching | RapidFuzz | 3.6.1 |
| Machine Learning | scikit-learn | 1.4.0 |
| Excel Export | OpenPyXL | 3.1.2 |
| Testing Framework | Pytest | 8.0.0 |
| Test Coverage | pytest-cov | 4.1.0 |
| Environment Management | python-dotenv | 1.0.1 |

## Installation

### Prerequisites
- Python 3.12 or higher
- pip package manager

### Step 1: Clone or Download the Project
```bash
# If using git
git clone <repository-url>
cd "Vehicle Service Centre Job-Card Analysis & Workshop Intelligence System"

# Or download and extract the ZIP file
```

### Step 2: Create and Activate Virtual Environment

**Windows:**
```bash
python -m venv .venv
.venv\Scripts\activate
```

**macOS/Linux:**
```bash
python3 -m venv .venv
source .venv/bin/activate
```

### Step 3: Install Dependencies
```bash
pip install -r requirements.txt
```

### Step 4: Place Database File
Ensure the SQLite database file `vehicle_service_centre_analytics.db` is in the `database/` directory. If the file is located elsewhere, update the `DATABASE_PATH` in your `.env` file.

### Step 5: Configure Environment Variables
```bash
# Windows
copy .env.example .env

# macOS/Linux
cp .env.example .env
```

Edit `.env` to customize settings (see Configuration section below).

## Configuration

### Environment Variables (.env setup)

Copy `.env.example` to `.env` and customize as needed:

| Variable | Default | Description |
|----------|---------|-------------|
| `DATABASE_PATH` | `vehicle_service_centre_analytics.db` | Path to SQLite database file name (placed in database/ directory) or absolute path |
| `APP_TITLE` | `Workshop Intelligence System` | Browser tab title |
| `APP_ICON` | `🔧` | Browser tab emoji icon |
| `OPERATING_HOURS_PER_DAY` | `8` | Workshop operating hours per day (used in bay utilization calculations) |
| `OPERATING_DAYS_PER_WEEK` | `5` | Workshop operating days per week (used in bay utilization calculations) |
| `CONFIDENCE_THRESHOLD_HIGH` | `90` | Minimum score (0-100) for High confidence parts matches |
| `CONFIDENCE_THRESHOLD_MEDIUM` | `70` | Minimum score (0-100) for Medium confidence parts matches |
| `REPEAT_REPAIR_WINDOW_DAYS` | `30` | Maximum days between repairs to flag as potential repeat |
| `DEBUG` | `False` | Enable debug mode (shows detailed error tracebacks in UI) |

### Database Path Configuration

The `DATABASE_PATH` can be:
- **File name only** (default): `vehicle_service_centre_analytics.db` → resolves to `database/vehicle_service_centre_analytics.db`
- **Absolute path**: `C:\Data\workshop.db` or `/home/user/data/workshop.db`
- **Subdirectory with file**: `custom/workshop.db` → resolves to `database/custom/workshop.db`

The system automatically prepends `database/` directory for relative paths, and uses absolute paths directly.

**Important**: When using absolute paths, ensure the parent directory exists before running the application. The application auto-creates the `database/` directory for relative paths but does not create directories outside the project root.

## Database Persistence

### Match Decision Persistence
Both parts and labour reconciliation engines persist accepted matches to SQLite and audit trails to JSONL files.

**Persistence behavior**:
1. When a match is **accepted**: 
   - SQLite database is updated first (parts_issues.repair_order_id or labour_entries.repair_order_id)
   - Transaction commit ensures database consistency
   - JSONL audit record is then appended to file (.agents/tasks/match_decisions.jsonl or labour_match_audit.jsonl)

2. When a match is **rejected**:
   - Database is not modified
   - Rejection decision is logged to JSONL audit trail only

**Non-atomic behavior**:
- SQLite and JSONL writes are **not atomic** across both systems
- If database update succeeds but JSONL write fails: database link persists, but no audit record is created
- If database update fails: transaction rolls back, no JSONL record is written
- This design is acceptable for the demo/academic context
- For production use, consider database-level audit logging or implementing two-phase commit

**Failure policy**:
- Database errors during accept operations return `(False, error_message)` - no changes persist
- JSONL write failures raise exceptions logged to application logs
- Concurrent modifications are protected by SQLAlchemy session management and database transaction isolation
- Duplicate assignments are prevented by checking existing repair_order_id values before update

## Running the Application

### Local Development
```bash
streamlit run app.py
```

The application will be available at: **http://localhost:8501**

### Custom Port
```bash
streamlit run app.py --server.port 8080
```

### Headless Mode (Server Deployment)
```bash
streamlit run app.py --server.headless true
```

## Project Structure

```
Vehicle Service Centre Job-Card Analysis & Workshop Intelligence System/
│
├── app.py                              # Main application entry point
├── requirements.txt                    # Python dependencies
├── .env.example                        # Environment variable template
├── .gitignore                          # Git ignore rules
├── README.md                           # Project documentation
│
├── frontend/                           # Frontend UI components
│   └── pages/                          # Streamlit page modules
│       ├── __init__.py
│       ├── dashboard.py                # Main dashboard (KPIs + charts)
│       ├── job_cards.py                # Job card viewer with filters
│       ├── parts_reconciliation.py     # Parts matching UI
│       ├── bay_utilization.py          # Bay analysis page
│       ├── technician_productivity.py  # Technician performance page
│       ├── turnaround_analysis.py      # Turnaround analysis page
│       ├── repeat_repairs.py           # Repeat repair detection page
│       ├── customer_feedback.py        # Feedback analysis page
│       └── reports.py                  # Report generation and export
│
├── backend/                            # Backend business logic
│   ├── config.py                       # Configuration management
│   ├── __init__.py
│   │
│   ├── database/                       # Database layer
│   │   ├── __init__.py
│   │   ├── connection.py               # SQLAlchemy engine and session management
│   │   └── queries.py                  # Reusable query functions
│   │
│   ├── services/                       # Business logic layer
│   │   ├── __init__.py
│   │   ├── dashboard_service.py        # KPI calculations
│   │   ├── matching_engine.py          # Parts-to-job-card matching
│   │   ├── bay_analysis.py             # Bay utilization calculations
│   │   ├── technician_analysis.py      # Technician productivity metrics
│   │   ├── turnaround_analysis.py      # Turnaround time analysis
│   │   ├── repeat_repair.py            # Repeat repair detection
│   │   └── feedback_analysis.py        # Customer feedback analysis
│   │
│   ├── utils/                          # Utility functions
│   │   ├── __init__.py
│   │   ├── calculations.py             # Currency and time formatting
│   │   ├── data_cleaning.py            # Data cleaning utilities
│   │   └── export_utils.py             # CSV and Excel export
│   │
│   └── tests/                          # Test suite
│       ├── __init__.py
│       ├── conftest.py                 # Shared fixtures
│       ├── test_calculations.py        # Utility tests (18 tests)
│       ├── test_matching.py            # Matching tests (15 tests)
│       ├── test_turnaround.py          # Turnaround tests (10 tests)
│       ├── test_bay_utilization.py     # Bay tests (8 tests)
│       └── test_repeat_repair.py       # Repeat repair tests (13 tests)
│
└── database/                           # Database storage
    └── vehicle_service_centre_analytics.db  # SQLite database
```

## Module Descriptions

### Dashboard
Provides a high-level overview of workshop operations with 9 KPI metrics and 4 interactive charts. Use date range filters to analyze specific time periods. All charts are interactive with hover tooltips and zoom capabilities.

### Job Card Management
Browse and search all 250 repair orders. Filter by status (open/closed), work type, technician, and date range. Click the expand arrow on any row to view detailed information including parts used, labour entries, and invoice details. Export filtered results to CSV.

### Parts Reconciliation
Intelligent matching system for 48 unlinked parts issues. The system suggests candidate job cards with confidence scores based on vehicle match, date proximity, technician match, and part relevance. Review each suggestion and use Accept/Reject buttons to make decisions. All decisions are logged to an audit trail.

### Bay Utilization
Analyze workshop bay usage efficiency. The module calculates utilization percentage based on occupied hours versus available hours (determined by operating hours configuration). View overall utilization, identify busiest bays, and track monthly trends.

### Technician Productivity
Compare performance across all 6 technicians. Metrics include jobs completed, average turnaround time, and customer ratings. Select individual technicians to view their service type distribution. Identify top performers and areas for improvement.

### Turnaround Analysis
Examine job completion times with statistical summaries and breakdowns by service type and technician. Identify slow jobs exceeding a configurable threshold (default 7 days). The turnaround distribution histogram reveals bottlenecks in the workflow.

### Repeat Repair Detection
Automatically detects potential comeback repairs within a configurable time window (default 30 days). The algorithm analyzes the repair_orders table independently and classifies repeats as Same work type, Related, or Different. View detailed case information including days between repairs.

### Customer Feedback
Analyze 250 customer feedback records with ratings and sentiment. View overall satisfaction metrics, rating distribution, sentiment breakdown, and feedback by service type. Track monthly rating trends to monitor service quality over time. Browse raw feedback with expandable details.

### Reports
Generate comprehensive reports in multiple formats. Choose from pre-configured report types (Executive Summary, Technician Performance, Parts Analysis) or create a custom report by selecting specific sections. Export to multi-sheet Excel or CSV format.

## Troubleshooting

### Database Not Found Error
**Symptom**: `FileNotFoundError: Database file not found at: ...`

**Solution**:
1. Verify the database file `vehicle_service_centre_analytics.db` exists
2. Check the `DATABASE_PATH` in your `.env` file
3. If using a relative path, ensure the file is in the project root
4. Try using an absolute path in `DATABASE_PATH`

### Streamlit Version Conflict
**Symptom**: Import errors or version mismatch warnings

**Solution**:
1. Ensure you're using the exact versions from `requirements.txt`
2. Create a fresh virtual environment:
   ```bash
   deactivate  # if already in a venv
   rm -rf .venv  # or rmdir /s .venv on Windows
   python -m venv .venv
   .venv\Scripts\activate  # or source .venv/bin/activate
   pip install -r requirements.txt
   ```

### Missing .env File
**Symptom**: Application runs but uses default configuration

**Solution**:
1. Copy `.env.example` to `.env`: `cp .env.example .env`
2. Restart the Streamlit application
3. The application will work with defaults if `.env` is missing, but customization requires the file

### Empty Data Displayed
**Symptom**: Charts and tables show no data

**Solution**:
1. Check that the database file contains data: use SQLite browser or run `python config.py`
2. Verify date filters aren't excluding all data
3. Enable `DEBUG=True` in `.env` to see detailed error messages
4. Check database schema matches expectations (see `DATABASE_SCHEMA.md`)

### Port Already in Use
**Symptom**: `Address already in use` error when starting

**Solution**:
```bash
# Use a different port
streamlit run app.py --server.port 8502

# Or kill the existing Streamlit process
# Windows: taskkill /F /IM streamlit.exe
# macOS/Linux: killall streamlit
```

### Starlette Version Mismatch
**Symptom**: `ModuleNotFoundError` or version compatibility warnings

**Solution**:
Use the exact pinned versions from `requirements.txt`. The application has been tested with Streamlit 1.31.0 which requires specific dependency versions. Installing from `requirements.txt` ensures compatibility.

## Testing

The project includes a comprehensive test suite with 64 tests covering core business logic.

### Run All Tests
```bash
# From project root
python -m pytest backend/tests/ -q

# Or using pytest directly
pytest backend/tests/
```

### Run with Coverage Report
```bash
pytest backend/tests/ --cov=backend/services --cov=backend/utils --cov-report=term-missing
```

### Run Specific Test Module
```bash
python -m pytest backend/tests/test_matching.py -v
python -m pytest backend/tests/test_labour_matching.py -v
python -m pytest backend/tests/test_repeat_repair.py -v
```

### Test Coverage Summary
- **Total Tests**: 64
- **Core Business Logic Coverage**: 35-76% across modules
- **Modules Tested**: calculations, matching engine, labour matching, turnaround analysis, bay utilization, repeat repair

All tests pass successfully. See `PROJECT_STATUS.md` for detailed test results.

## Data Notes

This system uses synthetic test data for demonstration purposes:

- **14 database tables** covering customers, vehicles, mechanics, parts, repair orders, invoices, bays, labour, feedback, and more
- **250 repair orders** (238 original + 12 synthetic comeback scenarios)
- **48 intentionally unlinked parts issues** for matching exercise
- **Labour entries**: Original production labour_entries are all linked to repair orders (repair_order_id populated)
  - Synthetic unlinked labour entries can be generated for demonstration: `python backend/utils/create_synthetic_labour.py`
  - **Schema constraint**: labour_entries table has NO date/timestamp columns (confirmed via code and schema inspection)
  - This prevents genuine temporal matching, unlike parts_issues which has issued_at timestamp
  - Labour matching uses repair_orders.opened_on as a 90-day recency filter (heuristic), not actual labour entry dates
- **12 ground-truth repeat repair cases** for algorithm validation
- **Date range**: 2023-02-05 to 2025-05-19

The synthetic data is marked with `record_source` and `is_synthetic` flags. See `DATABASE_SCHEMA.md` and `DATASET_ANALYSIS.md` for complete details.

## Documentation

Comprehensive documentation is available in Markdown format:

- **MATCHING_ALGORITHM.md**: Detailed explanation of the parts matching engine
- **KPI_FORMULAS.md**: Mathematical formulas for all KPIs and metrics
- **DATABASE_SCHEMA.md**: Complete database schema with relationships
- **DEPLOYMENT.md**: Deployment guide for local and cloud environments
- **DATASET_ANALYSIS.md**: Dataset structure and quality analysis
- **IMPLEMENTATION_PLAN.md**: Development phases and architecture decisions
- **PROJECT_STATUS.md**: Implementation status and test results

## Contributing

This is an educational project. When modifying the code:

1. Follow the existing code style and structure
2. Add tests for new business logic in `tests/`
3. Update documentation to reflect changes
4. Run the full test suite before committing
5. Use descriptive commit messages

## License

MIT License (placeholder)

## Support

For issues, questions, or contributions:

1. Check the documentation files listed above
2. Review the troubleshooting section
3. Enable `DEBUG=True` in `.env` for detailed error messages
4. Examine the test suite for usage examples

---

**Workshop Intelligence System** — Transforming service data into operational excellence.
