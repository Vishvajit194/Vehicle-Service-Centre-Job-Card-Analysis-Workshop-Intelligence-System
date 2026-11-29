"""
Tests for configuration module, particularly database path handling.
"""

import os
import sys
from pathlib import Path
import pytest

# Add parent directory to path for imports
sys.path.insert(0, str(Path(__file__).parent.parent.parent))


def test_database_path_relative(monkeypatch):
    """Test that relative database paths are correctly resolved."""
    # Set a relative path (file name only)
    monkeypatch.setenv('DATABASE_PATH', 'vehicle_service_centre_analytics.db')
    
    # Reload config module to pick up new environment variable
    import importlib
    from backend import config
    importlib.reload(config)
    
    # Verify the path is constructed correctly
    expected_path = config.PROJECT_ROOT / 'database' / 'vehicle_service_centre_analytics.db'
    assert config.DATABASE_FULL_PATH == expected_path
    
    # Verify no duplicate 'database/database' in path
    path_str = str(config.DATABASE_FULL_PATH)
    assert 'database\\database' not in path_str and 'database/database' not in path_str


def test_database_path_absolute(monkeypatch):
    """Test that absolute database paths are used directly."""
    # Set an absolute path
    if os.name == 'nt':  # Windows
        test_path = r'C:\temp\test.db'
    else:  # Unix-like
        test_path = '/tmp/test.db'
    
    monkeypatch.setenv('DATABASE_PATH', test_path)
    
    # Reload config module
    import importlib
    from backend import config
    importlib.reload(config)
    
    # Verify the absolute path is used directly
    assert config.DATABASE_FULL_PATH == Path(test_path)
    assert config.DATABASE_FULL_PATH.is_absolute()


def test_database_path_construction(monkeypatch):
    """Test that database path construction does not create duplicate directories."""
    # Test with file name only
    monkeypatch.setenv('DATABASE_PATH', 'test_workshop.db')
    
    # Reload config module
    import importlib
    from backend import config
    importlib.reload(config)
    
    # Verify no 'database/database' anywhere in the path
    path_str = str(config.DATABASE_FULL_PATH)
    assert 'database\\database' not in path_str
    assert 'database/database' not in path_str
    
    # Verify the path ends with database/test_workshop.db
    assert path_str.endswith(os.path.join('database', 'test_workshop.db'))


def test_database_path_with_subdirectory(monkeypatch):
    """Test that subdirectories in relative paths work correctly."""
    monkeypatch.setenv('DATABASE_PATH', 'custom/workshop.db')
    
    # Reload config module
    import importlib
    from backend import config
    importlib.reload(config)
    
    # Verify the path includes database/ prefix
    expected_path = config.PROJECT_ROOT / 'database' / 'custom' / 'workshop.db'
    assert config.DATABASE_FULL_PATH == expected_path


if __name__ == '__main__':
    pytest.main([__file__, '-v'])
