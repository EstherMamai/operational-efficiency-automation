# Aggregate Reports Generator
import pandas as pd
import numpy as np
from pathlib import Path
from datetime import datetime
from typing import Dict, Optional
import json

import sys
sys.path.insert(0, str(Path(__file__).parent.parent))

from utils.logger import get_logger
from config import DATA_FILES, DATA_DIR

logger = get_logger(__name__)


class ReportGenerator:
    """Generates various aggregate reports from efficiency data."""
    
    def __init__(self, df: pd.DataFrame):
        self.df = df.copy()
        self._prepare_data()
    
    def _prepare_data(self):
        """Prepare data for reporting."""
        if "Date" in self.df.columns:
            self.df["Date"] = pd.to_datetime(self.df["Date"], errors="coerce")
    
    def department_summary(self) -> pd.DataFrame:
        """Generate department-level summary statistics."""
        if "Department" not in self.df.columns:
            return pd.DataFrame()
        
        summary = self.df.groupby("Department").agg({
            "Output": ["sum", "mean", "std"],
            "Hours_Worked": ["sum", "mean"],
            "Efficiency_Score": ["mean", "min", "max"],
            "Employee": "nunique"
        }).round(2)
        
        # Flatten column names
        summary.columns = [f"{col[0]}_{col[1]}" for col in summary.columns]
        summary = summary.rename(columns={"Employee_nunique": "Employee_Count"})
        summary = summary.reset_index()
        
        logger.info(f"✅ Generated department summary for {len(summary)} departments")
        return summary
    
    def employee_ranking(self, top_n: int = 10) -> Dict[str, pd.DataFrame]:
        """Generate top and bottom performer rankings."""
        if "Employee" not in self.df.columns or "Efficiency_Score" not in self.df.columns:
            return {}
        
        # Average efficiency per employee
        rankings = self.df.groupby("Employee").agg({
            "Efficiency_Score": "mean",
            "Output": "sum",
            "Hours_Worked": "sum"
        }).round(2)
        rankings = rankings.sort_values("Efficiency_Score", ascending=False)
        
        result = {
            "top_performers": rankings.head(top_n).reset_index(),
            "bottom_performers": rankings.tail(top_n).reset_index(),
            "all_rankings": rankings.reset_index()
        }
        
        logger.info(f"✅ Generated employee rankings")
        return result
    
    def daily_summary(self) -> pd.DataFrame:
        """Generate daily aggregated statistics."""
        if "Date" not in self.df.columns:
            return pd.DataFrame()
        
        daily = self.df.groupby("Date").agg({
            "Output": "sum",
            "Hours_Worked": "sum",
            "Efficiency_Score": "mean",
            "Employee": "nunique"
        }).round(2)
        
        daily.columns = ["Total_Output", "Total_Hours", "Avg_Efficiency", "Active_Employees"]
        daily = daily.reset_index()
        daily = daily.sort_values("Date")
        
        logger.info(f"✅ Generated daily summary for {len(daily)} days")
        return daily
    
    def weekly_summary(self) -> pd.DataFrame:
        """Generate weekly aggregated statistics."""
        if "Date" not in self.df.columns:
            return pd.DataFrame()
        
        df = self.df.copy()
        df["Week"] = df["Date"].dt.to_period("W").astype(str)
        
        weekly = df.groupby("Week").agg({
            "Output": "sum",
            "Hours_Worked": "sum",
            "Efficiency_Score": "mean",
            "Employee": "nunique"
        }).round(2)
        
        weekly.columns = ["Total_Output", "Total_Hours", "Avg_Efficiency", "Active_Employees"]
        weekly = weekly.reset_index()
        
        logger.info(f"✅ Generated weekly summary for {len(weekly)} weeks")
        return weekly
    
    def department_comparison(self) -> Dict[str, any]:
        """Compare departments on key metrics."""
        if "Department" not in self.df.columns:
            return {}
        
        dept_stats = self.df.groupby("Department").agg({
            "Efficiency_Score": ["mean", "std"],
            "Output": ["sum", "mean"],
            "Hours_Worked": "sum"
        }).round(2)
        
        dept_stats.columns = [f"{col[0]}_{col[1]}" for col in dept_stats.columns]
        dept_stats = dept_stats.reset_index()
        
        # Find best/worst departments
        best_dept = dept_stats.loc[dept_stats["Efficiency_Score_mean"].idxmax()]
        worst_dept = dept_stats.loc[dept_stats["Efficiency_Score_mean"].idxmin()]
        
        result = {
            "comparison_table": dept_stats,
            "best_department": {
                "name": best_dept["Department"],
                "efficiency": best_dept["Efficiency_Score_mean"]
            },
            "lowest_department": {
                "name": worst_dept["Department"],
                "efficiency": worst_dept["Efficiency_Score_mean"]
            }
        }
        
        logger.info("✅ Generated department comparison")
        return result
    
    def generate_all_reports(self, output_dir: Optional[str] = None) -> Dict[str, pd.DataFrame]:
        """Generate all reports and optionally save to files."""
        reports = {
            "department_summary": self.department_summary(),
            "daily_summary": self.daily_summary(),
            "weekly_summary": self.weekly_summary(),
        }
        
        rankings = self.employee_ranking()
        reports["top_performers"] = rankings.get("top_performers", pd.DataFrame())
        reports["bottom_performers"] = rankings.get("bottom_performers", pd.DataFrame())
        
        comparison = self.department_comparison()
        if "comparison_table" in comparison:
            reports["department_comparison"] = comparison["comparison_table"]
        
        # Save to Excel if output directory specified
        if output_dir:
            output_path = Path(output_dir)
            output_path.mkdir(parents=True, exist_ok=True)
            
            # Save as multi-sheet Excel
            excel_path = output_path / f"efficiency_report_{datetime.now().strftime('%Y%m%d')}.xlsx"
            with pd.ExcelWriter(excel_path, engine="openpyxl") as writer:
                for name, df in reports.items():
                    if not df.empty:
                        df.to_excel(writer, sheet_name=name[:31], index=False)  # Excel limits sheet names to 31 chars
            
            logger.info(f"💾 Saved reports to {excel_path}")
            
            # Also save JSON summary
            json_path = output_path / f"summary_{datetime.now().strftime('%Y%m%d')}.json"
            summary_json = {
                "generated_at": datetime.now().isoformat(),
                "total_records": len(self.df),
                "date_range": {
                    "start": str(self.df["Date"].min()) if "Date" in self.df.columns else None,
                    "end": str(self.df["Date"].max()) if "Date" in self.df.columns else None,
                },
                "departments": self.df["Department"].nunique() if "Department" in self.df.columns else 0,
                "employees": self.df["Employee"].nunique() if "Employee" in self.df.columns else 0,
                "avg_efficiency": float(self.df["Efficiency_Score"].mean()) if "Efficiency_Score" in self.df.columns else 0,
            }
            
            with open(json_path, "w") as f:
                json.dump(summary_json, f, indent=2)
            
            logger.info(f"💾 Saved summary to {json_path}")
        
        return reports


def generate_reports(input_file: str = None, output_dir: str = None):
    """
    Generate all reports from cleaned data.
    
    Args:
        input_file: Path to cleaned data CSV
        output_dir: Directory to save reports
    """
    input_path = Path(input_file) if input_file else DATA_FILES["cleaned"]
    output_path = output_dir or str(DATA_DIR / "reports")
    
    if not input_path.exists():
        logger.error(f"Input file not found: {input_path}")
        return
    
    df = pd.read_csv(input_path)
    logger.info(f"Loaded {len(df)} records from {input_path.name}")
    
    generator = ReportGenerator(df)
    reports = generator.generate_all_reports(output_path)
    
    print("\n📊 REPORT SUMMARY")
    print("=" * 50)
    for name, df in reports.items():
        print(f"  {name}: {len(df)} rows")
    print("=" * 50)
    
    return reports


if __name__ == "__main__":
    generate_reports()
