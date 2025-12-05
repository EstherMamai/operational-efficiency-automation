# Operational Efficiency Automation - Configuration
import os
from pathlib import Path
from dotenv import load_dotenv

# Load environment variables from .env file
load_dotenv()

# Base paths
BASE_DIR = Path(__file__).parent
DATA_DIR = BASE_DIR / "data"
DASHBOARD_DIR = BASE_DIR / "dashboard"
LOGS_DIR = BASE_DIR / "logs"
WEB_DIR = BASE_DIR / "web"

# Create directories if they don't exist
LOGS_DIR.mkdir(exist_ok=True)

# Environment
ENV = os.getenv("APP_ENV", "development")  # development, staging, production

# Database configuration
DATABASE_CONFIG = {
    "development": {
        "driver": "sqlite",
        "database": str(BASE_DIR / "efficiency.db"),
    },
    "production": {
        "driver": os.getenv("DB_DRIVER", "postgresql"),
        "host": os.getenv("DB_HOST", "localhost"),
        "port": os.getenv("DB_PORT", "5432"),
        "database": os.getenv("DB_NAME", "efficiency_db"),
        "user": os.getenv("DB_USER", "admin"),
        "password": os.getenv("DB_PASSWORD", ""),
    }
}

def get_database_url():
    """Get database URL based on environment."""
    config = DATABASE_CONFIG.get(ENV, DATABASE_CONFIG["development"])
    if config["driver"] == "sqlite":
        return f"sqlite:///{config['database']}"
    return f"{config['driver']}://{config['user']}:{config['password']}@{config['host']}:{config['port']}/{config['database']}"

# API configuration
API_CONFIG = {
    "host": os.getenv("API_HOST", "0.0.0.0"),
    "port": int(os.getenv("API_PORT", 5000)),
    "debug": ENV == "development",
    "secret_key": os.getenv("SECRET_KEY", "dev-secret-key-change-in-production"),
}

# Data files
DATA_FILES = {
    "sales": DATA_DIR / "sales.xlsx",
    "operations": DATA_DIR / "operations.xlsx",
    "finance": DATA_DIR / "finance.xlsx",
    "combined": DATA_DIR / "combined_data.csv",
    "cleaned": DATA_DIR / "cleaned_data.csv",
    "dashboard_export": DASHBOARD_DIR / "cleaned_data.csv",
}

# Scheduler configuration
SCHEDULER_CONFIG = {
    "run_day": os.getenv("SCHEDULER_DAY", "monday"),
    "run_time": os.getenv("SCHEDULER_TIME", "07:00"),
    "retry_attempts": int(os.getenv("SCHEDULER_RETRIES", 3)),
    "retry_delay_minutes": int(os.getenv("SCHEDULER_RETRY_DELAY", 5)),
}

# Email notifications (optional)
EMAIL_CONFIG = {
    "enabled": os.getenv("EMAIL_ENABLED", "false").lower() == "true",
    "smtp_server": os.getenv("SMTP_SERVER", "smtp.gmail.com"),
    "smtp_port": int(os.getenv("SMTP_PORT", 587)),
    "sender_email": os.getenv("SENDER_EMAIL", ""),
    "sender_password": os.getenv("SENDER_PASSWORD", ""),
    "recipient_emails": os.getenv("RECIPIENT_EMAILS", "").split(","),
}

# Data validation thresholds
VALIDATION_CONFIG = {
    "max_hours_per_day": 24,
    "min_hours_per_day": 0,
    "max_output": 10000,
    "min_output": 0,
    "efficiency_warning_threshold": 5.0,  # Low efficiency warning
    "efficiency_outlier_threshold": 50.0,  # Unusually high efficiency
}

# KPI calculation settings
KPI_CONFIG = {
    "moving_average_window": 7,  # Days for trend calculation
    "quality_weight": 0.5,  # Weight for quality in productivity index
}

# Logging configuration
LOG_CONFIG = {
    "level": os.getenv("LOG_LEVEL", "INFO"),
    "format": "%(asctime)s - %(name)s - %(levelname)s - %(message)s",
    "date_format": "%Y-%m-%d %H:%M:%S",
    "max_bytes": 10 * 1024 * 1024,  # 10 MB
    "backup_count": 5,
}

# Print current environment on import (for debugging)
if __name__ == "__main__":
    print(f"Environment: {ENV}")
    print(f"Database URL: {get_database_url()}")
    print(f"API Config: {API_CONFIG}")
