# KPI Formulas Documentation

This document provides comprehensive documentation of all Key Performance Indicator (KPI) formulas used in the Workshop Intelligence System. Each formula includes the mathematical definition, source tables, edge case handling, and worked examples.

## Dashboard KPIs (9 Metrics)

### 1. Total Job Cards

**Formula**:
```
Total Job Cards = COUNT(*) FROM repair_orders
```

**Source Table**: `repair_orders`

**Columns**: All rows (no filtering)

**Edge Cases**:
- Empty table returns 0
- Includes both open and closed jobs
- Includes all record sources (original and synthetic)

**Example Calculation**:
```
Database contains 250 repair_orders
Total Job Cards = 250
```

---

### 2. Completed Jobs

**Formula**:
```
Completed Jobs = COUNT(*) FROM repair_orders WHERE closed_on IS NOT NULL
```

**Source Table**: `repair_orders`

**Columns**: `closed_on`

**Edge Cases**:
- NULL `closed_on` values are excluded (indicates job still open)
- Jobs with any date in `closed_on` are counted as completed
- No validation that `closed_on` >= `opened_on`

**Example Calculation**:
```
Database contains 250 repair_orders
238 have closed_on populated
12 have closed_on = NULL
Completed Jobs = 238
```

---

### 3. Pending Jobs

**Formula**:
```
Pending Jobs = COUNT(*) FROM repair_orders WHERE closed_on IS NULL
```

**Source Table**: `repair_orders`

**Columns**: `closed_on`

**Edge Cases**:
- NULL `closed_on` indicates job is still open/pending
- Jobs may remain pending indefinitely
- No automatic timeout or aging calculation

**Relationship**:
```
Pending Jobs = Total Job Cards - Completed Jobs
250 - 238 = 12
```

**Example Calculation**:
```
Database contains 250 repair_orders
12 have closed_on = NULL
Pending Jobs = 12
```

---

### 4. Vehicles Serviced

**Formula**:
```
Vehicles Serviced = COUNT(DISTINCT vehicle_id) FROM repair_orders
```

**Source Table**: `repair_orders`

**Columns**: `vehicle_id`

**Edge Cases**:
- Counts unique vehicles, not total services
- One vehicle with multiple services counts as 1
- NULL vehicle_id values are excluded from count

**Example Calculation**:
```
Repair orders reference vehicle_ids: [1, 2, 2, 3, 3, 3, 4, ...]
Unique vehicle_ids: 91
Vehicles Serviced = 91
```

---

### 5. Total Parts Issued

**Formula**:
```
Total Parts Issued = COUNT(*) FROM parts_issues
```

**Source Table**: `parts_issues`

**Columns**: All rows

**Edge Cases**:
- Includes both linked and unlinked parts issues
- One parts_issue row may represent multiple quantity
- Counts issue records, not individual parts units

**Example Calculation**:
```
Database contains 371 parts_issues records
  - 323 have repair_order_id populated (linked)
  - 48 have repair_order_id = NULL (unlinked)
Total Parts Issued = 371
```

---

### 6. Unlinked Parts Issues

**Formula**:
```
Unlinked Parts Issues = COUNT(*) FROM parts_issues WHERE repair_order_id IS NULL
```

**Source Table**: `parts_issues`

**Columns**: `repair_order_id`

**Edge Cases**:
- NULL `repair_order_id` indicates unlinked issue
- These are the records targeted by the matching engine
- Zero unlinked issues is the ideal state

**Relationship**:
```
Unlinked Parts Issues = Total Parts Issued - Linked Parts Issues
371 - 323 = 48
```

**Example Calculation**:
```
Database contains 371 parts_issues records
48 have repair_order_id = NULL
Unlinked Parts Issues = 48
```

---

### 7. Average Turnaround Time

**Formula**:
```
Average Turnaround = AVG(julianday(closed_on) - julianday(opened_on))
FROM repair_orders
WHERE closed_on IS NOT NULL
```

**Pandas Implementation**:
```python
completed = repair_orders[repair_orders['closed_on'].notna()]
completed['turnaround_days'] = (completed['closed_on'] - completed['opened_on']).dt.total_seconds() / 86400
average_turnaround = completed['turnaround_days'].mean()
```

**Source Table**: `repair_orders`

**Columns**: `opened_on`, `closed_on`

**Unit**: Days (fractional)

**Edge Cases**:
- Rows where `closed_on` IS NULL are excluded
- Negative turnaround (closed before opened) is not validated
- Same-day completion returns 0 or fractional days depending on timestamps
- Empty result set returns 0

**Example Calculation**:
```
Job 1: opened 2024-01-10, closed 2024-01-12 → 2 days
Job 2: opened 2024-01-15, closed 2024-01-18 → 3 days
Job 3: opened 2024-01-20, closed 2024-01-25 → 5 days
Average = (2 + 3 + 5) / 3 = 3.33 days
```

---

### 8. Average Customer Rating

**Formula**:
```
Average Customer Rating = AVG(rating) FROM customer_feedback
```

**Source Table**: `customer_feedback`

**Columns**: `rating` (1-5 scale)

**Edge Cases**:
- Rating values expected in range 1-5
- NULL ratings are excluded from average
- No validation for out-of-range values
- Empty result set returns 0

**Example Calculation**:
```
Ratings: [5, 4, 5, 3, 4, 5, 2, 4, 5, 4]
Sum = 41
Count = 10
Average = 41 / 10 = 4.1
```

---

### 9. Bay Utilization

**Formula**:
```
Available Hours = (Working Days in Period) × OPERATING_HOURS_PER_DAY
Working Days = (End Date - Start Date) × (OPERATING_DAYS_PER_WEEK / 7)
Occupied Hours = SUM(occupied_hours) FROM bay_assignments WHERE date IN period
Utilization % = (Occupied Hours / Available Hours) × 100
```

**Source Tables**: `bay_assignments`, `config`

**Columns**: `occupied_hours`, `bay_entry_at`, `bay_exit_at`

**Configuration Parameters**:
- `OPERATING_HOURS_PER_DAY`: Default 8
- `OPERATING_DAYS_PER_WEEK`: Default 5

**Edge Cases**:
- If Available Hours = 0, returns 0%
- Utilization > 100% possible with overlapping assignments or overtime
- Partial days are prorated
- Empty assignments return 0%

**Detailed Calculation**:

```python
# Step 1: Calculate date range
days_in_range = (end_date - start_date).days + 1

# Step 2: Calculate available hours
working_days = (days_in_range / 7) * OPERATING_DAYS_PER_WEEK
available_hours = working_days * OPERATING_HOURS_PER_DAY

# Step 3: Sum occupied hours
occupied_hours = bay_assignments['occupied_hours'].sum()

# Step 4: Calculate utilization percentage
if available_hours > 0:
    utilization_percent = (occupied_hours / available_hours) * 100
else:
    utilization_percent = 0
```

**Worked Example** (30-day month):
```
Days in range = 30
OPERATING_DAYS_PER_WEEK = 5
OPERATING_HOURS_PER_DAY = 8

Working days = (30 / 7) × 5 = 21.43 days
Available hours = 21.43 × 8 = 171.43 hours

Occupied hours (sum from bay_assignments) = 150 hours
Utilization % = (150 / 171.43) × 100 = 87.5%
```

---

## Turnaround Time Calculations

### Mean Turnaround

**Formula**:
```python
completed['turnaround_days'] = (completed['closed_on'] - completed['opened_on']).dt.days
mean_turnaround = completed['turnaround_days'].mean()
```

**Unit**: Days (integer or fractional depending on implementation)

**Edge Cases**:
- NULL `closed_on` rows excluded
- Mean of empty set returns 0
- Outliers heavily influence mean (use median for robust estimate)

---

### Median Turnaround

**Formula**:
```python
median_turnaround = completed['turnaround_days'].median()
```

**Unit**: Days

**Edge Cases**:
- More robust to outliers than mean
- Median of even-length dataset returns average of two middle values
- Median of empty set returns 0

---

### Min and Max Turnaround

**Formula**:
```python
min_turnaround = completed['turnaround_days'].min()
max_turnaround = completed['turnaround_days'].max()
```

**Unit**: Days

**Edge Cases**:
- Min/max of empty set returns 0
- Negative values not validated

---

### Turnaround by Service Type

**Formula**:
```python
turnaround_by_service = completed.groupby('work_type')['turnaround_days'].mean()
```

**Returns**: Mean turnaround per work type

**Edge Cases**:
- NULL or empty `work_type` grouped separately
- Work types with single job have mean = that job's turnaround
- Work types with no completed jobs excluded

**Example**:
```
work_type           | mean_days | job_count
--------------------|-----------|----------
scheduled_service   | 2.5       | 80
brakes              | 3.2       | 45
tyres_and_wheels    | 1.8       | 30
clutch_and_gearbox  | 5.4       | 12
```

---

### Turnaround by Technician

**Formula**:
```python
turnaround_by_tech = completed.groupby('mechanic_id')['turnaround_days'].mean()
```

**Returns**: Mean turnaround per technician

**Edge Cases**:
- Technicians with zero completed jobs excluded
- Technician with single job has mean = that job's turnaround

**Example**:
```
mechanic_name    | mean_days | job_count
-----------------|-----------|----------
John Smith       | 3.1       | 42
Jane Doe         | 2.8       | 38
Bob Wilson       | 3.5       | 35
```

---

### Slow Jobs Identification

**Formula**:
```python
slow_jobs = completed[completed['turnaround_days'] > threshold_days]
```

**Default Threshold**: 7 days (configurable)

**Returns**: DataFrame of jobs exceeding threshold, sorted by turnaround descending

**Edge Cases**:
- Threshold = 0 returns all jobs
- Threshold > max turnaround returns empty set
- Useful for outlier detection and bottleneck analysis

**Example** (threshold = 7 days):
```
job_id | work_type          | turnaround_days | mechanic
-------|--------------------|-----------------|---------
145    | clutch_and_gearbox | 12.5            | Bob
203    | diagnostics        | 9.8             | John
178    | brakes             | 8.2             | Jane
```

---

## Technician Productivity Metrics

### Jobs Completed Per Technician

**Formula**:
```
Jobs Completed = COUNT(*) FROM repair_orders 
WHERE mechanic_id = X AND closed_on IS NOT NULL
GROUP BY mechanic_id
```

**Source Table**: `repair_orders`

**Edge Cases**:
- Only counts completed jobs (closed_on NOT NULL)
- Open jobs not included
- One technician may have zero completed jobs

---

### Average Turnaround Per Technician

**Formula**:
```python
technician_turnaround = completed.groupby('mechanic_id')['turnaround_days'].mean()
```

**Unit**: Days

**Edge Cases**:
- Same as turnaround by technician (see above)
- Used for comparative performance analysis

---

### Average Rating Per Technician

**Formula**:
```sql
SELECT mechanic_id, AVG(rating) as avg_rating
FROM customer_feedback
JOIN repair_orders ON customer_feedback.repair_order_id = repair_orders.id
GROUP BY mechanic_id
```

**Source Tables**: `customer_feedback`, `repair_orders`

**Columns**: `customer_feedback.rating`, `repair_orders.mechanic_id`

**Edge Cases**:
- Technicians with no feedback excluded
- Rating range 1-5
- NULL ratings excluded from average

---

### Service Type Distribution Per Technician

**Formula**:
```python
service_distribution = repair_orders[repair_orders['mechanic_id'] == X].groupby('work_type').size()
```

**Returns**: Count of jobs per work type for a specific technician

**Edge Cases**:
- Used to identify specialization patterns
- Technicians may have zero jobs in some service types

**Example** (Technician: John Smith):
```
work_type           | job_count
--------------------|----------
scheduled_service   | 15
brakes              | 10
tyres_and_wheels    | 8
diagnostics         | 5
clutch_and_gearbox  | 4
```

---

## Repeat Repair Rate

### Formula

```
Repeat Repair Rate = (Number of Vehicles with Repeat within Window / Total Vehicles Serviced) × 100

Where:
- Repeat = Follow-up repair within REPEAT_REPAIR_WINDOW_DAYS of prior repair close
- Window = Default 30 days (configurable via REPEAT_REPAIR_WINDOW_DAYS)
```

**Source Table**: `repair_orders`

**Configuration**: `REPEAT_REPAIR_WINDOW_DAYS` (default: 30)

### Algorithm

```python
# Step 1: For each vehicle, sort repair_orders by opened_on
vehicle_orders = repair_orders.sort_values(['vehicle_id', 'opened_on'])

# Step 2: For each pair of consecutive repairs on same vehicle
for i in range(len(vehicle_orders) - 1):
    prior = vehicle_orders.iloc[i]
    followup = vehicle_orders.iloc[i + 1]
    
    # Use closed_on if available, else opened_on
    prior_reference_date = prior['closed_on'] if pd.notna(prior['closed_on']) else prior['opened_on']
    
    # Step 3: Calculate gap
    gap_days = (followup['opened_on'] - prior_reference_date).days
    
    # Step 4: Check if within window
    if 0 <= gap_days <= REPEAT_REPAIR_WINDOW_DAYS:
        # Flag as repeat repair
        classify_repeat_type(prior['work_type'], followup['work_type'])

# Step 5: Calculate rate
vehicles_with_repeats = COUNT(DISTINCT vehicle_id from repeat_cases)
total_vehicles = COUNT(DISTINCT vehicle_id from repair_orders)
repeat_rate = (vehicles_with_repeats / total_vehicles) × 100
```

### Repeat Classification

| Classification | Condition | Description |
|---------------|-----------|-------------|
| **Same** | `work_type` identical | Exact same service type (e.g., "brakes" → "brakes") |
| **Related** | Fuzzy similarity ≥ 70% | Similar work types (e.g., "brakes" → "brake_pads") |
| **Different** | Fuzzy similarity < 70% | Unrelated work types (e.g., "brakes" → "oil_change") |

**Classification Logic**:
```python
from rapidfuzz.fuzz import token_sort_ratio

def classify_repeat_type(prior_work, followup_work):
    if prior_work.lower() == followup_work.lower():
        return 'Same'
    
    similarity = token_sort_ratio(prior_work, followup_work)
    if similarity >= 70:
        return 'Related'
    else:
        return 'Different'
```

### Edge Cases

- NULL `closed_on` uses `opened_on` as reference date
- Negative gap days excluded (indicates data quality issue)
- Single-visit vehicles cannot have repeats
- Multi-visit vehicles may have multiple repeat pairs

### Worked Example

**Scenario**: 10 vehicles dataset, 30-day window

| Vehicle ID | Repair History | Gap (days) | Repeat? | Classification |
|-----------|----------------|-----------|---------|----------------|
| 1 | Single visit | - | No | - |
| 2 | Visit 1, Visit 2 | 15 | Yes | Same |
| 3 | Visit 1, Visit 2 | 25 | Yes | Different |
| 4 | Single visit | - | No | - |
| 5 | Visit 1, Visit 2 | 45 | No | (outside window) |
| 6-10 | Single visit each | - | No | - |

**Calculation**:
```
Vehicles with repeats within window = 2 (vehicles 2 and 3)
Total vehicles serviced = 10
Repeat Repair Rate = (2 / 10) × 100 = 20%
```

---

## Customer Feedback Aggregations

### Overall Rating

**Formula**:
```
Overall Rating = AVG(rating) FROM customer_feedback
```

**Source Table**: `customer_feedback`

**Scale**: 1-5 stars

---

### Sentiment Distribution

**Formula**:
```
Sentiment Counts = COUNT(*) FROM customer_feedback GROUP BY sentiment_label
```

**Source Table**: `customer_feedback`

**Columns**: `sentiment_label` (positive/negative/neutral)

**Edge Cases**:
- Uses pre-labeled `sentiment_label` column
- NULL labels excluded
- Distribution shown as counts or percentages

**Example**:
```
sentiment_label | count | percentage
----------------|-------|------------
positive        | 180   | 72%
neutral         | 50    | 20%
negative        | 20    | 8%
```

---

### Rating Distribution

**Formula**:
```
Rating Counts = COUNT(*) FROM customer_feedback GROUP BY rating
```

**Returns**: Count of feedback per rating (1-5)

**Example**:
```
rating | count
-------|------
5      | 100
4      | 80
3      | 50
2      | 15
1      | 5
```

---

### Average Rating by Service Type

**Formula**:
```sql
SELECT service_type, AVG(rating) as avg_rating
FROM customer_feedback
GROUP BY service_type
```

**Source Table**: `customer_feedback`

**Columns**: `service_type`, `rating`

**Example**:
```
service_type        | avg_rating
--------------------|------------
scheduled_service   | 4.5
brakes              | 4.2
tyres_and_wheels    | 4.6
diagnostics         | 3.8
```

---

### Monthly Trend

**Formula**:
```sql
SELECT strftime('%Y-%m', feedback_date) as month, AVG(rating) as avg_rating
FROM customer_feedback
GROUP BY month
ORDER BY month
```

**Pandas Implementation**:
```python
feedback['month'] = feedback['feedback_date'].dt.to_period('M').dt.to_timestamp()
monthly_trend = feedback.groupby('month')['rating'].mean()
```

**Returns**: Time series of average ratings per month

**Example**:
```
month      | avg_rating
-----------|------------
2024-01    | 4.1
2024-02    | 4.3
2024-03    | 4.0
2024-04    | 4.5
```

---

## Operating Hours Assumptions

All bay utilization and availability calculations depend on these configurable parameters:

| Parameter | Default | Config Variable | Description |
|-----------|---------|-----------------|-------------|
| Hours per day | 8 | `OPERATING_HOURS_PER_DAY` | Workshop operating hours each working day |
| Days per week | 5 | `OPERATING_DAYS_PER_WEEK` | Number of operating days in a standard week |

### Available Hours Calculation

```
Available Hours per Bay = (Calendar Days / 7) × OPERATING_DAYS_PER_WEEK × OPERATING_HOURS_PER_DAY
```

### Examples

**Standard month (30 days, 5-day week, 8-hour day)**:
```
Working days = (30 / 7) × 5 = 21.43 days
Available hours = 21.43 × 8 = 171.43 hours per bay
```

**7-day operation (30 days, 7-day week, 10-hour day)**:
```
Working days = (30 / 7) × 7 = 30 days
Available hours = 30 × 10 = 300 hours per bay
```

**Single week (7 days, 6-day week, 8-hour day)**:
```
Working days = (7 / 7) × 6 = 6 days
Available hours = 6 × 8 = 48 hours per bay
```

---

## Example Calculations with Real Numbers

### Bay Utilization (30-Day Month)

**Scenario**:
- Date range: 2024-03-01 to 2024-03-30 (30 days)
- Operating config: 8 hours/day, 5 days/week
- Bay: "General Service"
- Occupied hours (from database): 125 hours

**Calculation**:
```
Days in range = 30
Working days = (30 / 7) × 5 = 21.43 days
Available hours = 21.43 × 8 = 171.43 hours
Occupied hours = 125 hours
Utilization % = (125 / 171.43) × 100 = 72.9%
```

---

### Repeat Repair Rate (Sample Dataset)

**Scenario**: 10 vehicles with repair history

| Vehicle | Repairs | Gap (days) | Classification | In Window? |
|---------|---------|------------|----------------|------------|
| V1 | 1 repair | - | - | - |
| V2 | 2 repairs | 10 days | Same | Yes |
| V3 | 2 repairs | 45 days | - | No |
| V4 | 3 repairs | 20, 15 days | Related, Same | Yes, Yes |
| V5 | 1 repair | - | - | - |
| V6-V10 | 1 repair each | - | - | - |

**Calculation**:
```
Vehicles with repeats within 30-day window = 2 (V2, V4)
Total vehicles = 10
Repeat Repair Rate = (2 / 10) × 100 = 20%

Breakdown by classification:
- Same: 2 cases
- Related: 1 case
- Different: 0 cases
Total repeat cases: 3 (V4 has 2 repeat pairs)
```

---

### Average Turnaround (5 Sample Jobs)

| Job ID | Opened | Closed | Turnaround (days) |
|--------|--------|--------|-------------------|
| 101 | 2024-01-10 | 2024-01-12 | 2.0 |
| 102 | 2024-01-15 | 2024-01-18 | 3.0 |
| 103 | 2024-01-20 | 2024-01-25 | 5.0 |
| 104 | 2024-01-22 | 2024-01-23 | 1.0 |
| 105 | 2024-01-25 | NULL | (excluded) |

**Calculation**:
```
Sum = 2.0 + 3.0 + 5.0 + 1.0 = 11.0 days
Count = 4 (Job 105 excluded due to NULL closed_on)
Mean = 11.0 / 4 = 2.75 days
Median = (2.0 + 3.0) / 2 = 2.5 days
Min = 1.0 days
Max = 5.0 days
```

---

**All formulas verified against implementation in `services/` modules. Edge case handling documented from actual code behavior.**
