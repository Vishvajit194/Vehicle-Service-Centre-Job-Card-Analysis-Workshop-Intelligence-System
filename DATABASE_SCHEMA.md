# Database Schema Documentation

This document provides comprehensive documentation of the database schema for the Workshop Intelligence System. The database contains 14 tables covering customer management, vehicle service records, parts inventory, technician assignments, bay utilization, and customer feedback.

## Database Overview

**Type**: SQLite  
**File**: `vehicle_service_centre_analytics.db`  
**Tables**: 14  
**Total Records**: ~2,500+  
**Date Range**: 2023-02-05 to 2025-05-19

### Table Categories

- **Core Business Tables** (7): Original service centre operational data
- **Synthetic Supplementary Tables** (7): Programmatically generated for analytics enhancement

## Core Business Tables

### 1. customers

**Purpose**: Customer master data

**Row Count**: 60

**Columns**:

| Column | Type | Nullable | Description |
|--------|------|----------|-------------|
| `id` | INTEGER | No | Primary key, unique customer identifier |
| `first_name` | TEXT | No | Customer first name |
| `last_name` | TEXT | No | Customer last name |
| `email` | TEXT | Yes | Email address for contact and invoicing |
| `phone` | TEXT | Yes | Phone number for appointment reminders |
| `city` | TEXT | Yes | City of residence |

**Important Notes**:
- 60 unique customers in the system
- All customers have at least one vehicle registered
- Email and phone may be NULL for some legacy records
- Used for customer identification and communication

**Sample Data**:
```
id | first_name | last_name | email              | phone        | city
---|------------|-----------|--------------------|--------------|---------
1  | John       | Smith     | john@example.com   | 555-0101     | Mumbai
2  | Jane       | Doe       | jane@example.com   | 555-0102     | Delhi
```

---

### 2. vehicles

**Purpose**: Vehicle registry with ownership linkage

**Row Count**: 91

**Columns**:

| Column | Type | Nullable | Description |
|--------|------|----------|-------------|
| `id` | INTEGER | No | Primary key, unique vehicle identifier |
| `customer_id` | INTEGER | No | Foreign key to customers(id) |
| `make_model` | TEXT | No | Vehicle manufacturer and model (e.g., "Honda Civic") |
| `plate` | TEXT | No | License plate number (unique identifier) |
| `vin` | TEXT | Yes | Vehicle Identification Number (17 characters) |
| `model_year` | INTEGER | Yes | Manufacturing year |
| `fuel` | TEXT | Yes | Fuel type (petrol, diesel, electric, hybrid) |
| `first_seen_on` | TEXT | Yes | Date vehicle first registered in system (YYYY-MM-DD) |
| `km_at_registration` | INTEGER | Yes | Odometer reading at first registration (km) |

**Important Notes**:
- 91 vehicles registered across 60 customers
- Some customers own multiple vehicles
- `plate` is the primary business identifier
- VIN may be NULL for older records
- Date stored as TEXT in ISO format

**Sample Data**:
```
id | customer_id | make_model  | plate      | model_year | fuel    | first_seen_on
---|-------------|-------------|------------|------------|---------|---------------
1  | 1           | Honda Civic | MH01AB1234 | 2018       | petrol  | 2023-02-05
2  | 1           | Toyota Vios | MH02CD5678 | 2020       | diesel  | 2023-03-15
```

---

### 3. mechanics

**Purpose**: Technician master data

**Row Count**: 6

**Columns**:

| Column | Type | Nullable | Description |
|--------|------|----------|-------------|
| `id` | INTEGER | No | Primary key, unique mechanic identifier |
| `first_name` | TEXT | No | Technician first name |
| `last_name` | TEXT | No | Technician last name |
| `workshop` | TEXT | Yes | Workshop location or section assignment |
| `grade` | TEXT | Yes | Skill level: "master" or "senior" |
| `hourly_rate` | REAL | Yes | Labour billing rate (₹/hour) |

**Important Notes**:
- 6 technicians across various skill grades
- Hourly rates: ₹68, ₹78, ₹88, ₹98 depending on grade
- Used for job assignment and productivity tracking
- Full name construction: `first_name || ' ' || last_name`

**Sample Data**:
```
id | first_name | last_name | workshop | grade  | hourly_rate
---|------------|-----------|----------|--------|-------------
1  | Rajesh     | Kumar     | Main     | master | 98
2  | Amit       | Singh     | Main     | senior | 88
```

---

### 4. parts

**Purpose**: Parts catalog with pricing

**Row Count**: 20

**Columns**:

| Column | Type | Nullable | Description |
|--------|------|----------|-------------|
| `id` | INTEGER | No | Primary key, unique part identifier |
| `part_no` | TEXT | No | Part number (SKU or manufacturer code) |
| `catalogue` | TEXT | Yes | Catalog reference or supplier |
| `name` | TEXT | No | Part description (e.g., "Brake Pad Set Front") |
| `unit_price` | REAL | No | Price per unit (₹) |

**Important Notes**:
- 20 different parts in inventory
- Part numbers are unique identifiers for ordering
- Prices may change over time (snapshot at time of use)
- Used in `order_parts` and `parts_issues` tables

**Sample Data**:
```
id | part_no   | catalogue | name                  | unit_price
---|-----------|-----------|------------------------|------------
1  | BP-F-001  | OEM       | Brake Pad Set Front   | 1500.00
2  | OF-5W30   | Mobil     | Engine Oil 5W30 (4L)  | 850.00
```

---

### 5. repair_orders

**Purpose**: Job card records for all vehicle services

**Row Count**: 250 (238 original + 12 synthetic comeback scenarios)

**Columns**:

| Column | Type | Nullable | Description |
|--------|------|----------|-------------|
| `id` | INTEGER | No | Primary key, unique job card number |
| `vehicle_id` | INTEGER | No | Foreign key to vehicles(id) |
| `customer_id` | INTEGER | No | Foreign key to customers(id) |
| `mechanic_id` | INTEGER | No | Foreign key to mechanics(id), assigned technician |
| `opened_on` | TEXT | No | Job start date/time (YYYY-MM-DD HH:MM:SS) |
| `closed_on` | TEXT | Yes | Job completion date/time (NULL if still open) |
| `work_type` | TEXT | Yes | Service category (see work types below) |
| `km_since_registration` | INTEGER | Yes | Kilometers driven since first seen |
| `odometer_km` | INTEGER | Yes | Current odometer reading (km) |
| `labour_hours` | REAL | Yes | Total labour hours for the job |
| `labour_rate` | REAL | Yes | Labour rate applied (₹/hour) |
| `labour_charge` | REAL | Yes | Total labour charge (hours × rate) |
| `record_source` | TEXT | No | "original" or "synthetic" |

**Work Types**:
- `scheduled_service` – Regular maintenance
- `brakes` – Brake system repairs
- `tyres_and_wheels` – Tire services
- `clutch_and_gearbox` – Transmission work
- `battery_and_electrics` – Electrical systems
- `cooling_system` – Radiator, coolant services
- `exhaust` – Exhaust system repairs
- `diagnostics` – Problem diagnosis

**Important Notes**:
- Primary operational table for the system
- `closed_on` NULL indicates job is still in progress (12 open jobs)
- 238 original records + 12 synthetic comeback scenarios (IDs 239-250)
- `record_source` distinguishes original from synthetic data
- Dates stored as TEXT in ISO format
- Turnaround time = `closed_on` - `opened_on`

**Sample Data**:
```
id  | vehicle_id | customer_id | mechanic_id | opened_on           | closed_on           | work_type         | record_source
----|------------|-------------|-------------|---------------------|---------------------|-------------------|---------------
1   | 15         | 8           | 2           | 2023-02-05 09:00:00 | 2023-02-05 15:30:00 | scheduled_service | original
239 | 42         | 25          | 3           | 2024-11-15 10:00:00 | 2024-11-15 14:00:00 | brakes            | synthetic
```

---

### 6. order_parts

**Purpose**: Parts consumption linked to job cards

**Row Count**: 323

**Columns**:

| Column | Type | Nullable | Description |
|--------|------|----------|-------------|
| `id` | INTEGER | No | Primary key, unique line item identifier |
| `repair_order_id` | INTEGER | No | Foreign key to repair_orders(id) |
| `part_id` | INTEGER | No | Foreign key to parts(id) |
| `quantity` | INTEGER | No | Number of units used |
| `unit_price` | REAL | No | Price per unit at time of use (₹) |
| `line_total` | REAL | No | Total line cost (quantity × unit_price) |

**Important Notes**:
- Represents parts actually consumed during job execution
- One repair order may have multiple part line items
- 323 linked parts consumption records
- Forms basis for job costing and parts inventory tracking
- Used to generate the 323 "linked" records in `parts_issues` table

**Sample Data**:
```
id  | repair_order_id | part_id | quantity | unit_price | line_total
----|-----------------|---------|----------|------------|------------
1   | 1               | 2       | 1        | 850.00     | 850.00
2   | 1               | 5       | 4        | 120.00     | 480.00
```

---

### 7. invoices

**Purpose**: Financial records and payment tracking

**Row Count**: 238

**Columns**:

| Column | Type | Nullable | Description |
|--------|------|----------|-------------|
| `id` | INTEGER | No | Primary key, unique invoice identifier |
| `repair_order_id` | INTEGER | No | Foreign key to repair_orders(id) |
| `invoice_no` | TEXT | No | Human-readable invoice number |
| `issued_on` | TEXT | No | Invoice issue date (YYYY-MM-DD) |
| `labour_charge` | REAL | No | Labour component of invoice (₹) |
| `vat_rate` | REAL | Yes | VAT/GST rate applied (percentage) |
| `status` | TEXT | Yes | Payment status (paid, pending, overdue) |
| `paid_on` | TEXT | Yes | Payment received date (NULL if unpaid) |
| `payment_method` | TEXT | Yes | Method (cash, card, upi, bank_transfer) |

**Important Notes**:
- One invoice per completed repair order
- 238 invoices for 238 completed jobs (12 open jobs have no invoice yet)
- Invoice total = labour_charge + parts_total + (VAT on total)
- Date fields stored as TEXT
- Used for financial reporting and accounts receivable

**Sample Data**:
```
id | repair_order_id | invoice_no | issued_on  | labour_charge | status | paid_on    | payment_method
---|-----------------|------------|------------|---------------|--------|------------|----------------
1  | 1               | INV-001    | 2023-02-05 | 1200.00       | paid   | 2023-02-05 | card
```

---

## Synthetic Supplementary Tables

### 8. bays

**Purpose**: Workshop bay/lift infrastructure

**Row Count**: 4

**Columns**:

| Column | Type | Nullable | Description |
|--------|------|----------|-------------|
| `bay_id` | INTEGER | No | Primary key, unique bay identifier |
| `bay_name` | TEXT | No | Bay display name |
| `bay_type` | TEXT | Yes | Bay specialization or category |
| `capacity` | INTEGER | Yes | Vehicle capacity (usually 1) |
| `is_active` | INTEGER | Yes | Active status (1 = active, 0 = inactive) |
| `record_source` | TEXT | No | Always "synthetic" |

**Bay Types**:
- General Service
- Mechanical Repair
- Electrical Diagnostics
- Body Shop

**Important Notes**:
- All 4 bays are synthetic (not from original data)
- Used for bay utilization analysis
- Each bay can typically hold 1 vehicle at a time
- All bays currently active (`is_active = 1`)

**Sample Data**:
```
bay_id | bay_name              | bay_type              | capacity | is_active | record_source
-------|----------------------|----------------------|----------|-----------|---------------
1      | Bay 1 - General      | General Service      | 1        | 1         | synthetic
2      | Bay 2 - Mechanical   | Mechanical Repair    | 1        | 1         | synthetic
```

---

### 9. bay_assignments

**Purpose**: Bay occupancy tracking for each job

**Row Count**: 250 (one per repair order)

**Columns**:

| Column | Type | Nullable | Description |
|--------|------|----------|-------------|
| `assignment_id` | INTEGER | No | Primary key, unique assignment identifier |
| `repair_order_id` | INTEGER | No | Foreign key to repair_orders(id) |
| `bay_id` | INTEGER | No | Foreign key to bays(bay_id) |
| `vehicle_id` | INTEGER | No | Foreign key to vehicles(id) |
| `technician_id` | INTEGER | No | Foreign key to mechanics(id) |
| `bay_entry_at` | TEXT | Yes | Vehicle entry timestamp (YYYY-MM-DD HH:MM:SS) |
| `bay_exit_at` | TEXT | Yes | Vehicle exit timestamp (YYYY-MM-DD HH:MM:SS) |
| `occupied_hours` | REAL | Yes | Pre-calculated: (exit - entry) in hours |
| `record_source` | TEXT | No | Always "synthetic" |
| `is_synthetic` | INTEGER | No | Always 1 |

**Important Notes**:
- One bay assignment per repair order (1:1 relationship)
- Timestamps stored as TEXT
- `occupied_hours` is pre-calculated for convenience
- Used for bay utilization percentage calculations
- Entry/exit times align with repair_order opened_on/closed_on
- All 250 records are synthetic (simulated bay usage)

**Sample Data**:
```
assignment_id | repair_order_id | bay_id | vehicle_id | bay_entry_at        | bay_exit_at         | occupied_hours
--------------|-----------------|--------|------------|---------------------|---------------------|----------------
1             | 1               | 1      | 15         | 2023-02-05 09:00:00 | 2023-02-05 15:30:00 | 6.5
```

---

### 10. labour_entries

**Purpose**: Operation-level labour breakdown for each job

**Row Count**: 501 (~2 operations per job)

**Columns**:

| Column | Type | Nullable | Description |
|--------|------|----------|-------------|
| `labour_entry_id` | INTEGER | No | Primary key, unique labour entry identifier |
| `repair_order_id` | INTEGER | No | Foreign key to repair_orders(id) |
| `technician_id` | INTEGER | No | Foreign key to mechanics(id) |
| `operation_code` | TEXT | Yes | Standard operation code (e.g., "OIL-01") |
| `operation_description` | TEXT | Yes | Human-readable operation description |
| `service_type` | TEXT | Yes | Service category matching work_type |
| `hours_worked` | REAL | Yes | Actual hours spent on this operation |
| `standard_hours` | REAL | Yes | Industry standard time for operation |
| `hourly_rate` | REAL | Yes | Technician's rate (₹/hour) |
| `labour_cost` | REAL | Yes | Cost for this operation (hours × rate) |
| `record_source` | TEXT | No | Always "synthetic" |
| `is_synthetic` | INTEGER | No | Always 1 |

**Important Notes**:
- Breaks down job labour into individual operations
- One repair order typically has 2-3 labour entries
- `hours_worked` vs `standard_hours` enables efficiency analysis
- Sum of `hours_worked` per job ≈ `repair_orders.labour_hours`
- All 501 records are synthetic
- Useful for detailed productivity analysis

**Sample Data**:
```
labour_entry_id | repair_order_id | operation_code | operation_description | hours_worked | standard_hours | labour_cost
----------------|-----------------|----------------|----------------------|--------------|----------------|-------------
1               | 1               | OIL-01         | Engine oil change    | 0.5          | 0.5            | 49.00
2               | 1               | FILTER-01      | Oil filter replace   | 0.3          | 0.3            | 29.40
```

---

### 11. parts_issues

**Purpose**: Parts issue records from inventory (some unlinked)

**Row Count**: 371 (323 linked + 48 unlinked)

**Columns**:

| Column | Type | Nullable | Description |
|--------|------|----------|-------------|
| `issue_id` | INTEGER | No | Primary key, unique parts issue identifier |
| `source_order_part_id` | INTEGER | Yes | Reference to order_parts(id) if linked |
| `repair_order_id` | INTEGER | Yes | **Foreign key to repair_orders(id) – 48 are NULL** |
| `vehicle_id` | INTEGER | No | Foreign key to vehicles(id) |
| `technician_id` | INTEGER | Yes | Foreign key to mechanics(id), technician who issued part |
| `part_id` | INTEGER | No | Foreign key to parts(id) |
| `part_description` | TEXT | Yes | Part name (duplicates parts.name for convenience) |
| `quantity` | INTEGER | No | Number of units issued |
| `unit_price` | REAL | No | Price at time of issue (₹) |
| `line_total` | REAL | No | Total value (quantity × unit_price) |
| `issued_at` | TEXT | No | Timestamp of parts issue (YYYY-MM-DD HH:MM:SS) |
| `issue_reference` | TEXT | Yes | Issue slip or reference number |
| `matching_status` | TEXT | Yes | "already_linked" or "unlinked_candidate" |
| `record_source` | TEXT | No | "original" or "synthetic" |
| `is_synthetic` | INTEGER | No | 1 if synthetic, 0 if original |

**Matching Status**:
- `already_linked` (323 records): `repair_order_id` populated, links to job card
- `unlinked_candidate` (48 records): `repair_order_id` is NULL, needs matching

**Important Notes**:
- **Critical for Parts Reconciliation module**
- 48 NULL `repair_order_id` records are the matching exercise input
- These 48 have context: `vehicle_id`, `technician_id`, `part_id`, `issued_at`
- Matching engine uses this context to find candidate job cards
- 323 linked records serve as examples of correct matches
- Timestamps stored as TEXT

**Sample Data**:
```
issue_id | repair_order_id | vehicle_id | technician_id | part_id | part_description | issued_at           | matching_status
---------|-----------------|------------|---------------|---------|------------------|---------------------|------------------
1        | 1               | 15         | 2             | 2       | Engine Oil       | 2023-02-05 10:00:00 | already_linked
350      | NULL            | 42         | 3             | 1       | Brake Pad        | 2024-03-15 10:30:00 | unlinked_candidate
```

---

### 12. customer_feedback

**Purpose**: Customer satisfaction surveys with sentiment

**Row Count**: 250 (one per repair order)

**Columns**:

| Column | Type | Nullable | Description |
|--------|------|----------|-------------|
| `feedback_id` | INTEGER | No | Primary key, unique feedback identifier |
| `repair_order_id` | INTEGER | No | Foreign key to repair_orders(id) |
| `vehicle_id` | INTEGER | No | Foreign key to vehicles(id) |
| `customer_id` | INTEGER | No | Foreign key to customers(id) |
| `service_type` | TEXT | Yes | Service category (matches work_type) |
| `feedback_date` | TEXT | No | Date feedback received (YYYY-MM-DD) |
| `rating` | INTEGER | Yes | Customer rating (1-5 stars) |
| `comments` | TEXT | Yes | Free-text feedback comments |
| `sentiment_label` | TEXT | Yes | Pre-labeled: "positive", "negative", "neutral" |
| `record_source` | TEXT | No | Always "synthetic" |
| `is_synthetic` | INTEGER | No | Always 1 |

**Rating Scale**:
- 5 stars: Excellent
- 4 stars: Good
- 3 stars: Average
- 2 stars: Poor
- 1 star: Very Poor

**Important Notes**:
- One feedback record per repair order
- `sentiment_label` is pre-classified (not calculated)
- All 250 records are synthetic
- Used for Customer Feedback Analysis module
- Rating distribution provides service quality insights

**Sample Data**:
```
feedback_id | repair_order_id | rating | comments                     | sentiment_label | feedback_date
------------|-----------------|--------|------------------------------|-----------------|---------------
1           | 1               | 5      | Excellent service, very fast | positive        | 2023-02-06
50          | 50              | 2      | Took too long, not satisfied | negative        | 2023-05-20
```

---

### 13. repeat_repair_cases

**Purpose**: Ground-truth test data for repeat repair detection validation

**Row Count**: 12

**Columns**:

| Column | Type | Nullable | Description |
|--------|------|----------|-------------|
| `repeat_case_id` | INTEGER | No | Primary key, unique case identifier |
| `vehicle_id` | INTEGER | No | Foreign key to vehicles(id) |
| `prior_repair_order_id` | INTEGER | No | First repair order ID |
| `followup_repair_order_id` | INTEGER | No | Subsequent comeback repair order ID |
| `days_between` | INTEGER | Yes | Gap in days between repairs |
| `prior_work_type` | TEXT | Yes | Work type of first repair |
| `followup_work_type` | TEXT | Yes | Work type of comeback repair |
| `repeat_classification` | TEXT | Yes | "Same", "Related", or "Different" |
| `is_synthetic` | INTEGER | No | Always 1 |
| `review_note` | TEXT | Yes | Manual notes about the comeback case |

**Important Notes**:
- **For validation/testing ONLY – not input to repeat repair algorithm**
- These 12 cases explicitly link comeback scenarios
- Algorithm should detect these pairs independently from repair_orders
- `days_between` is ground truth gap
- `repeat_classification` is ground truth label
- All 12 records are synthetic test cases
- Used to validate algorithm accuracy (should match 12/12)

**Sample Data**:
```
repeat_case_id | vehicle_id | prior_repair_order_id | followup_repair_order_id | days_between | repeat_classification
---------------|------------|----------------------|--------------------------|--------------|----------------------
1              | 42         | 125                  | 239                      | 20           | Same
2              | 15         | 80                   | 240                      | 28           | Related
```

---

### 14. data_dictionary

**Purpose**: Metadata documentation for key fields

**Row Count**: 16

**Columns**:

| Column | Type | Nullable | Description |
|--------|------|----------|-------------|
| `table_name` | TEXT | No | Name of the table |
| `column_name` | TEXT | No | Name of the column |
| `description` | TEXT | Yes | Human-readable description of the field |

**Important Notes**:
- Provides supplementary documentation
- Not used by application logic
- Useful for data exploration and onboarding
- Covers key fields across multiple tables

**Sample Data**:
```
table_name    | column_name  | description
--------------|--------------|--------------------------------------------------
repair_orders | opened_on    | Date and time when job card was created
repair_orders | closed_on    | Date and time when job was completed (NULL if open)
parts_issues  | repair_order_id | Link to job card (NULL for unlinked issues)
```

---

## Entity-Relationship Diagram

```
customers (1) ────< (M) vehicles
   │
   └──────────────────┐
                      │
vehicles (1) ────< (M) repair_orders >────┤
   │                       │               │
   │                       ├────< (M) order_parts >──── (1) parts
   │                       │
   │                       ├──── (1) invoices
   │                       │
   │                       ├──── (1) customer_feedback
   │                       │
   │                       ├────< (M) labour_entries
   │                       │
   │                       └────< (M) bay_assignments >──── (1) bays
   │
   └────< (M) parts_issues >──── (1) parts
                │
                └──── (nullable FK) repair_orders


mechanics (1) ────< (M) repair_orders
   │
   ├────< (M) labour_entries
   │
   └────< (M) parts_issues


repeat_repair_cases ──── (FK) repair_orders (prior_repair_order_id)
                    └──── (FK) repair_orders (followup_repair_order_id)
```

### Key Relationships

| Parent Table | Child Table | Relationship Type | Foreign Key | Notes |
|--------------|-------------|-------------------|-------------|-------|
| customers | vehicles | 1:M | customer_id | One customer may own multiple vehicles |
| customers | repair_orders | 1:M | customer_id | One customer may have multiple service visits |
| vehicles | repair_orders | 1:M | vehicle_id | One vehicle may have multiple service visits |
| vehicles | parts_issues | 1:M | vehicle_id | Parts issued for a specific vehicle |
| mechanics | repair_orders | 1:M | mechanic_id | One technician handles multiple jobs |
| mechanics | labour_entries | 1:M | technician_id | Technician performs multiple operations |
| mechanics | parts_issues | 1:M | technician_id | Technician issues multiple parts |
| parts | order_parts | 1:M | part_id | One part type used in multiple jobs |
| parts | parts_issues | 1:M | part_id | One part type issued multiple times |
| repair_orders | order_parts | 1:M | repair_order_id | One job uses multiple parts |
| repair_orders | invoices | 1:1 | repair_order_id | One invoice per job (when completed) |
| repair_orders | customer_feedback | 1:1 | repair_order_id | One feedback per job |
| repair_orders | labour_entries | 1:M | repair_order_id | One job has multiple labour operations |
| repair_orders | bay_assignments | 1:1 | repair_order_id | One bay assignment per job |
| repair_orders | parts_issues | 1:M | repair_order_id | **48 NULL references** (unlinked) |
| bays | bay_assignments | 1:M | bay_id | One bay hosts multiple jobs over time |

---

## NULL Handling Strategies

### repair_orders.closed_on

**Strategy**: NULL means job is still open/in-progress

**Implications**:
- Excluded from turnaround time calculations
- Included in "Pending Jobs" KPI
- No invoice generated yet
- Bay assignment may still be active

**Code Pattern**:
```python
completed = repair_orders[repair_orders['closed_on'].notna()]
pending = repair_orders[repair_orders['closed_on'].isna()]
```

---

### parts_issues.repair_order_id

**Strategy**: NULL means unlinked parts issue (48 records)

**Implications**:
- Core problem for Parts Reconciliation module
- These records have context: vehicle_id, technician_id, part_id, issued_at
- Matching engine finds candidates and scores them
- User accepts/rejects suggested matches

**Code Pattern**:
```python
unlinked = parts_issues[parts_issues['repair_order_id'].isna()]
linked = parts_issues[parts_issues['repair_order_id'].notna()]
```

---

### Date Fields (Stored as TEXT)

**Strategy**: Parse with `pd.to_datetime()` with error coercion

**Fields**:
- repair_orders: `opened_on`, `closed_on`
- bay_assignments: `bay_entry_at`, `bay_exit_at`
- parts_issues: `issued_at`
- customer_feedback: `feedback_date`
- invoices: `issued_on`, `paid_on`
- vehicles: `first_seen_on`

**Code Pattern**:
```python
df['opened_on'] = pd.to_datetime(df['opened_on'], errors='coerce')
df['closed_on'] = pd.to_datetime(df['closed_on'], errors='coerce')
```

**Format**: `YYYY-MM-DD` or `YYYY-MM-DD HH:MM:SS`

---

## Record Source Flags

All supplementary tables and some core records include flags to distinguish original from synthetic data:

### record_source Column

**Values**:
- `"original"`: Sourced from actual service centre records
- `"synthetic"`: Programmatically generated for analytics

**Tables with record_source**:
- repair_orders (238 original, 12 synthetic)
- bays (all synthetic)
- bay_assignments (all synthetic)
- labour_entries (all synthetic)
- parts_issues (323 original, 48 synthetic)
- customer_feedback (all synthetic)

---

### is_synthetic Column

**Values**:
- `1`: Synthetic record
- `0`: Original record (not present in most tables, implied by record_source)

**Tables with is_synthetic**:
- bay_assignments
- labour_entries
- parts_issues
- customer_feedback
- repeat_repair_cases

**Usage**: Both flags serve the same purpose; `is_synthetic` is a boolean equivalent of `record_source`.

---

## Important Interpretation Notes

### 1. Repeat Repair Cases Table

**Critical**: The `repeat_repair_cases` table is **ground truth for validation ONLY**.

**Do NOT** use this table as input to the repeat repair detection algorithm. The algorithm must independently detect repeat repairs by analyzing the `repair_orders` table.

**Usage**:
- Validation: Check if algorithm detects the same 12 cases
- Testing: Verify correct classification (Same/Related/Different)
- Accuracy metric: Algorithm should match 12/12 cases

---

### 2. Synthetic Data Transparency

All synthetic records are clearly marked. The application does NOT hide or obfuscate the synthetic nature of the data.

**Presentation**:
- Documentation clearly states which data is synthetic
- UI does not misrepresent synthetic data as real observations
- Useful for demonstration, testing, and educational purposes

---

### 3. Unlinked Parts Context

The 48 unlinked parts issues are **intentional test data** for the matching algorithm.

**Context Provided**:
- `vehicle_id`: Which vehicle the part was for
- `technician_id`: Which technician issued the part
- `part_id`: Which part was issued
- `issued_at`: When the part was issued

**Goal**: Use this context to score and rank candidate job cards.

---

### 4. Bay Utilization Interpretation

Bay assignments and occupied hours are **simulated demonstration metrics**.

**Interpretation**:
- Shows how utilization would be calculated with real data
- Demonstrates the KPI formula and visualization
- **Not measured historical fact** from real bay sensors

**Production Requirements**:
- Real arrival/exit timestamps
- Overlapping bay validation
- Actual bay capacity constraints

---

### 5. Date Range

**Span**: 2023-02-05 to 2025-05-19

**Notes**:
- Dataset includes future dates (relative to creation time)
- Synthetic data generated to span ~2 years
- Adequate for time-series analysis and trend visualization
- Monthly aggregations show seasonality patterns

---

## Data Quality Summary

### Completeness

| Aspect | Status | Notes |
|--------|--------|-------|
| Core tables | ✓ Complete | All original 7 tables intact |
| Relationships | ✓ Valid | All foreign keys properly linked (except 48 intentional NULLs) |
| Date coverage | ✓ Adequate | ~2 years of data for trend analysis |
| NULL handling | ✓ Documented | Intentional NULLs clearly explained |

### Integrity

| Constraint | Status | Notes |
|------------|--------|-------|
| Primary keys | ✓ Unique | All PKs properly defined |
| Foreign keys | ✓ Valid | Referential integrity maintained (except 48 unlinked) |
| Data types | ✓ Consistent | Appropriate types used throughout |
| Date formats | ⚠ TEXT | Dates stored as TEXT, need parsing |

### Known Issues

1. **Date Fields as TEXT**: Not native DATE/DATETIME types. Application must parse with `pd.to_datetime()`.
2. **48 Unlinked Parts**: Intentional, not a data quality issue.
3. **12 Synthetic Comebacks**: Explicitly marked, used for testing.
4. **Bay Timestamps**: Simulated, not measured.

---

## Schema Version

**Version**: 1.0  
**Last Updated**: 2025-01-29  
**Database File**: `vehicle_service_centre_analytics.db`  
**Compatible with**: Workshop Intelligence System v1.0

---

**Schema documentation based on actual database structure verified via SQLite inspection and `DATASET_ANALYSIS.md`.**
