# System Health Monitor for Operational Efficiency
import sys
from pathlib import Path
from datetime import datetime, timedelta
import pandas as pd
import json

sys.path.insert(0, str(Path(__file__).parent.parent))

from utils.logger import get_logger
from config import DATA_FILES, DATA_DIR

logger = get_logger(__name__)


class HealthMonitor:
    """Monitors the health of the operational efficiency system."""
    
    def __init__(self):
        self.checks = []
        self.status = "unknown"
    
    def check_data_freshness(self, max_age_hours: int = 168) -> dict:
        """
        Check if data files are fresh (updated within max_age_hours).
        Default is 168 hours (1 week).
        """
        results = {
            "check": "data_freshness",
            "status": "pass",
            "files": {}
        }
        
        now = datetime.now()
        
        for name, path in DATA_FILES.items():
            if path.exists():
                mod_time = datetime.fromtimestamp(path.stat().st_mtime)
                age_hours = (now - mod_time).total_seconds() / 3600
                
                file_status = {
                    "exists": True,
                    "modified": mod_time.isoformat(),
                    "age_hours": round(age_hours, 2),
                    "fresh": age_hours <= max_age_hours
                }
                
                if not file_status["fresh"]:
                    results["status"] = "warning"
                    logger.warning(f"⚠️ {name} is {age_hours:.0f} hours old (max: {max_age_hours})")
            else:
                file_status = {"exists": False}
                results["status"] = "fail"
                logger.error(f"❌ {name} file not found: {path}")
            
            results["files"][name] = file_status
        
        self.checks.append(results)
        return results
    
    def check_data_quality(self) -> dict:
        """Check data quality in cleaned data file."""
        results = {
            "check": "data_quality",
            "status": "pass",
            "issues": []
        }
        
        cleaned_file = DATA_FILES.get("cleaned")
        
        if not cleaned_file or not cleaned_file.exists():
            results["status"] = "fail"
            results["issues"].append("Cleaned data file not found")
            self.checks.append(results)
            return results
        
        try:
            df = pd.read_csv(cleaned_file)
            
            # Check for empty data
            if df.empty:
                results["status"] = "fail"
                results["issues"].append("Data file is empty")
                self.checks.append(results)
                return results
            
            results["record_count"] = len(df)
            
            # Check for missing values
            missing_pct = (df.isnull().sum() / len(df) * 100).to_dict()
            high_missing = {col: pct for col, pct in missing_pct.items() if pct > 10}
            
            if high_missing:
                results["issues"].append(f"High missing values: {high_missing}")
                results["status"] = "warning"
            
            # Check for required columns
            required_cols = ["Date", "Employee", "Output", "Hours_Worked", "Efficiency_Score"]
            missing_cols = [col for col in required_cols if col not in df.columns]
            
            if missing_cols:
                results["issues"].append(f"Missing required columns: {missing_cols}")
                results["status"] = "fail"
            
            # Check for outliers in efficiency
            if "Efficiency_Score" in df.columns:
                efficiency = df["Efficiency_Score"]
                mean = efficiency.mean()
                std = efficiency.std()
                outliers = ((efficiency < mean - 3*std) | (efficiency > mean + 3*std)).sum()
                
                if outliers > 0:
                    results["issues"].append(f"{outliers} outlier records detected")
                    results["status"] = "warning" if results["status"] == "pass" else results["status"]
            
            results["columns"] = list(df.columns)
            
        except Exception as e:
            results["status"] = "fail"
            results["issues"].append(f"Error reading file: {str(e)}")
            logger.error(f"Data quality check failed: {e}")
        
        self.checks.append(results)
        return results
    
    def check_disk_space(self, min_mb: int = 100) -> dict:
        """Check available disk space."""
        import shutil
        
        results = {
            "check": "disk_space",
            "status": "pass"
        }
        
        try:
            total, used, free = shutil.disk_usage(DATA_DIR)
            free_mb = free // (1024 * 1024)
            
            results["free_mb"] = free_mb
            results["total_mb"] = total // (1024 * 1024)
            results["used_percent"] = round(used / total * 100, 2)
            
            if free_mb < min_mb:
                results["status"] = "fail"
                logger.error(f"❌ Low disk space: {free_mb}MB available")
            elif free_mb < min_mb * 2:
                results["status"] = "warning"
                logger.warning(f"⚠️ Disk space getting low: {free_mb}MB available")
            
        except Exception as e:
            results["status"] = "unknown"
            results["error"] = str(e)
        
        self.checks.append(results)
        return results
    
    def check_logs(self, max_errors: int = 10) -> dict:
        """Check recent logs for errors."""
        results = {
            "check": "logs",
            "status": "pass",
            "error_count": 0
        }
        
        from config import LOGS_DIR
        
        try:
            log_files = list(LOGS_DIR.glob("*.log"))
            recent_errors = []
            
            for log_file in log_files:
                if log_file.stat().st_size > 0:
                    with open(log_file, "r", encoding="utf-8", errors="ignore") as f:
                        lines = f.readlines()[-100:]  # Last 100 lines
                        errors = [l.strip() for l in lines if "ERROR" in l or "CRITICAL" in l]
                        recent_errors.extend(errors[-5:])  # Last 5 errors per file
            
            results["error_count"] = len(recent_errors)
            results["recent_errors"] = recent_errors[:max_errors]
            
            if len(recent_errors) > max_errors:
                results["status"] = "warning"
                logger.warning(f"⚠️ {len(recent_errors)} errors found in logs")
            
        except Exception as e:
            results["status"] = "unknown"
            results["error"] = str(e)
        
        self.checks.append(results)
        return results
    
    def run_all_checks(self) -> dict:
        """Run all health checks and return summary."""
        self.checks = []
        
        logger.info("🏥 Running health checks...")
        
        self.check_data_freshness()
        self.check_data_quality()
        self.check_disk_space()
        self.check_logs()
        
        # Determine overall status
        statuses = [c["status"] for c in self.checks]
        
        if "fail" in statuses:
            self.status = "unhealthy"
        elif "warning" in statuses:
            self.status = "degraded"
        else:
            self.status = "healthy"
        
        summary = {
            "timestamp": datetime.now().isoformat(),
            "status": self.status,
            "checks": self.checks,
            "check_count": len(self.checks),
            "passed": sum(1 for s in statuses if s == "pass"),
            "warnings": sum(1 for s in statuses if s == "warning"),
            "failed": sum(1 for s in statuses if s == "fail")
        }
        
        # Log summary
        icon = {"healthy": "✅", "degraded": "⚠️", "unhealthy": "❌"}.get(self.status, "❓")
        logger.info(f"{icon} System status: {self.status.upper()}")
        logger.info(f"   Passed: {summary['passed']}, Warnings: {summary['warnings']}, Failed: {summary['failed']}")
        
        return summary
    
    def save_report(self, output_path: str = None):
        """Save health report to file."""
        if not output_path:
            output_path = DATA_DIR / "reports" / f"health_report_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json"
        
        output_path = Path(output_path)
        output_path.parent.mkdir(parents=True, exist_ok=True)
        
        report = self.run_all_checks()
        
        with open(output_path, "w") as f:
            json.dump(report, f, indent=2)
        
        logger.info(f"💾 Health report saved to {output_path}")
        return report


def main():
    """Run health monitoring."""
    monitor = HealthMonitor()
    report = monitor.run_all_checks()
    
    print("\n" + "=" * 60)
    print("🏥 SYSTEM HEALTH REPORT")
    print("=" * 60)
    print(f"Status: {report['status'].upper()}")
    print(f"Timestamp: {report['timestamp']}")
    print(f"Checks: {report['check_count']} total")
    print(f"  ✅ Passed: {report['passed']}")
    print(f"  ⚠️ Warnings: {report['warnings']}")
    print(f"  ❌ Failed: {report['failed']}")
    print("=" * 60)
    
    for check in report["checks"]:
        icon = {"pass": "✅", "warning": "⚠️", "fail": "❌"}.get(check["status"], "❓")
        print(f"\n{icon} {check['check'].upper()}")
        
        if "issues" in check and check["issues"]:
            for issue in check["issues"]:
                print(f"   - {issue}")
    
    return report


if __name__ == "__main__":
    main()
