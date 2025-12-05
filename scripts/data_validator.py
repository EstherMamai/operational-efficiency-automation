# Data Validation Module for Operational Efficiency Automation
import pandas as pd
from pathlib import Path
from datetime import datetime, timedelta
from typing import Tuple, List, Dict, Any

import sys
sys.path.insert(0, str(Path(__file__).parent.parent))

from utils.logger import get_logger
from utils.exceptions import DataValidationError
from config import VALIDATION_CONFIG, DATA_FILES

logger = get_logger(__name__)


class DataValidator:
    """Validates operational efficiency data for quality and consistency."""
    
    def __init__(self, config: dict = None):
        self.config = config or VALIDATION_CONFIG
        self.errors: List[Dict[str, Any]] = []
        self.warnings: List[Dict[str, Any]] = []
    
    def validate(self, df: pd.DataFrame) -> Tuple[bool, pd.DataFrame]:
        """
        Validate a DataFrame and return validation status and cleaned data.
        
        Args:
            df: DataFrame to validate
            
        Returns:
            Tuple of (is_valid, validated_dataframe)
        """
        self.errors = []
        self.warnings = []
        
        logger.info(f"Starting validation for {len(df)} records...")
        
        # Run all validation checks
        self._validate_schema(df)
        self._validate_required_columns(df)
        self._validate_data_types(df)
        self._validate_ranges(df)
        self._detect_duplicates(df)
        self._detect_anomalies(df)
        
        is_valid = len(self.errors) == 0
        
        if is_valid:
            logger.info(f"✅ Validation passed with {len(self.warnings)} warnings")
        else:
            logger.error(f"❌ Validation failed with {len(self.errors)} errors")
        
        return is_valid, df
    
    def _validate_schema(self, df: pd.DataFrame):
        """Check if DataFrame has expected structure."""
        if df.empty:
            self.errors.append({
                "type": "schema",
                "message": "DataFrame is empty",
                "severity": "error"
            })
    
    def _validate_required_columns(self, df: pd.DataFrame):
        """Check for required columns."""
        required_columns = ["Date", "Employee", "Output", "Hours_Worked"]
        missing = [col for col in required_columns if col not in df.columns]
        
        if missing:
            self.errors.append({
                "type": "missing_columns",
                "message": f"Missing required columns: {missing}",
                "severity": "error",
                "columns": missing
            })
    
    def _validate_data_types(self, df: pd.DataFrame):
        """Validate data types for each column."""
        if "Date" in df.columns:
            try:
                pd.to_datetime(df["Date"], errors="raise")
            except Exception:
                invalid_dates = df[pd.to_datetime(df["Date"], errors="coerce").isna()]["Date"].tolist()
                self.errors.append({
                    "type": "invalid_dates",
                    "message": f"Invalid date values found: {invalid_dates[:5]}...",
                    "severity": "error"
                })
        
        numeric_cols = ["Output", "Hours_Worked"]
        for col in numeric_cols:
            if col in df.columns:
                non_numeric = df[pd.to_numeric(df[col], errors="coerce").isna() & df[col].notna()]
                if not non_numeric.empty:
                    self.errors.append({
                        "type": "invalid_numeric",
                        "message": f"Non-numeric values in {col}",
                        "severity": "error",
                        "column": col,
                        "sample_values": non_numeric[col].head().tolist()
                    })
    
    def _validate_ranges(self, df: pd.DataFrame):
        """Validate value ranges."""
        if "Hours_Worked" in df.columns:
            hours = pd.to_numeric(df["Hours_Worked"], errors="coerce")
            
            # Check minimum
            below_min = hours < self.config["min_hours_per_day"]
            if below_min.any():
                self.warnings.append({
                    "type": "range_violation",
                    "message": f"{below_min.sum()} records have hours below minimum",
                    "severity": "warning",
                    "column": "Hours_Worked"
                })
            
            # Check maximum
            above_max = hours > self.config["max_hours_per_day"]
            if above_max.any():
                self.errors.append({
                    "type": "range_violation",
                    "message": f"{above_max.sum()} records have hours above 24",
                    "severity": "error",
                    "column": "Hours_Worked"
                })
        
        if "Output" in df.columns:
            output = pd.to_numeric(df["Output"], errors="coerce")
            
            # Check negative output
            negative = output < self.config["min_output"]
            if negative.any():
                self.errors.append({
                    "type": "range_violation",
                    "message": f"{negative.sum()} records have negative output",
                    "severity": "error",
                    "column": "Output"
                })
    
    def _detect_duplicates(self, df: pd.DataFrame):
        """Detect duplicate records."""
        if "Date" in df.columns and "Employee" in df.columns:
            duplicates = df.duplicated(subset=["Date", "Employee"], keep=False)
            if duplicates.any():
                dup_count = duplicates.sum()
                self.warnings.append({
                    "type": "duplicates",
                    "message": f"{dup_count} duplicate records found (same date + employee)",
                    "severity": "warning"
                })
    
    def _detect_anomalies(self, df: pd.DataFrame):
        """Detect statistical anomalies."""
        if "Output" in df.columns and "Hours_Worked" in df.columns:
            output = pd.to_numeric(df["Output"], errors="coerce")
            hours = pd.to_numeric(df["Hours_Worked"], errors="coerce")
            
            # Calculate efficiency
            efficiency = output / hours.replace(0, float("nan"))
            
            # Flag low efficiency
            low_eff = efficiency < self.config["efficiency_warning_threshold"]
            if low_eff.any():
                self.warnings.append({
                    "type": "low_efficiency",
                    "message": f"{low_eff.sum()} records have very low efficiency (< {self.config['efficiency_warning_threshold']})",
                    "severity": "warning"
                })
            
            # Flag outliers
            high_eff = efficiency > self.config["efficiency_outlier_threshold"]
            if high_eff.any():
                self.warnings.append({
                    "type": "outlier",
                    "message": f"{high_eff.sum()} records have unusually high efficiency (> {self.config['efficiency_outlier_threshold']})",
                    "severity": "warning"
                })
    
    def get_report(self) -> Dict[str, Any]:
        """Generate a validation report."""
        return {
            "timestamp": datetime.now().isoformat(),
            "is_valid": len(self.errors) == 0,
            "error_count": len(self.errors),
            "warning_count": len(self.warnings),
            "errors": self.errors,
            "warnings": self.warnings
        }
    
    def print_report(self):
        """Print a formatted validation report."""
        report = self.get_report()
        
        print("\n" + "=" * 60)
        print("📊 DATA VALIDATION REPORT")
        print("=" * 60)
        print(f"Timestamp: {report['timestamp']}")
        print(f"Status: {'✅ PASSED' if report['is_valid'] else '❌ FAILED'}")
        print(f"Errors: {report['error_count']} | Warnings: {report['warning_count']}")
        print("-" * 60)
        
        if self.errors:
            print("\n🔴 ERRORS:")
            for i, error in enumerate(self.errors, 1):
                print(f"  {i}. [{error['type']}] {error['message']}")
        
        if self.warnings:
            print("\n🟡 WARNINGS:")
            for i, warning in enumerate(self.warnings, 1):
                print(f"  {i}. [{warning['type']}] {warning['message']}")
        
        print("\n" + "=" * 60)


def validate_file(file_path: str) -> Tuple[bool, pd.DataFrame]:
    """
    Validate a data file.
    
    Args:
        file_path: Path to CSV or Excel file
        
    Returns:
        Tuple of (is_valid, dataframe)
    """
    path = Path(file_path)
    
    if not path.exists():
        raise DataValidationError(f"File not found: {file_path}", field="file_path")
    
    # Load file
    if path.suffix == ".csv":
        df = pd.read_csv(path)
    elif path.suffix in [".xlsx", ".xls"]:
        df = pd.read_excel(path)
    else:
        raise DataValidationError(f"Unsupported file format: {path.suffix}", field="file_format")
    
    # Validate
    validator = DataValidator()
    is_valid, validated_df = validator.validate(df)
    validator.print_report()
    
    return is_valid, validated_df


if __name__ == "__main__":
    # Test validation on combined data
    combined_file = DATA_FILES["combined"]
    if combined_file.exists():
        is_valid, df = validate_file(str(combined_file))
        print(f"\nValidation result: {'PASSED' if is_valid else 'FAILED'}")
    else:
        print(f"File not found: {combined_file}")
