# Unit Tests for Data Validator
import pytest
import pandas as pd
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).parent.parent))

from scripts.data_validator import DataValidator, validate_file


class TestDataValidator:
    """Test suite for DataValidator class."""
    
    @pytest.fixture
    def valid_data(self):
        """Create valid test data."""
        return pd.DataFrame({
            "Date": ["2025-10-01", "2025-10-02", "2025-10-03"],
            "Employee": ["Alice", "Bob", "Charlie"],
            "Output": [100, 150, 120],
            "Hours_Worked": [8, 9, 7]
        })
    
    @pytest.fixture
    def validator(self):
        """Create validator with default config."""
        return DataValidator()
    
    def test_valid_data_passes(self, validator, valid_data):
        """Test that valid data passes validation."""
        is_valid, _ = validator.validate(valid_data)
        
        assert is_valid is True
        assert len(validator.errors) == 0
    
    def test_empty_dataframe_fails(self, validator):
        """Test that empty DataFrame fails validation."""
        df = pd.DataFrame()
        is_valid, _ = validator.validate(df)
        
        assert is_valid is False
        assert any(e["type"] == "schema" for e in validator.errors)
    
    def test_missing_required_columns(self, validator):
        """Test that missing required columns are detected."""
        df = pd.DataFrame({
            "Date": ["2025-10-01"],
            "Employee": ["Alice"]
            # Missing Output and Hours_Worked
        })
        
        is_valid, _ = validator.validate(df)
        
        assert is_valid is False
        assert any(e["type"] == "missing_columns" for e in validator.errors)
    
    def test_invalid_dates_detected(self, validator):
        """Test that invalid dates are detected."""
        df = pd.DataFrame({
            "Date": ["2025-10-01", "not-a-date", "2025-10-03"],
            "Employee": ["Alice", "Bob", "Charlie"],
            "Output": [100, 150, 120],
            "Hours_Worked": [8, 9, 7]
        })
        
        is_valid, _ = validator.validate(df)
        
        assert is_valid is False
        assert any(e["type"] == "invalid_dates" for e in validator.errors)
    
    def test_hours_above_24_fails(self, validator):
        """Test that hours above 24 are flagged as errors."""
        df = pd.DataFrame({
            "Date": ["2025-10-01"],
            "Employee": ["Alice"],
            "Output": [100],
            "Hours_Worked": [25]  # Invalid: more than 24 hours
        })
        
        is_valid, _ = validator.validate(df)
        
        assert is_valid is False
        assert any(e["type"] == "range_violation" for e in validator.errors)
    
    def test_negative_output_fails(self, validator):
        """Test that negative output values are flagged."""
        df = pd.DataFrame({
            "Date": ["2025-10-01"],
            "Employee": ["Alice"],
            "Output": [-50],  # Invalid: negative
            "Hours_Worked": [8]
        })
        
        is_valid, _ = validator.validate(df)
        
        assert is_valid is False
        assert any(e["type"] == "range_violation" for e in validator.errors)
    
    def test_duplicates_detected(self, validator):
        """Test that duplicate records are detected as warnings."""
        df = pd.DataFrame({
            "Date": ["2025-10-01", "2025-10-01"],  # Same date
            "Employee": ["Alice", "Alice"],  # Same employee
            "Output": [100, 150],
            "Hours_Worked": [8, 9]
        })
        
        is_valid, _ = validator.validate(df)
        
        # Duplicates are warnings, not errors
        assert is_valid is True
        assert any(w["type"] == "duplicates" for w in validator.warnings)
    
    def test_low_efficiency_warning(self, validator):
        """Test that low efficiency triggers a warning."""
        df = pd.DataFrame({
            "Date": ["2025-10-01"],
            "Employee": ["Alice"],
            "Output": [10],  # Low output
            "Hours_Worked": [8]  # Results in efficiency of 1.25 (below warning threshold)
        })
        
        validator.config["efficiency_warning_threshold"] = 5.0
        is_valid, _ = validator.validate(df)
        
        # Low efficiency is a warning, not an error
        assert is_valid is True
        assert any(w["type"] == "low_efficiency" for w in validator.warnings)
    
    def test_high_efficiency_outlier_warning(self, validator):
        """Test that unusually high efficiency triggers a warning."""
        df = pd.DataFrame({
            "Date": ["2025-10-01"],
            "Employee": ["Alice"],
            "Output": [1000],  # Very high output
            "Hours_Worked": [1]  # Results in efficiency of 1000 (outlier)
        })
        
        validator.config["efficiency_outlier_threshold"] = 50.0
        is_valid, _ = validator.validate(df)
        
        assert is_valid is True
        assert any(w["type"] == "outlier" for w in validator.warnings)
    
    def test_get_report_structure(self, validator, valid_data):
        """Test that get_report returns expected structure."""
        validator.validate(valid_data)
        report = validator.get_report()
        
        assert "timestamp" in report
        assert "is_valid" in report
        assert "error_count" in report
        assert "warning_count" in report
        assert "errors" in report
        assert "warnings" in report
    
    def test_non_numeric_values_detected(self, validator):
        """Test that non-numeric values in numeric columns are detected."""
        df = pd.DataFrame({
            "Date": ["2025-10-01"],
            "Employee": ["Alice"],
            "Output": ["not-a-number"],  # Invalid
            "Hours_Worked": [8]
        })
        
        is_valid, _ = validator.validate(df)
        
        assert is_valid is False
        assert any(e["type"] == "invalid_numeric" for e in validator.errors)


class TestValidateFileFunction:
    """Test the validate_file helper function."""
    
    def test_validate_file_not_found(self, tmp_path):
        """Test that non-existent file raises error."""
        with pytest.raises(Exception):
            validate_file(str(tmp_path / "nonexistent.csv"))
    
    def test_validate_csv_file(self, tmp_path):
        """Test validation of a CSV file."""
        # Create test CSV
        csv_path = tmp_path / "test.csv"
        df = pd.DataFrame({
            "Date": ["2025-10-01"],
            "Employee": ["Alice"],
            "Output": [100],
            "Hours_Worked": [8]
        })
        df.to_csv(csv_path, index=False)
        
        is_valid, result_df = validate_file(str(csv_path))
        
        assert is_valid is True
        assert len(result_df) == 1
    
    def test_validate_unsupported_format(self, tmp_path):
        """Test that unsupported file formats raise error."""
        txt_path = tmp_path / "test.txt"
        txt_path.write_text("some text")
        
        with pytest.raises(Exception):
            validate_file(str(txt_path))


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
