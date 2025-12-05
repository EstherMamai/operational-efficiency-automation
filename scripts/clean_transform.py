# Enhanced Data Cleaning and Transformation Module
import pandas as pd
import numpy as np
from pathlib import Path
from datetime import datetime
from typing import Optional

import sys
sys.path.insert(0, str(Path(__file__).parent.parent))

from utils.logger import get_logger, log_execution_time
from utils.exceptions import DataProcessingError
from config import DATA_FILES, KPI_CONFIG
from scripts.data_validator import DataValidator

logger = get_logger(__name__)


class DataTransformer:
    """Enhanced data transformer with multiple KPI calculations."""
    
    def __init__(self, df: pd.DataFrame):
        self.df = df.copy()
        self.kpi_config = KPI_CONFIG
    
    def clean_data(self) -> "DataTransformer":
        """Clean and standardize the data."""
        logger.info("Cleaning data...")
        
        # Parse dates
        if "Date" in self.df.columns:
            self.df["Date"] = pd.to_datetime(self.df["Date"], errors="coerce")
        
        # Fill missing values
        numeric_cols = self.df.select_dtypes(include=[np.number]).columns
        self.df[numeric_cols] = self.df[numeric_cols].fillna(0)
        
        # Fill string columns
        string_cols = self.df.select_dtypes(include=["object"]).columns
        self.df[string_cols] = self.df[string_cols].fillna("Unknown")
        
        # Standardize department names
        if "Department" in self.df.columns:
            self.df["Department"] = self.df["Department"].str.lower().str.strip()
        
        # Standardize employee names
        if "Employee" in self.df.columns:
            self.df["Employee"] = self.df["Employee"].str.strip().str.title()
        
        logger.info(f"✅ Cleaned {len(self.df)} records")
        return self
    
    def calculate_efficiency_score(self) -> "DataTransformer":
        """Calculate basic efficiency score: Output / Hours_Worked."""
        if "Output" in self.df.columns and "Hours_Worked" in self.df.columns:
            # Avoid division by zero
            hours = self.df["Hours_Worked"].replace(0, np.nan)
            self.df["Efficiency_Score"] = (self.df["Output"] / hours).round(2)
            logger.info("✅ Calculated Efficiency_Score")
        return self
    
    def calculate_productivity_index(self) -> "DataTransformer":
        """
        Calculate productivity index incorporating quality.
        Formula: (Output * Quality_Weight) / Hours_Worked
        If no quality column exists, uses efficiency as base.
        """
        if "Output" in self.df.columns and "Hours_Worked" in self.df.columns:
            hours = self.df["Hours_Worked"].replace(0, np.nan)
            
            if "Quality_Score" in self.df.columns:
                quality_weight = self.kpi_config.get("quality_weight", 0.5)
                weighted_output = self.df["Output"] * (1 + quality_weight * self.df["Quality_Score"] / 100)
                self.df["Productivity_Index"] = (weighted_output / hours).round(2)
            else:
                # Use efficiency as productivity index if no quality data
                self.df["Productivity_Index"] = self.df.get("Efficiency_Score", self.df["Output"] / hours).round(2)
            
            logger.info("✅ Calculated Productivity_Index")
        return self
    
    def calculate_hourly_output(self) -> "DataTransformer":
        """Calculate hourly output rate."""
        if "Output" in self.df.columns and "Hours_Worked" in self.df.columns:
            hours = self.df["Hours_Worked"].replace(0, np.nan)
            self.df["Hourly_Output"] = (self.df["Output"] / hours).round(2)
            logger.info("✅ Calculated Hourly_Output")
        return self
    
    def calculate_performance_rating(self) -> "DataTransformer":
        """
        Calculate performance rating (1-5 scale) based on efficiency.
        Uses percentile-based grading.
        """
        if "Efficiency_Score" in self.df.columns:
            efficiency = self.df["Efficiency_Score"]
            
            # Calculate percentiles for rating
            self.df["Performance_Rating"] = pd.cut(
                efficiency,
                bins=[-np.inf, 
                      efficiency.quantile(0.2),
                      efficiency.quantile(0.4),
                      efficiency.quantile(0.6),
                      efficiency.quantile(0.8),
                      np.inf],
                labels=[1, 2, 3, 4, 5]
            ).astype(float)
            
            logger.info("✅ Calculated Performance_Rating (1-5 scale)")
        return self
    
    def calculate_trend_score(self) -> "DataTransformer":
        """
        Calculate moving average trend score per employee.
        Shows if performance is trending up or down.
        """
        if "Date" in self.df.columns and "Employee" in self.df.columns and "Efficiency_Score" in self.df.columns:
            window = self.kpi_config.get("moving_average_window", 7)
            
            # Sort by employee and date
            self.df = self.df.sort_values(["Employee", "Date"])
            
            # Calculate rolling average per employee
            self.df["Trend_Score"] = self.df.groupby("Employee")["Efficiency_Score"].transform(
                lambda x: x.rolling(window=window, min_periods=1).mean()
            ).round(2)
            
            logger.info(f"✅ Calculated Trend_Score ({window}-day moving average)")
        return self
    
    def flag_anomalies(self) -> "DataTransformer":
        """Flag records with unusual values."""
        if "Efficiency_Score" in self.df.columns:
            mean = self.df["Efficiency_Score"].mean()
            std = self.df["Efficiency_Score"].std()
            
            # Flag as anomaly if more than 2 standard deviations from mean
            self.df["Is_Anomaly"] = (
                (self.df["Efficiency_Score"] < mean - 2 * std) |
                (self.df["Efficiency_Score"] > mean + 2 * std)
            )
            
            anomaly_count = self.df["Is_Anomaly"].sum()
            if anomaly_count > 0:
                logger.warning(f"⚠️ Flagged {anomaly_count} anomalies")
            else:
                logger.info("✅ No anomalies detected")
        return self
    
    def add_time_features(self) -> "DataTransformer":
        """Add time-based features for analysis."""
        if "Date" in self.df.columns:
            self.df["Day_Of_Week"] = self.df["Date"].dt.day_name()
            self.df["Week_Number"] = self.df["Date"].dt.isocalendar().week
            self.df["Month"] = self.df["Date"].dt.month_name()
            self.df["Year"] = self.df["Date"].dt.year
            logger.info("✅ Added time features (Day_Of_Week, Week_Number, Month, Year)")
        return self
    
    def get_dataframe(self) -> pd.DataFrame:
        """Return the transformed DataFrame."""
        return self.df
    
    def transform_all(self) -> pd.DataFrame:
        """Run all transformations."""
        return (
            self.clean_data()
            .calculate_efficiency_score()
            .calculate_productivity_index()
            .calculate_hourly_output()
            .calculate_performance_rating()
            .calculate_trend_score()
            .flag_anomalies()
            .add_time_features()
            .get_dataframe()
        )


@log_execution_time(logger)
def clean_transform(df: pd.DataFrame, validate: bool = True) -> pd.DataFrame:
    """
    Main function to clean and transform data.
    
    Args:
        df: Input DataFrame
        validate: Whether to validate data first
        
    Returns:
        Transformed DataFrame with KPIs
    """
    # Validate first
    if validate:
        validator = DataValidator()
        is_valid, df = validator.validate(df)
        if not is_valid:
            logger.warning("Data validation failed, proceeding with caution...")
    
    # Transform
    transformer = DataTransformer(df)
    return transformer.transform_all()


def process_file(input_path: str, output_path: str) -> pd.DataFrame:
    """
    Process a data file and save results.
    
    Args:
        input_path: Path to input file
        output_path: Path to save output
        
    Returns:
        Transformed DataFrame
    """
    input_file = Path(input_path)
    
    if not input_file.exists():
        raise DataProcessingError(f"Input file not found: {input_path}", source_file=input_path)
    
    # Load data
    if input_file.suffix == ".csv":
        df = pd.read_csv(input_file)
    elif input_file.suffix in [".xlsx", ".xls"]:
        df = pd.read_excel(input_file)
    else:
        raise DataProcessingError(f"Unsupported format: {input_file.suffix}", source_file=input_path)
    
    logger.info(f"Loaded {len(df)} records from {input_file.name}")
    
    # Transform
    df_clean = clean_transform(df)
    
    # Save
    output_file = Path(output_path)
    df_clean.to_csv(output_file, index=False)
    logger.info(f"💾 Saved {len(df_clean)} records to {output_file.name}")
    
    return df_clean


if __name__ == "__main__":
    # Process combined data
    input_file = str(DATA_FILES["combined"])
    output_file = str(DATA_FILES["cleaned"])
    
    try:
        df = process_file(input_file, output_file)
        print(f"\n✅ Data cleaned and transformed successfully!")
        print(f"Output columns: {list(df.columns)}")
        print(f"\nSample output:")
        print(df.head())
    except Exception as e:
        logger.error(f"Processing failed: {e}")
        raise