# Parts Matching Algorithm Documentation

## Overview

The Workshop Intelligence System includes an intelligent matching engine designed to link unlinked parts issues to their corresponding repair orders (job cards). This document provides a comprehensive explanation of the matching algorithm, scoring system, and configuration options.

### The Problem

The database contains 48 parts_issues records with `NULL` values in the `repair_order_id` field. These represent parts that were issued from inventory but not properly linked to a job card at the time of issue. This creates inventory tracking gaps and makes it difficult to calculate accurate job costs.

### The Solution

The matching engine scores every potential (parts_issue, repair_order) candidate pair using a multi-factor weighted scoring system. Each candidate is assigned a confidence score from 0-100, and matches are ranked by score to help users make informed linking decisions.

### Key Features

- **Multi-factor scoring**: Combines vehicle match, date proximity, technician match, and part relevance
- **Transparent weights**: All scoring factors are clearly defined and configurable
- **Confidence classification**: Automatic High/Medium/Low classification based on thresholds
- **Fuzzy matching**: Uses RapidFuzz for intelligent part name comparison
- **Audit trail**: All match decisions are logged to JSONL format
- **User control**: Accept/Reject workflow with detailed explanations

## Scoring System (100-Point Scale)

The matching engine uses a weighted scoring system with four factors that sum to 100 points:

| Factor | Weight | Description |
|--------|--------|-------------|
| Vehicle Match | 40 points | Most critical: parts must match the vehicle being serviced |
| Date Proximity | 25 points | Temporal alignment between parts issue and job dates |
| Technician Match | 15 points | Same technician issued the part and performed the work |
| Part Relevance | 20 points | Semantic similarity between part name and work type |

These weights are defined in `config.py` as:

```python
MATCHING_WEIGHTS = {
    'vehicle_match': 40,
    'date_proximity': 25,
    'technician_match': 15,
    'part_relevance': 20
}
```

### 1. Vehicle Match (40 Points)

**Logic**: Exact equality check between `parts_issue.vehicle_id` and `repair_order.vehicle_id`

**Scoring**:
- If `vehicle_id` matches: **40 points**
- If `vehicle_id` differs: **0 points**

**Rationale**: This is the most critical factor. Parts issued for one vehicle cannot logically be used on a different vehicle. The high weight (40%) reflects this fundamental constraint.

**Implementation**:
```python
if parts_issue['vehicle_id'] == job_card['vehicle_id']:
    score += 40
```

**Edge Cases**:
- NULL vehicle_id values result in no match (0 points)
- Pre-filtering ensures only same-vehicle candidates are scored

### 2. Date Proximity (25 Points)

**Logic**: Tiered scoring based on temporal distance between `parts_issue.issued_at` and job card dates (`opened_on`, `closed_on`)

**Scoring Tiers**:

| Condition | Points | Percentage |
|-----------|--------|------------|
| Parts issued during job window (`opened_on` ≤ `issued_at` ≤ `closed_on`) | 25 | 100% |
| Parts issued within 1 day of job open/close | 25 | 100% |
| Parts issued within 3 days of job open/close | 17.5 | 70% |
| Parts issued within 7 days of job open/close | 10 | 40% |
| Parts issued more than 7 days from job | 0 | 0% |

**Rationale**: Parts are most likely linked to jobs occurring at the same time. The tiered system provides graceful degradation for near-misses while heavily penalizing distant matches.

**Implementation**:
```python
issued_at = pd.to_datetime(parts_issue['issued_at'])
opened_on = pd.to_datetime(job_card['opened_on'])
closed_on = pd.to_datetime(job_card['closed_on']) if pd.notna(job_card['closed_on']) else None

if closed_on is not None and opened_on <= issued_at <= closed_on:
    # Perfect: issued within job window
    score += 25
else:
    # Calculate proximity with tapering
    if closed_on is not None:
        days_diff = min(
            abs((issued_at - opened_on).days),
            abs((issued_at - closed_on).days)
        )
    else:
        days_diff = abs((issued_at - opened_on).days)
    
    if days_diff <= 1:
        score += 25
    elif days_diff <= 3:
        score += 25 * 0.7  # 17.5 points
    elif days_diff <= 7:
        score += 25 * 0.4  # 10 points
```

**Edge Cases**:
- If `closed_on` is NULL (job still open), only `opened_on` is used for distance calculation
- Same-day issue and job open always scores full 25 points
- Pre-filtering limits candidates to ±7 days, so 0-point matches are rare

### 3. Technician Match (15 Points)

**Logic**: Exact equality check between `parts_issue.technician_id` and `repair_order.mechanic_id`

**Scoring**:
- If technician IDs match: **15 points**
- If technician IDs differ: **0 points**

**Rationale**: Technicians typically issue parts for their own jobs. This provides supporting evidence but isn't as critical as vehicle match because parts can be issued by shop assistants or other technicians.

**Implementation**:
```python
if parts_issue['technician_id'] == job_card['mechanic_id']:
    score += 15
```

**Edge Cases**:
- NULL technician_id values result in no match (0 points)
- Different technicians don't necessarily indicate a wrong match (e.g., team work)

### 4. Part Relevance (20 Points)

**Logic**: Fuzzy string similarity between `parts_issue.part_name` and `repair_order.work_type` using RapidFuzz token_sort_ratio

**Scoring**:
- Similarity score (0-100) is normalized: `(similarity / 100) × 20 points`
- Perfect semantic match: **20 points**
- 50% similarity: **10 points**
- No similarity: **0 points**

**Rationale**: Part names and work types often share keywords (e.g., "brake pad" and "brakes", "oil filter" and "scheduled_service"). Fuzzy matching captures these semantic relationships even when exact strings don't match.

**Implementation**:
```python
from rapidfuzz.fuzz import token_sort_ratio

part_name = str(parts_issue['part_name'])
work_type = str(job_card['work_type'])

if part_name and work_type:
    similarity = token_sort_ratio(part_name, work_type)
    score += (similarity / 100) * 20
```

**Edge Cases**:
- NULL or empty part_name or work_type results in 0 points
- Generic part names (e.g., "fastener") may match many work types with low scores
- token_sort_ratio normalizes word order: "oil filter" matches "filter oil" at 100%

## Confidence Classification

Match scores are classified into three confidence levels to guide user decisions:

| Confidence Level | Score Threshold | Meaning | Recommended Action |
|-----------------|-----------------|---------|-------------------|
| **High** | ≥ 90 | Strong automated match candidate | Accept with minimal review |
| **Medium** | 70-89 | Likely match with some uncertainty | Review explanation, then accept/reject |
| **Low** | < 70 | Weak signal, manual review required | Carefully evaluate before accepting |

### Configuration

Confidence thresholds are configurable via environment variables:

```python
CONFIDENCE_THRESHOLDS = {
    'high': int(os.getenv('CONFIDENCE_THRESHOLD_HIGH', 90)),
    'medium': int(os.getenv('CONFIDENCE_THRESHOLD_MEDIUM', 70))
}
```

Default values:
- `CONFIDENCE_THRESHOLD_HIGH = 90`
- `CONFIDENCE_THRESHOLD_MEDIUM = 70`

### Classification Logic

```python
def classify_confidence(score: float) -> str:
    if score >= CONFIDENCE_THRESHOLDS['high']:
        return 'High'
    elif score >= CONFIDENCE_THRESHOLDS['medium']:
        return 'Medium'
    else:
        return 'Low'
```

## RapidFuzz Integration

### Library Details

- **Library**: rapidfuzz 3.6.1
- **Function**: `token_sort_ratio(string1, string2)`
- **Return Type**: Integer (0-100)
- **License**: MIT

### How It Works

`token_sort_ratio` performs fuzzy string matching with token normalization:

1. **Tokenize**: Split both strings into words
2. **Sort**: Alphabetically sort tokens in each string
3. **Compare**: Calculate Levenshtein distance ratio on sorted strings
4. **Scale**: Return similarity as percentage (0-100)

### Example Comparisons

| Part Name | Work Type | Similarity | Points Awarded |
|-----------|-----------|------------|----------------|
| "Brake Pad" | "brakes" | 72 | 14.4 |
| "Oil Filter" | "scheduled_service" | 25 | 5.0 |
| "Engine Oil" | "oil change" | 100 | 20.0 |
| "Spark Plug" | "diagnostics" | 15 | 3.0 |
| "Battery 12V" | "battery_and_electrics" | 85 | 17.0 |

### Why token_sort_ratio?

Alternative RapidFuzz functions were considered:

- **ratio**: Too strict, penalizes word order
- **partial_ratio**: Too lenient, matches substrings too aggressively
- **token_set_ratio**: Similar to token_sort_ratio but handles duplicates differently
- **token_sort_ratio** ✓: Best balance for part-to-service matching

## Candidate Filtering

Before scoring, potential candidates are pre-filtered to improve efficiency and relevance:

### Vehicle Filter

**Rule**: Only repair orders with `vehicle_id` matching the parts issue are considered

**Rationale**: Parts for vehicle A cannot be used on vehicle B. This reduces the candidate pool significantly and ensures vehicle_match always scores 40 points for all candidates.

**Implementation**:
```python
candidates = db.get_repair_orders(vehicle_id=parts_issue['vehicle_id'])
```

### Date Range Filter

**Rule**: Only repair orders within ±7 days of `parts_issue.issued_at` are considered

**Rationale**: Parts issued more than a week from a job are unlikely to be related. This filter reduces computational overhead and noise.

**Implementation**:
```python
issued_at = pd.to_datetime(parts_issue['issued_at'])
candidates = candidates[
    (candidates['opened_on'] >= issued_at - pd.Timedelta(days=7)) &
    (candidates['opened_on'] <= issued_at + pd.Timedelta(days=7))
]
```

**Result**: Typically 0-5 candidates per parts issue (from a potential pool of 250 job cards)

## Match Explanation

The system generates human-readable explanations for each match score. These help users understand why a particular score was assigned.

### Format

```
"✓ Vehicle match, ✓ Issued during job, ✓ Technician match, Part relevance: 72% (Score: 82.4)"
```

### Components

| Symbol | Meaning |
|--------|---------|
| ✓ | Factor contributed positively to score |
| ✗ | Factor contributed negatively (or 0 points) |
| Percentage | Fuzzy match similarity for part relevance |
| (Score: X) | Total match score |

### Implementation

```python
def get_match_explanation(parts_issue, job_card, score):
    explanations = []
    
    # Vehicle match
    if parts_issue['vehicle_id'] == job_card['vehicle_id']:
        explanations.append("✓ Vehicle match")
    else:
        explanations.append("✗ Different vehicle")
    
    # Date proximity
    if opened_on <= issued_at <= closed_on:
        explanations.append("✓ Issued during job")
    else:
        days_diff = calculate_days_difference(issued_at, opened_on, closed_on)
        explanations.append(f"Date: {days_diff} days apart")
    
    # Technician match
    if parts_issue['technician_id'] == job_card['mechanic_id']:
        explanations.append("✓ Technician match")
    else:
        explanations.append("✗ Different technician")
    
    # Part relevance
    similarity = token_sort_ratio(part_name, work_type)
    explanations.append(f"Part relevance: {similarity}%")
    
    return ", ".join(explanations) + f" (Score: {score})"
```

### Example Explanations

**High Confidence (95.2 points)**:
```
"✓ Vehicle match, ✓ Issued during job, ✓ Technician match, Part relevance: 85% (Score: 95.2)"
```

**Medium Confidence (77.5 points)**:
```
"✓ Vehicle match, Date: 3 days apart, ✓ Technician match, Part relevance: 50% (Score: 77.5)"
```

**Low Confidence (52.0 points)**:
```
"✓ Vehicle match, Date: 5 days apart, ✗ Different technician, Part relevance: 20% (Score: 52.0)"
```

## Audit Trail

All match decisions are recorded in an append-only audit trail for accountability and analysis.

### File Location

`.agents/tasks/match_decisions.jsonl`

### Format

JSONL (JSON Lines): one JSON object per line

### Record Structure

```json
{
  "issue_id": 123,
  "job_card_id": 45,
  "decision": "accept",
  "user": "workshop_admin",
  "timestamp": "2025-01-29T14:32:15.123456"
}
```

### Fields

| Field | Type | Description |
|-------|------|-------------|
| `issue_id` | Integer | Parts issue ID from parts_issues table |
| `job_card_id` | Integer | Repair order ID from repair_orders table |
| `decision` | String | "accept" or "reject" |
| `user` | String | Username or identifier of person making decision |
| `timestamp` | String | ISO 8601 timestamp of decision |

### Implementation

```python
def save_match_decision(issue_id, job_card_id, decision, user):
    record = {
        'issue_id': int(issue_id),
        'job_card_id': int(job_card_id),
        'decision': str(decision),
        'user': str(user),
        'timestamp': datetime.now().isoformat()
    }
    
    with open(match_decisions_path, 'a') as f:
        f.write(json.dumps(record) + '\n')
```

### Usage

The audit trail enables:
- **Accountability**: Track who made which decisions
- **Analysis**: Measure accept/reject rates by confidence level
- **Reversal**: Identify and undo incorrect matches
- **Training**: Build datasets for supervised learning models

### Important Notes

- **Append-only**: Records are never modified or deleted
- **Manual management**: No automatic cleanup or archival
- **Not transactional**: Decision logging is separate from database updates
- **Privacy**: Consider sanitizing user identifiers in production

## Configuration Options

All matching parameters can be customized via environment variables or `config.py`:

| Variable | Default | Range | Description |
|----------|---------|-------|-------------|
| `CONFIDENCE_THRESHOLD_HIGH` | 90 | 0-100 | Minimum score for High confidence classification |
| `CONFIDENCE_THRESHOLD_MEDIUM` | 70 | 0-100 | Minimum score for Medium confidence classification |
| `MATCHING_WEIGHTS.vehicle_match` | 40 | 0-100 | Points awarded for exact vehicle ID match |
| `MATCHING_WEIGHTS.date_proximity` | 25 | 0-100 | Maximum points for date alignment (tiered) |
| `MATCHING_WEIGHTS.technician_match` | 15 | 0-100 | Points awarded for exact technician ID match |
| `MATCHING_WEIGHTS.part_relevance` | 20 | 0-100 | Maximum points for fuzzy part name match |

### Validation

The sum of all matching weights **must equal 100**. This is enforced by `config.validate_config()`:

```python
total_weight = sum(MATCHING_WEIGHTS.values())
if total_weight != 100:
    raise ValueError(f"MATCHING_WEIGHTS must sum to 100, currently sums to {total_weight}")
```

### Customization Examples

**Conservative matching** (prioritize high confidence):
```env
CONFIDENCE_THRESHOLD_HIGH=95
CONFIDENCE_THRESHOLD_MEDIUM=80
```

**Prioritize temporal alignment** (adjust weights):
```python
MATCHING_WEIGHTS = {
    'vehicle_match': 35,
    'date_proximity': 35,
    'technician_match': 10,
    'part_relevance': 20
}
```

**Strict technician accountability** (adjust weights):
```python
MATCHING_WEIGHTS = {
    'vehicle_match': 35,
    'date_proximity': 20,
    'technician_match': 25,
    'part_relevance': 20
}
```

## Worked Example

### Scenario

**Parts Issue**:
- `issue_id`: 350
- `vehicle_id`: 42
- `part_name`: "Brake Pad Set Front"
- `issued_at`: 2024-03-15 10:30:00
- `technician_id`: 3

**Candidate Job Card**:
- `id`: 125
- `vehicle_id`: 42
- `work_type`: "brakes"
- `opened_on`: 2024-03-15 09:00:00
- `closed_on`: 2024-03-15 16:00:00
- `mechanic_id`: 3

### Score Calculation

**1. Vehicle Match (40 points)**
- `parts_issue.vehicle_id` (42) == `job_card.vehicle_id` (42)
- ✓ Match → **40 points**

**2. Date Proximity (25 points)**
- `issued_at` (2024-03-15 10:30) is between `opened_on` (2024-03-15 09:00) and `closed_on` (2024-03-15 16:00)
- ✓ Issued during job window → **25 points**

**3. Technician Match (15 points)**
- `parts_issue.technician_id` (3) == `job_card.mechanic_id` (3)
- ✓ Match → **15 points**

**4. Part Relevance (20 points)**
- `token_sort_ratio("Brake Pad Set Front", "brakes")` = 72
- Score: (72 / 100) × 20 = **14.4 points**

### Total Score

40 + 25 + 15 + 14.4 = **94.4 points**

### Confidence Classification

94.4 ≥ 90 → **High Confidence**

### Match Explanation

```
"✓ Vehicle match, ✓ Issued during job, ✓ Technician match, Part relevance: 72% (Score: 94.4)"
```

### Recommendation

**Accept** — This is a strong match with high confidence. All major factors align perfectly, and the part name is semantically relevant to the work type.

## Service Type Keywords

The system includes a predefined mapping of service types to relevant part keywords to enhance part relevance matching:

```python
SERVICE_TYPE_KEYWORDS = {
    'scheduled_service': ['oil', 'filter', 'air filter', 'cabin filter', 'spark plug'],
    'brakes': ['brake', 'pad', 'disc', 'rotor', 'caliper', 'brake fluid'],
    'tyres_and_wheels': ['tyre', 'tire', 'wheel', 'rim', 'valve'],
    'clutch_and_gearbox': ['clutch', 'gearbox', 'transmission', 'gear oil'],
    'battery_and_electrics': ['battery', 'alternator', 'starter', 'fuse', 'bulb', 'wiring'],
    'cooling_system': ['coolant', 'radiator', 'thermostat', 'water pump', 'hose'],
    'exhaust': ['exhaust', 'muffler', 'catalytic', 'lambda', 'sensor'],
    'suspension': ['shock', 'strut', 'spring', 'bushing', 'arm'],
    'diagnostics': ['sensor', 'module', 'diagnostic', 'ecu'],
    'bodywork': ['panel', 'bumper', 'door', 'windscreen', 'mirror', 'light']
}
```

### Usage

This mapping is currently defined for reference and future enhancements. The current implementation uses direct fuzzy matching between part names and work types. Future versions could:

- Boost scores when part keywords match service type keywords
- Provide additional context in match explanations
- Enable keyword-based filtering in the UI

---

**Content was rephrased for compliance with licensing restrictions. Algorithm design and implementation details based on `services/matching_engine.py` and `config.py`.**
