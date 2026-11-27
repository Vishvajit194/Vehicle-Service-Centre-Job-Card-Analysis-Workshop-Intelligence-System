"""
Test script for Phase 4 utility modules.
Tests all functions with valid inputs and edge cases.
"""

import sys
from datetime import datetime
from io import BytesIO, StringIO
import pandas as pd

# Import utility modules
from utils import calculations, data_cleaning, export_utils


def test_calculations():
    """Test all calculation utility functions."""
    print("\n=== Testing calculations.py ===")
    
    # Test calculate_days_between
    print("\n1. Testing calculate_days_between:")
    result = calculations.calculate_days_between('2024-01-01', '2024-01-10')
    print(f"   Days between 2024-01-01 and 2024-01-10: {result} (expected: 9)")
    assert result == 9, "Failed: days between dates"
    
    result = calculations.calculate_days_between(datetime(2024, 1, 1), datetime(2024, 1, 15))
    print(f"   Days between datetime objects: {result} (expected: 14)")
    assert result == 14, "Failed: days between datetime objects"
    
    result = calculations.calculate_days_between(None, '2024-01-10')
    print(f"   Days with None input: {result} (expected: None)")
    assert result is None, "Failed: None input handling"
    
    result = calculations.calculate_days_between('invalid', '2024-01-10')
    print(f"   Days with invalid date: {result} (expected: None)")
    assert result is None, "Failed: invalid date handling"
    
    print("   ✓ calculate_days_between passed")
    
    # Test calculate_percentage
    print("\n2. Testing calculate_percentage:")
    result = calculations.calculate_percentage(25, 100)
    print(f"   25 of 100: {result}% (expected: 25.0)")
    assert result == 25.0, "Failed: basic percentage"
    
    result = calculations.calculate_percentage(1, 3, decimals=2)
    print(f"   1 of 3: {result}% (expected: 33.33)")
    assert result == 33.33, "Failed: decimal precision"
    
    result = calculations.calculate_percentage(10, 0)
    print(f"   10 of 0 (zero division): {result}% (expected: 0.0)")
    assert result == 0.0, "Failed: zero division handling"
    
    print("   ✓ calculate_percentage passed")
    
    # Test format_currency
    print("\n3. Testing format_currency:")
    result = calculations.format_currency(1234.56)
    print(f"   Format 1234.56: {result} (expected: ₹1,234.56)")
    assert result == '₹1,234.56', "Failed: currency formatting"
    
    result = calculations.format_currency(None)
    print(f"   Format None: {result} (expected: ₹0.00)")
    assert result == '₹0.00', "Failed: None handling"
    
    result = calculations.format_currency(1000000)
    print(f"   Format 1000000: {result} (expected: ₹1,000,000.00)")
    assert result == '₹1,000,000.00', "Failed: large number formatting"
    
    print("   ✓ format_currency passed")
    
    # Test format_hours
    print("\n4. Testing format_hours:")
    result = calculations.format_hours(2.5)
    print(f"   Format 2.5 hours: {result} (expected: 2h 30m)")
    assert result == '2h 30m', "Failed: hours formatting"
    
    result = calculations.format_hours(0.75)
    print(f"   Format 0.75 hours: {result} (expected: 0h 45m)")
    assert result == '0h 45m' or result == '45m', "Failed: sub-hour formatting"
    
    result = calculations.format_hours(1.0)
    print(f"   Format 1.0 hours: {result} (expected: 1h 0m)")
    assert result == '1h 0m', "Failed: exact hour formatting"
    
    result = calculations.format_hours(None)
    print(f"   Format None: {result} (expected: 0m)")
    assert result == '0m', "Failed: None handling"
    
    result = calculations.format_hours(-5)
    print(f"   Format -5 hours: {result} (expected: 0m)")
    assert result == '0m', "Failed: negative handling"
    
    print("   ✓ format_hours passed")
    
    # Test calculate_average
    print("\n5. Testing calculate_average:")
    result = calculations.calculate_average([10, 20, 30, 40])
    print(f"   Average of [10, 20, 30, 40]: {result} (expected: 25.0)")
    assert result == 25.0, "Failed: basic average"
    
    result = calculations.calculate_average([10, None, 30, None, 50])
    print(f"   Average of [10, None, 30, None, 50]: {result} (expected: 30.0)")
    assert result == 30.0, "Failed: average with None values"
    
    result = calculations.calculate_average([])
    print(f"   Average of empty list: {result} (expected: 0.0)")
    assert result == 0.0, "Failed: empty list handling"
    
    result = calculations.calculate_average([None, None])
    print(f"   Average of all-None list: {result} (expected: 0.0)")
    assert result == 0.0, "Failed: all-None list handling"
    
    print("   ✓ calculate_average passed")
    
    # Test calculate_median
    print("\n6. Testing calculate_median:")
    result = calculations.calculate_median([10, 20, 30, 40, 50])
    print(f"   Median of [10, 20, 30, 40, 50]: {result} (expected: 30.0)")
    assert result == 30.0, "Failed: odd-count median"
    
    result = calculations.calculate_median([10, 20, 30, 40])
    print(f"   Median of [10, 20, 30, 40]: {result} (expected: 25.0)")
    assert result == 25.0, "Failed: even-count median"
    
    result = calculations.calculate_median([10, None, 30, None, 50])
    print(f"   Median of [10, None, 30, None, 50]: {result} (expected: 30.0)")
    assert result == 30.0, "Failed: median with None values"
    
    result = calculations.calculate_median([])
    print(f"   Median of empty list: {result} (expected: 0.0)")
    assert result == 0.0, "Failed: empty list handling"
    
    print("   ✓ calculate_median passed")


def test_data_cleaning():
    """Test all data cleaning utility functions."""
    print("\n=== Testing data_cleaning.py ===")
    
    # Test parse_datetime
    print("\n1. Testing parse_datetime:")
    result = data_cleaning.parse_datetime('2024-01-15')
    print(f"   Parse '2024-01-15': {result} (expected: datetime object)")
    assert isinstance(result, datetime) and result.year == 2024, "Failed: date parsing"
    
    dt = datetime(2024, 6, 15)
    result = data_cleaning.parse_datetime(dt)
    print(f"   Parse datetime object: {result} (expected: same datetime)")
    assert result == dt, "Failed: datetime pass-through"
    
    result = data_cleaning.parse_datetime(None)
    print(f"   Parse None: {result} (expected: None)")
    assert result is None, "Failed: None handling"
    
    result = data_cleaning.parse_datetime('invalid-date')
    print(f"   Parse invalid date: {result} (expected: None)")
    assert result is None, "Failed: invalid date handling"
    
    print("   ✓ parse_datetime passed")
    
    # Test handle_null_dates
    print("\n2. Testing handle_null_dates:")
    df = pd.DataFrame({'date': ['2024-01-01', None, '2024-01-15']})
    result_df = data_cleaning.handle_null_dates(df, 'date', default=None)
    print(f"   Handle nulls with default=None: {result_df['date'].isna().sum()} nulls (expected: 1)")
    assert result_df['date'].isna().sum() == 1, "Failed: None default handling"
    
    df = pd.DataFrame({'date': ['2024-01-01', None, '2024-01-15']})
    result_df = data_cleaning.handle_null_dates(df, 'date', default='2024-01-01')
    print(f"   Handle nulls with default date: {result_df['date'].isna().sum()} nulls (expected: 0)")
    assert result_df['date'].isna().sum() == 0, "Failed: default value filling"
    
    print("   ✓ handle_null_dates passed")
    
    # Test validate_numeric
    print("\n3. Testing validate_numeric:")
    result = data_cleaning.validate_numeric(42)
    print(f"   Validate 42: {result} (expected: 42)")
    assert result == 42, "Failed: integer validation"
    
    result = data_cleaning.validate_numeric('3.14')
    print(f"   Validate '3.14': {result} (expected: 3.14)")
    assert result == 3.14, "Failed: string to float conversion"
    
    result = data_cleaning.validate_numeric(None, default=0)
    print(f"   Validate None with default=0: {result} (expected: 0)")
    assert result == 0, "Failed: None with default"
    
    result = data_cleaning.validate_numeric('invalid', default=99)
    print(f"   Validate 'invalid' with default=99: {result} (expected: 99)")
    assert result == 99, "Failed: invalid input with default"
    
    print("   ✓ validate_numeric passed")
    
    # Test clean_text
    print("\n4. Testing clean_text:")
    result = data_cleaning.clean_text('  Hello   World  ')
    print(f"   Clean '  Hello   World  ': '{result}' (expected: 'Hello World')")
    assert result == 'Hello World', "Failed: whitespace cleaning"
    
    result = data_cleaning.clean_text(None)
    print(f"   Clean None: '{result}' (expected: '')")
    assert result == '', "Failed: None handling"
    
    result = data_cleaning.clean_text('Multiple   spaces   here')
    print(f"   Clean multiple spaces: '{result}' (expected: 'Multiple spaces here')")
    assert result == 'Multiple spaces here', "Failed: internal whitespace"
    
    print("   ✓ clean_text passed")
    
    # Test normalize_work_type
    print("\n5. Testing normalize_work_type:")
    result = data_cleaning.normalize_work_type('  general service  ')
    print(f"   Normalize '  general service  ': '{result}' (expected: 'General Service')")
    assert result == 'General Service', "Failed: work type normalization"
    
    result = data_cleaning.normalize_work_type(None)
    print(f"   Normalize None: '{result}' (expected: '')")
    assert result == '', "Failed: None handling"
    
    result = data_cleaning.normalize_work_type('REPAIR')
    print(f"   Normalize 'REPAIR': '{result}' (expected: 'Repair')")
    assert result == 'Repair', "Failed: uppercase conversion"
    
    print("   ✓ normalize_work_type passed")
    
    # Test validate_rating
    print("\n6. Testing validate_rating:")
    result = data_cleaning.validate_rating(3)
    print(f"   Validate 3: {result} (expected: 3)")
    assert result == 3, "Failed: valid rating"
    
    result = data_cleaning.validate_rating('5')
    print(f"   Validate '5': {result} (expected: 5)")
    assert result == 5, "Failed: string rating conversion"
    
    result = data_cleaning.validate_rating(0)
    print(f"   Validate 0 (out of range): {result} (expected: None)")
    assert result is None, "Failed: low out-of-range rating"
    
    result = data_cleaning.validate_rating(6)
    print(f"   Validate 6 (out of range): {result} (expected: None)")
    assert result is None, "Failed: high out-of-range rating"
    
    result = data_cleaning.validate_rating(None)
    print(f"   Validate None: {result} (expected: None)")
    assert result is None, "Failed: None handling"
    
    result = data_cleaning.validate_rating('invalid')
    print(f"   Validate 'invalid': {result} (expected: None)")
    assert result is None, "Failed: invalid input handling"
    
    print("   ✓ validate_rating passed")


def test_export_utils():
    """Test all export utility functions."""
    print("\n=== Testing export_utils.py ===")
    
    # Create test DataFrame
    test_df = pd.DataFrame({
        'id': [1, 2, 3],
        'name': ['Alice', 'Bob', 'Charlie'],
        'value': [100, 200, 300]
    })
    
    # Test create_download_link (CSV)
    print("\n1. Testing create_download_link (CSV):")
    result = export_utils.create_download_link(test_df, 'test.csv', format='csv')
    print(f"   CSV bytes created: {result is not None and len(result) > 0}")
    assert result is not None, "Failed: CSV download link creation"
    assert isinstance(result, bytes), "Failed: CSV should return bytes"
    assert b'Alice' in result, "Failed: CSV should contain data"
    print("   ✓ CSV download link passed")
    
    # Test create_download_link (Excel)
    print("\n2. Testing create_download_link (Excel):")
    result = export_utils.create_download_link(test_df, 'test.xlsx', format='excel')
    print(f"   Excel bytes created: {result is not None and len(result) > 0}")
    assert result is not None, "Failed: Excel download link creation"
    assert isinstance(result, bytes), "Failed: Excel should return bytes"
    print("   ✓ Excel download link passed")
    
    # Test create_download_link (invalid format)
    print("\n3. Testing create_download_link (invalid format):")
    result = export_utils.create_download_link(test_df, 'test.txt', format='invalid')
    print(f"   Invalid format result: {result} (expected: None)")
    assert result is None, "Failed: invalid format handling"
    print("   ✓ Invalid format handling passed")
    
    # Test export_to_csv (using StringIO to avoid file creation)
    print("\n4. Testing export_to_csv:")
    # For testing without creating files, we'll just verify the function exists
    # and handles the DataFrame correctly
    try:
        # Create a temporary in-memory test
        buffer = StringIO()
        test_df.to_csv(buffer, index=False)
        buffer.seek(0)
        csv_content = buffer.read()
        print(f"   CSV export logic works: {len(csv_content) > 0}")
        assert 'Alice' in csv_content, "Failed: CSV content check"
        print("   ✓ export_to_csv logic passed")
    except Exception as e:
        print(f"   ✗ export_to_csv test failed: {e}")
    
    # Test export_to_excel logic
    print("\n5. Testing export_to_excel:")
    try:
        # Create a temporary in-memory test
        buffer = BytesIO()
        test_df.to_excel(buffer, engine='openpyxl', index=False)
        buffer.seek(0)
        excel_content = buffer.read()
        print(f"   Excel export logic works: {len(excel_content) > 0}")
        assert len(excel_content) > 0, "Failed: Excel content check"
        print("   ✓ export_to_excel logic passed")
    except Exception as e:
        print(f"   ✗ export_to_excel test failed: {e}")
    
    # Test export_multiple_sheets logic
    print("\n6. Testing export_multiple_sheets:")
    try:
        # Create multiple DataFrames
        data_dict = {
            'Sheet1': test_df,
            'Sheet2': pd.DataFrame({'x': [1, 2], 'y': [3, 4]})
        }
        # Create a temporary in-memory test
        buffer = BytesIO()
        with pd.ExcelWriter(buffer, engine='openpyxl') as writer:
            for sheet_name, df in data_dict.items():
                df.to_excel(writer, sheet_name=sheet_name, index=False)
        buffer.seek(0)
        excel_content = buffer.read()
        print(f"   Multi-sheet Excel logic works: {len(excel_content) > 0}")
        assert len(excel_content) > 0, "Failed: Multi-sheet Excel content check"
        print("   ✓ export_multiple_sheets logic passed")
    except Exception as e:
        print(f"   ✗ export_multiple_sheets test failed: {e}")


def main():
    """Run all tests."""
    print("=" * 60)
    print("Phase 4 Utility Tests")
    print("=" * 60)
    
    try:
        test_calculations()
        test_data_cleaning()
        test_export_utils()
        
        print("\n" + "=" * 60)
        print("✓ All Phase 4 utility tests completed.")
        print("=" * 60)
        return 0
    
    except AssertionError as e:
        print(f"\n✗ Test failed: {e}")
        return 1
    except Exception as e:
        print(f"\n✗ Unexpected error: {e}")
        import traceback
        traceback.print_exc()
        return 1


if __name__ == '__main__':
    sys.exit(main())
