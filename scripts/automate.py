# Enhanced Automation Scheduler with Retry Logic and Notifications
import schedule
import time
import subprocess
import sys
from pathlib import Path
from datetime import datetime
import smtplib
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart

sys.path.insert(0, str(Path(__file__).parent.parent))

from utils.logger import get_logger, log_execution_time
from utils.exceptions import SchedulerError
from config import SCHEDULER_CONFIG, EMAIL_CONFIG

logger = get_logger(__name__)


class WorkflowRunner:
    """Manages the execution of automated workflows."""
    
    def __init__(self):
        self.config = SCHEDULER_CONFIG
        self.scripts_dir = Path(__file__).parent
        self.last_run = None
        self.last_status = None
        self.run_count = 0
        self.error_count = 0
    
    def run_script(self, script_name: str, attempt: int = 1) -> bool:
        """
        Run a single script with retry logic.
        
        Args:
            script_name: Name of the script to run
            attempt: Current attempt number
            
        Returns:
            True if successful, False otherwise
        """
        script_path = self.scripts_dir / script_name
        max_attempts = self.config["retry_attempts"]
        
        logger.info(f"Running {script_name} (attempt {attempt}/{max_attempts})...")
        
        try:
            result = subprocess.run(
                [sys.executable, str(script_path)],
                capture_output=True,
                text=True,
                timeout=300  # 5 minute timeout
            )
            
            if result.returncode == 0:
                logger.info(f"✅ {script_name} completed successfully")
                return True
            else:
                logger.error(f"❌ {script_name} failed: {result.stderr}")
                
                # Retry if attempts remaining
                if attempt < max_attempts:
                    delay = self.config["retry_delay_minutes"] * 60
                    logger.info(f"Retrying in {self.config['retry_delay_minutes']} minutes...")
                    time.sleep(delay)
                    return self.run_script(script_name, attempt + 1)
                
                return False
                
        except subprocess.TimeoutExpired:
            logger.error(f"⏱️ {script_name} timed out")
            return False
        except Exception as e:
            logger.error(f"Error running {script_name}: {e}")
            return False
    
    @log_execution_time(logger)
    def run_workflow(self) -> dict:
        """
        Run the complete data processing workflow.
        
        Returns:
            Dictionary with workflow results
        """
        self.run_count += 1
        start_time = datetime.now()
        
        logger.info("🚀 Starting automated workflow...")
        logger.info(f"Run #{self.run_count} at {start_time.isoformat()}")
        
        results = {
            "run_id": self.run_count,
            "start_time": start_time.isoformat(),
            "scripts": {},
            "success": True,
            "errors": []
        }
        
        # Define workflow steps
        workflow_scripts = [
            "data_validator.py",
            "clean_transform.py",
            "aggregate_reports.py",
            "push_to_powerbi.py"
        ]
        
        for script in workflow_scripts:
            script_path = self.scripts_dir / script
            
            if not script_path.exists():
                logger.warning(f"⚠️ Script not found: {script}, skipping...")
                continue
            
            success = self.run_script(script)
            results["scripts"][script] = "success" if success else "failed"
            
            if not success:
                results["success"] = False
                results["errors"].append(script)
                self.error_count += 1
        
        # Record completion
        end_time = datetime.now()
        duration = (end_time - start_time).total_seconds()
        results["end_time"] = end_time.isoformat()
        results["duration_seconds"] = duration
        
        self.last_run = end_time
        self.last_status = "success" if results["success"] else "failed"
        
        # Log summary
        if results["success"]:
            logger.info(f"✅ Workflow completed successfully in {duration:.2f}s")
        else:
            logger.error(f"❌ Workflow completed with errors in {duration:.2f}s")
            logger.error(f"Failed scripts: {results['errors']}")
        
        # Send notification
        self.send_notification(results)
        
        return results
    
    def send_notification(self, results: dict):
        """Send email notification about workflow results."""
        if not EMAIL_CONFIG["enabled"]:
            logger.debug("Email notifications disabled")
            return
        
        try:
            subject = f"[Efficiency Automation] Workflow {'✅ Success' if results['success'] else '❌ Failed'}"
            
            body = f"""
Automated Workflow Report
========================

Run ID: {results['run_id']}
Status: {'SUCCESS' if results['success'] else 'FAILED'}
Start Time: {results['start_time']}
End Time: {results['end_time']}
Duration: {results['duration_seconds']:.2f} seconds

Script Results:
"""
            for script, status in results['scripts'].items():
                icon = '✅' if status == 'success' else '❌'
                body += f"  {icon} {script}: {status}\n"
            
            if results['errors']:
                body += f"\nErrors: {', '.join(results['errors'])}\n"
            
            body += f"\n\nTotal Runs: {self.run_count}\nTotal Errors: {self.error_count}"
            
            # Create email
            msg = MIMEMultipart()
            msg['From'] = EMAIL_CONFIG["sender_email"]
            msg['To'] = ", ".join(EMAIL_CONFIG["recipient_emails"])
            msg['Subject'] = subject
            msg.attach(MIMEText(body, 'plain'))
            
            # Send email
            with smtplib.SMTP(EMAIL_CONFIG["smtp_server"], EMAIL_CONFIG["smtp_port"]) as server:
                server.starttls()
                server.login(EMAIL_CONFIG["sender_email"], EMAIL_CONFIG["sender_password"])
                server.send_message(msg)
            
            logger.info("📧 Notification email sent successfully")
            
        except Exception as e:
            logger.error(f"Failed to send notification: {e}")
    
    def get_status(self) -> dict:
        """Get current scheduler status."""
        return {
            "last_run": self.last_run.isoformat() if self.last_run else None,
            "last_status": self.last_status,
            "total_runs": self.run_count,
            "total_errors": self.error_count,
            "next_run": self._get_next_run_time(),
            "schedule": {
                "day": self.config["run_day"],
                "time": self.config["run_time"]
            }
        }
    
    def _get_next_run_time(self) -> str:
        """Calculate next scheduled run time."""
        jobs = schedule.get_jobs()
        if jobs:
            next_run = jobs[0].next_run
            return next_run.isoformat() if next_run else "Not scheduled"
        return "Not scheduled"


def setup_scheduler(runner: WorkflowRunner):
    """Configure the scheduler based on config."""
    run_day = SCHEDULER_CONFIG["run_day"].lower()
    run_time = SCHEDULER_CONFIG["run_time"]
    
    # Schedule based on day
    if run_day == "monday":
        schedule.every().monday.at(run_time).do(runner.run_workflow)
    elif run_day == "tuesday":
        schedule.every().tuesday.at(run_time).do(runner.run_workflow)
    elif run_day == "wednesday":
        schedule.every().wednesday.at(run_time).do(runner.run_workflow)
    elif run_day == "thursday":
        schedule.every().thursday.at(run_time).do(runner.run_workflow)
    elif run_day == "friday":
        schedule.every().friday.at(run_time).do(runner.run_workflow)
    elif run_day == "saturday":
        schedule.every().saturday.at(run_time).do(runner.run_workflow)
    elif run_day == "sunday":
        schedule.every().sunday.at(run_time).do(runner.run_workflow)
    elif run_day == "daily":
        schedule.every().day.at(run_time).do(runner.run_workflow)
    else:
        # Default to Monday
        schedule.every().monday.at(run_time).do(runner.run_workflow)
    
    logger.info(f"📅 Scheduled workflow for {run_day} at {run_time}")


def run_once():
    """Run the workflow once immediately (for testing)."""
    runner = WorkflowRunner()
    return runner.run_workflow()


def main():
    """Main function to start the scheduler."""
    logger.info("=" * 60)
    logger.info("🚀 OPERATIONAL EFFICIENCY AUTOMATION SCHEDULER")
    logger.info("=" * 60)
    
    runner = WorkflowRunner()
    setup_scheduler(runner)
    
    # Print status
    status = runner.get_status()
    logger.info(f"Schedule: {status['schedule']['day']} at {status['schedule']['time']}")
    logger.info(f"Next run: {status['next_run']}")
    logger.info("")
    logger.info("Press Ctrl+C to stop the scheduler")
    logger.info("=" * 60)
    
    try:
        while True:
            schedule.run_pending()
            time.sleep(60)  # Check every minute
    except KeyboardInterrupt:
        logger.info("\n⏹️ Scheduler stopped by user")
        logger.info(f"Total runs: {runner.run_count}")
        logger.info(f"Total errors: {runner.error_count}")


if __name__ == "__main__":
    import argparse
    
    parser = argparse.ArgumentParser(description="Operational Efficiency Automation Scheduler")
    parser.add_argument("--run-now", action="store_true", help="Run the workflow immediately")
    parser.add_argument("--status", action="store_true", help="Show scheduler status")
    
    args = parser.parse_args()
    
    if args.run_now:
        logger.info("Running workflow immediately...")
        results = run_once()
        print(f"\nResults: {results}")
    elif args.status:
        runner = WorkflowRunner()
        setup_scheduler(runner)
        status = runner.get_status()
        print("\nScheduler Status:")
        for key, value in status.items():
            print(f"  {key}: {value}")
    else:
        main()