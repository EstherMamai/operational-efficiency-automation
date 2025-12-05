# SQLAlchemy Database Models
from datetime import datetime
from sqlalchemy import (
    Column, Integer, String, Float, DateTime, Boolean, 
    ForeignKey, Text, Date, UniqueConstraint, Index
)
from sqlalchemy.orm import relationship, declarative_base

Base = declarative_base()


class Employee(Base):
    """Employee master data."""
    __tablename__ = "employees"
    
    id = Column(Integer, primary_key=True, autoincrement=True)
    name = Column(String(100), nullable=False, unique=True)
    department = Column(String(50), nullable=False)
    email = Column(String(100), nullable=True)
    hire_date = Column(Date, nullable=True)
    is_active = Column(Boolean, default=True)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    # Relationships
    daily_metrics = relationship("DailyMetric", back_populates="employee", cascade="all, delete-orphan")
    
    def __repr__(self):
        return f"<Employee(id={self.id}, name='{self.name}', department='{self.department}')>"
    
    def to_dict(self):
        return {
            "id": self.id,
            "name": self.name,
            "department": self.department,
            "email": self.email,
            "hire_date": str(self.hire_date) if self.hire_date else None,
            "is_active": self.is_active,
        }


class DailyMetric(Base):
    """Daily efficiency metrics for each employee."""
    __tablename__ = "daily_metrics"
    
    id = Column(Integer, primary_key=True, autoincrement=True)
    employee_id = Column(Integer, ForeignKey("employees.id"), nullable=False)
    date = Column(Date, nullable=False)
    output = Column(Float, nullable=False, default=0)
    hours_worked = Column(Float, nullable=False, default=0)
    efficiency_score = Column(Float, nullable=True)
    productivity_index = Column(Float, nullable=True)
    hourly_output = Column(Float, nullable=True)
    performance_rating = Column(Integer, nullable=True)
    trend_score = Column(Float, nullable=True)
    is_anomaly = Column(Boolean, default=False)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    # Relationships
    employee = relationship("Employee", back_populates="daily_metrics")
    
    # Unique constraint for employee + date
    __table_args__ = (
        UniqueConstraint("employee_id", "date", name="uq_employee_date"),
        Index("ix_daily_metrics_date", "date"),
        Index("ix_daily_metrics_employee_date", "employee_id", "date"),
    )
    
    def __repr__(self):
        return f"<DailyMetric(id={self.id}, employee_id={self.employee_id}, date={self.date}, efficiency={self.efficiency_score})>"
    
    def to_dict(self):
        return {
            "id": self.id,
            "employee_id": self.employee_id,
            "employee_name": self.employee.name if self.employee else None,
            "department": self.employee.department if self.employee else None,
            "date": str(self.date),
            "output": self.output,
            "hours_worked": self.hours_worked,
            "efficiency_score": self.efficiency_score,
            "productivity_index": self.productivity_index,
            "hourly_output": self.hourly_output,
            "performance_rating": self.performance_rating,
            "trend_score": self.trend_score,
            "is_anomaly": self.is_anomaly,
        }


class DepartmentSummary(Base):
    """Aggregated department statistics."""
    __tablename__ = "department_summaries"
    
    id = Column(Integer, primary_key=True, autoincrement=True)
    department = Column(String(50), nullable=False)
    period_start = Column(Date, nullable=False)
    period_end = Column(Date, nullable=False)
    total_output = Column(Float, default=0)
    total_hours = Column(Float, default=0)
    avg_efficiency = Column(Float, nullable=True)
    min_efficiency = Column(Float, nullable=True)
    max_efficiency = Column(Float, nullable=True)
    employee_count = Column(Integer, default=0)
    anomaly_count = Column(Integer, default=0)
    created_at = Column(DateTime, default=datetime.utcnow)
    
    __table_args__ = (
        UniqueConstraint("department", "period_start", "period_end", name="uq_dept_period"),
        Index("ix_dept_summary_department", "department"),
    )
    
    def __repr__(self):
        return f"<DepartmentSummary(department='{self.department}', period={self.period_start} to {self.period_end})>"
    
    def to_dict(self):
        return {
            "id": self.id,
            "department": self.department,
            "period_start": str(self.period_start),
            "period_end": str(self.period_end),
            "total_output": self.total_output,
            "total_hours": self.total_hours,
            "avg_efficiency": self.avg_efficiency,
            "min_efficiency": self.min_efficiency,
            "max_efficiency": self.max_efficiency,
            "employee_count": self.employee_count,
            "anomaly_count": self.anomaly_count,
        }


class AuditLog(Base):
    """Audit trail for data changes."""
    __tablename__ = "audit_logs"
    
    id = Column(Integer, primary_key=True, autoincrement=True)
    table_name = Column(String(50), nullable=False)
    record_id = Column(Integer, nullable=True)
    action = Column(String(20), nullable=False)  # INSERT, UPDATE, DELETE
    old_values = Column(Text, nullable=True)  # JSON string
    new_values = Column(Text, nullable=True)  # JSON string
    changed_by = Column(String(100), nullable=True)
    changed_at = Column(DateTime, default=datetime.utcnow)
    
    __table_args__ = (
        Index("ix_audit_table", "table_name"),
        Index("ix_audit_action", "action"),
        Index("ix_audit_changed_at", "changed_at"),
    )
    
    def __repr__(self):
        return f"<AuditLog(id={self.id}, table='{self.table_name}', action='{self.action}')>"
    
    def to_dict(self):
        return {
            "id": self.id,
            "table_name": self.table_name,
            "record_id": self.record_id,
            "action": self.action,
            "changed_by": self.changed_by,
            "changed_at": str(self.changed_at),
        }
