# Unit Tests for Data Transformation Module
import pytest
import pandas as pd
import numpy as np
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).parent.parent))

from scripts.clean_transform import DataTransformer, clean_transform


class TestDataTransformer:
    """Test suite for DataTransformer class."""
    
    @pytest.fixture
    def sample_data(self):
        """Create sample test data."""
        return pd.DataFrame({
            "Date": ["2025-10-01", "2025-10-02", "2025-10-03", "2025-10-04", "2025-10-05"],
            "Employee": ["Alice", "Bob", "Alice", "Bob", "Charlie"],
            "Department": ["sales", "OPERATIONS", "Sales", "operations", "finance"],
            "Output": [100, 150, 120, 180, 90],
            "Hours_Worked": [8, 9, 8, 10, 7]
        })
    
    @pytest.fixture
    def transformer(self, sample_data):
        """Create transformer with sample data."""
        return DataTransformer(sample_data)
    
    def test_clean_data_standardizes_departments(self, transformer):
        """Test that department names are standardized to lowercase."""
        result = transformer.clean_data().get_dataframe()
        
        assert all(result["Department"].str.islower())
        assert "sales" in result["Department"].values
        assert "operations" in result["Department"].values
    
    def test_clean_data_standardizes_employee_names(self, transformer):
        """Test that employee names are title case."""
        result = transformer.clean_data().get_dataframe()
        
        assert all(name[0].isupper() for name in result["Employee"])
    
    def test_efficiency_score_calculation(self, transformer):
        """Test efficiency score is calculated correctly."""
        result = transformer.clean_data().calculate_efficiency_score().get_dataframe()
        
        assert "Efficiency_Score" in result.columns
        
        # Check first row: 100 / 8 = 12.5
        assert result.iloc[0]["Efficiency_Score"] == 12.5
        
        # Check second row: 150 / 9 = 16.67
        assert abs(result.iloc[1]["Efficiency_Score"] - 16.67) < 0.01
    
    def test_efficiency_score_handles_zero_hours(self):
        """Test that zero hours worked doesn't cause division error."""
        df = pd.DataFrame({
            "Date": ["2025-10-01"],
            "Employee": ["Test"],
            "Output": [100],
            "Hours_Worked": [0]  # Zero hours
        })
        
        transformer = DataTransformer(df)
        result = transformer.clean_data().calculate_efficiency_score().get_dataframe()
        
        # Should be NaN, not infinity
        assert pd.isna(result.iloc[0]["Efficiency_Score"])
    
    def test_productivity_index_without_quality(self, transformer):
        """Test productivity index when no quality column exists."""
        result = (transformer
                  .clean_data()
                  .calculate_efficiency_score()
                  .calculate_productivity_index()
                  .get_dataframe())
        
        assert "Productivity_Index" in result.columns
        # Without quality, should equal efficiency score
        assert result.iloc[0]["Productivity_Index"] == result.iloc[0]["Efficiency_Score"]
    
    def test_hourly_output_calculation(self, transformer):
        """Test hourly output calculation."""
        result = transformer.clean_data().calculate_hourly_output().get_dataframe()
        
        assert "Hourly_Output" in result.columns
        # First row: 100 / 8 = 12.5
        assert result.iloc[0]["Hourly_Output"] == 12.5
    
    def test_performance_rating_is_1_to_5(self, transformer):
        """Test that performance ratings are within 1-5 range."""
        result = (transformer
                  .clean_data()
                  .calculate_efficiency_score()
                  .calculate_performance_rating()
                  .get_dataframe())
        
        assert "Performance_Rating" in result.columns
        ratings = result["Performance_Rating"].dropna()
        assert all(1 <= r <= 5 for r in ratings)
    
    def test_time_features_added(self, transformer):
        """Test that time features are correctly added."""
        result = transformer.clean_data().add_time_features().get_dataframe()
        
        assert "Day_Of_Week" in result.columns
        assert "Week_Number" in result.columns
        assert "Month" in result.columns
        assert "Year" in result.columns
        
        # Check values for first row (2025-10-01 is Wednesday)
        assert result.iloc[0]["Day_Of_Week"] == "Wednesday"
        assert result.iloc[0]["Year"] == 2025
    
    def test_anomaly_detection(self):
        """Test anomaly detection flags outliers."""
        df = pd.DataFrame({
            "Date": ["2025-10-01"] * 10,
            "Employee": [f"Emp{i}" for i in range(10)],
            "Output": [100] * 9 + [1000],  # Last one is outlier
            "Hours_Worked": [8] * 10
        })
        
        transformer = DataTransformer(df)
        result = (transformer
                  .clean_data()
                  .calculate_efficiency_score()
                  .flag_anomalies()
                  .get_dataframe())
        
        assert "Is_Anomaly" in result.columns
        # The last row with 1000 output should be flagged
        assert result.iloc[-1]["Is_Anomaly"] == True
    
    def test_transform_all_runs_all_transformations(self, sample_data):
        """Test that transform_all runs all transformations."""
        transformer = DataTransformer(sample_data)
        result = transformer.transform_all()
        
        expected_columns = [
            "Efficiency_Score",
            "Productivity_Index",
            "Hourly_Output",
            "Performance_Rating",
            "Trend_Score",
            "Is_Anomaly",
            "Day_Of_Week",
            "Week_Number",
            "Month",
            "Year"
        ]
        
        for col in expected_columns:
            assert col in result.columns, f"Missing column: {col}"
    
    def test_missing_values_filled(self):
        """Test that missing values are filled appropriately."""
        df = pd.DataFrame({
            "Date": ["2025-10-01", None, "2025-10-03"],
            "Employee": ["Alice", "Bob", None],
            "Output": [100, None, 120],
            "Hours_Worked": [8, 9, None]
        })
        
        transformer = DataTransformer(df)
        result = transformer.clean_data().get_dataframe()
        
        # Numeric columns should be filled with 0
        assert result["Output"].isna().sum() == 0
        assert result["Hours_Worked"].isna().sum() == 0
        
        # String columns should be filled with "Unknown"
        assert "Unknown" in result["Employee"].values


class TestCleanTransformFunction:
    """Test the main clean_transform function."""
    
    def test_clean_transform_with_validation(self):
        """Test clean_transform with validation enabled."""
        df = pd.DataFrame({
            "Date": ["2025-10-01", "2025-10-02"],
            "Employee": ["Alice", "Bob"],
            "Output": [100, 150],
            "Hours_Worked": [8, 9]
        })
        
        result = clean_transform(df, validate=True)
        
        assert len(result) == 2
        assert "Efficiency_Score" in result.columns
    
    def test_clean_transform_without_validation(self):
        """Test clean_transform with validation disabled."""
        df = pd.DataFrame({
            "Date": ["2025-10-01"],
            "Employee": ["Alice"],
            "Output": [100],
            "Hours_Worked": [8]
        })
        
        result = clean_transform(df, validate=False)
        
        assert "Efficiency_Score" in result.columns


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
