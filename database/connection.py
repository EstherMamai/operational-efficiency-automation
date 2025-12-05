# Database Connection and Session Management
import pandas as pd
from datetime import datetime
from contextlib import contextmanager
from sqlalchemy import create_engine, event
from sqlalchemy.orm import sessionmaker, Session
from sqlalchemy.pool import StaticPool
from pathlib import Path

import sys
sys.path.insert(0, str(Path(__file__).parent.parent))

from config import get_database_url, ENV
from utils.logger import get_logger
from .models import Base, Employee, DailyMetric, DepartmentSummary, AuditLog

logger = get_logger(__name__)

# Create engine based on environment
database_url = get_database_url()

# For SQLite, use check_same_thread=False for multi-threading support
if database_url.startswith("sqlite"):
    engine = create_engine(
        database_url,
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
        echo=(ENV == "development")
    )
else:
    engine = create_engine(
        database_url,
        pool_size=5,
        max_overflow=10,
        echo=(ENV == "development")
    )

# Create session factory
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)


def init_database():
    """Initialize the database by creating all tables."""
    logger.info(f"Initializing database: {database_url}")
    Base.metadata.create_all(bind=engine)
    logger.info("✅ Database tables created successfully")


def drop_database():
    """Drop all tables (use with caution)."""
    logger.warning("⚠️ Dropping all database tables...")
    Base.metadata.drop_all(bind=engine)
    logger.info("Database tables dropped")


@contextmanager
def get_db_session() -> Session:
    """
    Context manager for database sessions.
    
    Usage:
        with get_db_session() as session:
            session.query(Employee).all()
    """
    session = SessionLocal()
    try:
        yield session
        session.commit()
    except Exception as e:
        session.rollback()
        logger.error(f"Database error: {e}")
        raise
    finally:
        session.close()


def get_or_create_employee(session: Session, name: str, department: str) -> Employee:
    """Get existing employee or create new one."""
    employee = session.query(Employee).filter(Employee.name == name).first()
    if not employee:
        employee = Employee(name=name, department=department)
        session.add(employee)
        session.flush()  # Get the ID
        logger.debug(f"Created new employee: {name}")
    return employee


def import_dataframe(df: pd.DataFrame) -> dict:
    """
    Import a DataFrame into the database.
    
    Args:
        df: DataFrame with columns: Date, Employee, Department, Output, Hours_Worked, etc.
        
    Returns:
        Dictionary with import statistics
    """
    stats = {
        "employees_created": 0,
        "metrics_created": 0,
        "metrics_updated": 0,
        "errors": 0
    }
    
    with get_db_session() as session:
        for _, row in df.iterrows():
            try:
                # Get or create employee
                employee = get_or_create_employee(
                    session,
                    name=row.get("Employee", "Unknown"),
                    department=row.get("Department", "Unknown")
                )
                
                if not employee.id:
                    stats["employees_created"] += 1
                
                # Parse date
                date = pd.to_datetime(row.get("Date")).date()
                
                # Check if metric exists
                existing = session.query(DailyMetric).filter(
                    DailyMetric.employee_id == employee.id,
                    DailyMetric.date == date
                ).first()
                
                metric_data = {
                    "output": float(row.get("Output", 0)),
                    "hours_worked": float(row.get("Hours_Worked", 0)),
                    "efficiency_score": float(row.get("Efficiency_Score", 0)) if pd.notna(row.get("Efficiency_Score")) else None,
                    "productivity_index": float(row.get("Productivity_Index", 0)) if pd.notna(row.get("Productivity_Index")) else None,
                    "hourly_output": float(row.get("Hourly_Output", 0)) if pd.notna(row.get("Hourly_Output")) else None,
                    "performance_rating": int(row.get("Performance_Rating", 0)) if pd.notna(row.get("Performance_Rating")) else None,
                    "trend_score": float(row.get("Trend_Score", 0)) if pd.notna(row.get("Trend_Score")) else None,
                    "is_anomaly": bool(row.get("Is_Anomaly", False)) if pd.notna(row.get("Is_Anomaly")) else False,
                }
                
                if existing:
                    for key, value in metric_data.items():
                        setattr(existing, key, value)
                    existing.updated_at = datetime.utcnow()
                    stats["metrics_updated"] += 1
                else:
                    metric = DailyMetric(
                        employee_id=employee.id,
                        date=date,
                        **metric_data
                    )
                    session.add(metric)
                    stats["metrics_created"] += 1
                    
            except Exception as e:
                logger.error(f"Error importing row: {e}")
                stats["errors"] += 1
    
    logger.info(f"✅ Import complete: {stats}")
    return stats


def get_all_metrics(
    department: str = None,
    employee: str = None,
    start_date: str = None,
    end_date: str = None,
    limit: int = 1000
) -> list:
    """
    Query metrics with optional filters.
    
    Args:
        department: Filter by department
        employee: Filter by employee name
        start_date: Filter from date (YYYY-MM-DD)
        end_date: Filter to date (YYYY-MM-DD)
        limit: Maximum records to return
        
    Returns:
        List of metric dictionaries
    """
    with get_db_session() as session:
        query = session.query(DailyMetric).join(Employee)
        
        if department:
            query = query.filter(Employee.department == department.lower())
        if employee:
            query = query.filter(Employee.name.ilike(f"%{employee}%"))
        if start_date:
            query = query.filter(DailyMetric.date >= start_date)
        if end_date:
            query = query.filter(DailyMetric.date <= end_date)
        
        query = query.order_by(DailyMetric.date.desc()).limit(limit)
        
        return [metric.to_dict() for metric in query.all()]


def get_summary_stats() -> dict:
    """Get overall summary statistics."""
    with get_db_session() as session:
        from sqlalchemy import func
        
        total_employees = session.query(func.count(Employee.id)).scalar()
        total_metrics = session.query(func.count(DailyMetric.id)).scalar()
        avg_efficiency = session.query(func.avg(DailyMetric.efficiency_score)).scalar()
        
        departments = session.query(Employee.department, func.count(Employee.id)).group_by(Employee.department).all()
        
        return {
            "total_employees": total_employees or 0,
            "total_metrics": total_metrics or 0,
            "avg_efficiency": round(avg_efficiency, 2) if avg_efficiency else 0,
            "departments": {dept: count for dept, count in departments}
        }


if __name__ == "__main__":
    # Initialize database
    init_database()
    
    # Test import from CSV
    from config import DATA_FILES
    
    cleaned_file = DATA_FILES["cleaned"]
    if cleaned_file.exists():
        df = pd.read_csv(cleaned_file)
        stats = import_dataframe(df)
        print(f"\nImport stats: {stats}")
        
        summary = get_summary_stats()
        print(f"\nDatabase summary: {summary}")
