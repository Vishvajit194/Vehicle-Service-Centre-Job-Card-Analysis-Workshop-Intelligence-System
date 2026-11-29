"""
Configuration management for Workshop Intelligence System.

This module handles all application configuration including database paths,
thresholds, and operational parameters.
"""

import os
from pathlib import Path
from dotenv import load_dotenv

# Load environment variables from .env file if it exists
load_dotenv()

# Project root directory (parent of backend/)
PROJECT_ROOT = Path(__file__).parent.parent

# Database Configuration
DATABASE_PATH = os.getenv('DATABASE_PATH', 'vehicle_service_centre_analytics.db')

# Handle both relative and absolute paths
_db_path = Path(DATABASE_PATH)
if _db_path.is_absolute():
    # Use absolute path directly
    DATABASE_FULL_PATH = _db_path
else:
    # Relative path: resolve from PROJECT_ROOT/database/
    DATABASE_FULL_PATH = PROJECT_ROOT / 'database' / DATABASE_PATH

# Application Configuration
APP_TITLE = os.getenv('APP_TITLE', 'Workshop Intelligence System')
APP_ICON = os.getenv('APP_ICON', '🔧')

# Bay Utilization Settings
OPERATING_HOURS_PER_DAY = int(os.getenv('OPERATING_HOURS_PER_DAY', 8))
OPERATING_DAYS_PER_WEEK = int(os.getenv('OPERATING_DAYS_PER_WEEK', 5))

# Parts Matching Engine Configuration
MATCHING_WEIGHTS = {
    'vehicle_match': 40,
    'date_proximity': 25,
    'technician_match': 15,
    'part_relevance': 20
}

# Confidence thresholds for parts matching (0-100 scale)
CONFIDENCE_THRESHOLDS = {
    'high': int(os.getenv('CONFIDENCE_THRESHOLD_HIGH', 90)),
    'medium': int(os.getenv('CONFIDENCE_THRESHOLD_MEDIUM', 70))
}

# Labour Matching Engine Configuration
# IMPORTANT: labour_entries table has NO date/timestamp columns (confirmed via schema inspection)
# This prevents date_proximity matching since we cannot determine when a labour entry was created
# Without temporal information, we cannot apply date-based candidate filtering
# Original spec: technician=25, operation=25, service_type=20, date_proximity=15, description=15
# Adjusted to remove date_proximity (not feasible) and allocate its weight proportionally:
LABOUR_MATCHING_WEIGHTS = {
    'technician_match': 25,
    'operation_code_match': 25,
    'service_type_match': 20,
    'date_proximity': 15,  # Reserved but not used (no date field in labour_entries)
    'description_similarity': 15
}

# Labour matching confidence thresholds
# Adjusted because labour_entries table has no date/timestamp field,
# making date_proximity weight (15 points) unreachable, reducing max achievable score to 85
LABOUR_MATCHING_THRESHOLDS = {
    'high': 80,
    'medium': 60
}

# Labour candidate filtering configuration
# Limits candidate pool to jobs within a date window to improve performance
# Since labour_entries lack timestamps, we filter repair_orders by their opened_on date
LABOUR_MATCHING_DATE_WINDOW_DAYS = int(os.getenv('LABOUR_MATCHING_DATE_WINDOW_DAYS', 90))

# Repeat Repair Detection
REPEAT_REPAIR_WINDOW_DAYS = int(os.getenv('REPEAT_REPAIR_WINDOW_DAYS', 30))

# Debug Mode
DEBUG = os.getenv('DEBUG', 'False').lower() == 'true'

# Service Type Keywords for Part Relevance Matching
# Maps service types to relevant part keywords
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

# UI Theme Configuration
UI_CONFIG = {
    'primary_color': '#1f77b4',
    'background_color': '#ffffff',
    'secondary_background_color': '#f0f2f6',
    'text_color': '#262730',
    'font': 'sans-serif'
}

def validate_config():
    """
    Validate that the configuration is correct.
    Raises ValueError if configuration is invalid.
    """
    if not DATABASE_FULL_PATH.exists():
        raise FileNotFoundError(
            f"Database file not found at: {DATABASE_FULL_PATH}\n"
            f"Please ensure the database file exists or update DATABASE_PATH in .env"
        )
    
    if OPERATING_HOURS_PER_DAY <= 0 or OPERATING_HOURS_PER_DAY > 24:
        raise ValueError("OPERATING_HOURS_PER_DAY must be between 1 and 24")
    
    if OPERATING_DAYS_PER_WEEK <= 0 or OPERATING_DAYS_PER_WEEK > 7:
        raise ValueError("OPERATING_DAYS_PER_WEEK must be between 1 and 7")
    
    if not (0 <= CONFIDENCE_THRESHOLDS['medium'] <= CONFIDENCE_THRESHOLDS['high'] <= 100):
        raise ValueError("Confidence thresholds must be between 0-100 and medium <= high")
    
    if REPEAT_REPAIR_WINDOW_DAYS <= 0:
        raise ValueError("REPEAT_REPAIR_WINDOW_DAYS must be positive")
    
    if LABOUR_MATCHING_DATE_WINDOW_DAYS <= 0:
        raise ValueError("LABOUR_MATCHING_DATE_WINDOW_DAYS must be positive")
    
    # Validate matching weights sum to 100
    total_weight = sum(MATCHING_WEIGHTS.values())
    if total_weight != 100:
        raise ValueError(f"MATCHING_WEIGHTS must sum to 100, currently sums to {total_weight}")
    
    # Validate labour matching weights sum to 100
    total_labour_weight = sum(LABOUR_MATCHING_WEIGHTS.values())
    if total_labour_weight != 100:
        raise ValueError(f"LABOUR_MATCHING_WEIGHTS must sum to 100, currently sums to {total_labour_weight}")

# Note: Configuration validation moved to app.py to allow graceful error handling in Streamlit UI
# validate_config() should be called explicitly after imports in app.py

if __name__ == '__main__':
    # Test configuration when run directly
    try:
        validate_config()
        print("✅ Configuration is valid")
        print(f"Database: {DATABASE_FULL_PATH}")
        print(f"Operating hours: {OPERATING_HOURS_PER_DAY}h/day, {OPERATING_DAYS_PER_WEEK} days/week")
        print(f"Confidence thresholds: High={CONFIDENCE_THRESHOLDS['high']}, Medium={CONFIDENCE_THRESHOLDS['medium']}")
        print(f"Matching weights: {MATCHING_WEIGHTS}")
    except Exception as e:
        print(f"❌ Configuration error: {e}")
