# API Routes for Operational Efficiency
from flask import Blueprint, jsonify, request
from datetime import datetime
from pathlib import Path
import pandas as pd
import sys

sys.path.insert(0, str(Path(__file__).parent.parent))

from utils.logger import get_logger
from database.connection import (
    get_db_session, get_all_metrics, get_summary_stats, 
    import_dataframe, init_database
)
from database.models import Employee, DailyMetric, DepartmentSummary
from config import DATA_FILES

logger = get_logger(__name__)

api_bp = Blueprint("api", __name__)


# ============== Health & Status ==============

@api_bp.route("/health", methods=["GET"])
def health_check():
    """Health check endpoint."""
    return jsonify({
        "status": "healthy",
        "timestamp": datetime.now().isoformat(),
        "version": "1.0.0"
    })


@api_bp.route("/status", methods=["GET"])
def status():
    """Get system status and database statistics."""
    try:
        stats = get_summary_stats()
        return jsonify({
            "status": "operational",
            "database": stats,
            "timestamp": datetime.now().isoformat()
        })
    except Exception as e:
        logger.error(f"Status check failed: {e}")
        return jsonify({"error": str(e)}), 500


# ============== Metrics ==============

@api_bp.route("/metrics", methods=["GET"])
def get_metrics():
    """
    Get efficiency metrics with optional filters.
    
    Query params:
        - department: Filter by department name
        - employee: Filter by employee name (partial match)
        - start_date: Filter from date (YYYY-MM-DD)
        - end_date: Filter to date (YYYY-MM-DD)
        - limit: Max records (default 100)
    """
    try:
        department = request.args.get("department")
        employee = request.args.get("employee")
        start_date = request.args.get("start_date")
        end_date = request.args.get("end_date")
        limit = int(request.args.get("limit", 100))
        
        metrics = get_all_metrics(
            department=department,
            employee=employee,
            start_date=start_date,
            end_date=end_date,
            limit=limit
        )
        
        return jsonify({
            "count": len(metrics),
            "data": metrics,
            "filters": {
                "department": department,
                "employee": employee,
                "start_date": start_date,
                "end_date": end_date,
            }
        })
    except Exception as e:
        logger.error(f"Error fetching metrics: {e}")
        return jsonify({"error": str(e)}), 500


@api_bp.route("/metrics/department/<department>", methods=["GET"])
def get_department_metrics(department):
    """Get metrics for a specific department."""
    try:
        metrics = get_all_metrics(department=department)
        
        if not metrics:
            return jsonify({"error": f"No data found for department: {department}"}), 404
        
        # Calculate department stats
        df = pd.DataFrame(metrics)
        stats = {
            "department": department,
            "total_records": len(metrics),
            "avg_efficiency": round(df["efficiency_score"].mean(), 2) if "efficiency_score" in df else None,
            "total_output": df["output"].sum() if "output" in df else None,
            "total_hours": df["hours_worked"].sum() if "hours_worked" in df else None,
            "employees": df["employee_name"].nunique() if "employee_name" in df else None,
        }
        
        return jsonify({
            "stats": stats,
            "data": metrics
        })
    except Exception as e:
        logger.error(f"Error fetching department metrics: {e}")
        return jsonify({"error": str(e)}), 500


@api_bp.route("/metrics/employee/<employee>", methods=["GET"])
def get_employee_metrics(employee):
    """Get metrics for a specific employee."""
    try:
        metrics = get_all_metrics(employee=employee)
        
        if not metrics:
            return jsonify({"error": f"No data found for employee: {employee}"}), 404
        
        # Calculate employee stats
        df = pd.DataFrame(metrics)
        stats = {
            "employee": employee,
            "department": metrics[0].get("department") if metrics else None,
            "total_records": len(metrics),
            "avg_efficiency": round(df["efficiency_score"].mean(), 2) if "efficiency_score" in df else None,
            "total_output": df["output"].sum() if "output" in df else None,
            "total_hours": df["hours_worked"].sum() if "hours_worked" in df else None,
            "best_day": df.loc[df["efficiency_score"].idxmax()]["date"] if "efficiency_score" in df and len(df) > 0 else None,
        }
        
        return jsonify({
            "stats": stats,
            "data": metrics
        })
    except Exception as e:
        logger.error(f"Error fetching employee metrics: {e}")
        return jsonify({"error": str(e)}), 500


# ============== Summary ==============

@api_bp.route("/summary", methods=["GET"])
def get_summary():
    """Get dashboard summary with key stats."""
    try:
        stats = get_summary_stats()
        
        # Get recent metrics for trend
        recent_metrics = get_all_metrics(limit=50)
        
        if recent_metrics:
            df = pd.DataFrame(recent_metrics)
            trend_data = df.groupby("date").agg({
                "efficiency_score": "mean",
                "output": "sum"
            }).reset_index().to_dict(orient="records")
        else:
            trend_data = []
        
        return jsonify({
            "overview": stats,
            "trend": trend_data[-7:],  # Last 7 days
            "generated_at": datetime.now().isoformat()
        })
    except Exception as e:
        logger.error(f"Error generating summary: {e}")
        return jsonify({"error": str(e)}), 500


# ============== Departments ==============

@api_bp.route("/departments", methods=["GET"])
def get_departments():
    """Get list of all departments with stats."""
    try:
        with get_db_session() as session:
            from sqlalchemy import func
            
            results = session.query(
                Employee.department,
                func.count(Employee.id).label("employee_count")
            ).group_by(Employee.department).all()
            
            departments = [
                {"name": dept, "employee_count": count}
                for dept, count in results
            ]
        
        return jsonify({
            "count": len(departments),
            "departments": departments
        })
    except Exception as e:
        logger.error(f"Error fetching departments: {e}")
        return jsonify({"error": str(e)}), 500


# ============== Employees ==============

@api_bp.route("/employees", methods=["GET"])
def get_employees():
    """Get list of all employees."""
    try:
        department = request.args.get("department")
        
        with get_db_session() as session:
            query = session.query(Employee)
            if department:
                query = query.filter(Employee.department == department.lower())
            
            employees = [emp.to_dict() for emp in query.all()]
        
        return jsonify({
            "count": len(employees),
            "employees": employees
        })
    except Exception as e:
        logger.error(f"Error fetching employees: {e}")
        return jsonify({"error": str(e)}), 500


@api_bp.route("/employees/<int:employee_id>", methods=["GET"])
def get_employee(employee_id):
    """Get a specific employee by ID."""
    try:
        with get_db_session() as session:
            employee = session.query(Employee).filter(Employee.id == employee_id).first()
            
            if not employee:
                return jsonify({"error": f"Employee not found: {employee_id}"}), 404
            
            return jsonify(employee.to_dict())
    except Exception as e:
        logger.error(f"Error fetching employee: {e}")
        return jsonify({"error": str(e)}), 500


# ============== Data Management ==============

@api_bp.route("/refresh", methods=["POST"])
def refresh_data():
    """
    Trigger data refresh - re-import from cleaned CSV.
    """
    try:
        cleaned_file = DATA_FILES["cleaned"]
        
        if not cleaned_file.exists():
            return jsonify({"error": "Cleaned data file not found"}), 404
        
        # Initialize database if needed
        init_database()
        
        # Import data
        df = pd.read_csv(cleaned_file)
        stats = import_dataframe(df)
        
        return jsonify({
            "message": "Data refresh completed",
            "stats": stats,
            "timestamp": datetime.now().isoformat()
        })
    except Exception as e:
        logger.error(f"Data refresh failed: {e}")
        return jsonify({"error": str(e)}), 500


# ============== Rankings ==============

@api_bp.route("/rankings/top", methods=["GET"])
def get_top_performers():
    """Get top performing employees."""
    try:
        limit = int(request.args.get("limit", 10))
        metrics = get_all_metrics(limit=500)
        
        if not metrics:
            return jsonify({"rankings": []})
        
        df = pd.DataFrame(metrics)
        rankings = df.groupby("employee_name").agg({
            "efficiency_score": "mean",
            "output": "sum",
            "hours_worked": "sum"
        }).sort_values("efficiency_score", ascending=False).head(limit)
        
        rankings = rankings.reset_index().round(2).to_dict(orient="records")
        
        return jsonify({
            "type": "top_performers",
            "rankings": rankings
        })
    except Exception as e:
        logger.error(f"Error getting rankings: {e}")
        return jsonify({"error": str(e)}), 500


@api_bp.route("/rankings/bottom", methods=["GET"])
def get_bottom_performers():
    """Get bottom performing employees."""
    try:
        limit = int(request.args.get("limit", 10))
        metrics = get_all_metrics(limit=500)
        
        if not metrics:
            return jsonify({"rankings": []})
        
        df = pd.DataFrame(metrics)
        rankings = df.groupby("employee_name").agg({
            "efficiency_score": "mean",
            "output": "sum",
            "hours_worked": "sum"
        }).sort_values("efficiency_score", ascending=True).head(limit)
        
        rankings = rankings.reset_index().round(2).to_dict(orient="records")
        
        return jsonify({
            "type": "needs_improvement",
            "rankings": rankings
        })
    except Exception as e:
        logger.error(f"Error getting rankings: {e}")
        return jsonify({"error": str(e)}), 500
