# Flask REST API for Operational Efficiency
from flask import Flask, jsonify
from flask_cors import CORS
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).parent.parent))

from config import API_CONFIG
from utils.logger import get_logger

logger = get_logger(__name__)


def create_app():
    """Application factory for Flask app."""
    app = Flask(__name__)
    
    # Configuration
    app.config["SECRET_KEY"] = API_CONFIG["secret_key"]
    app.config["JSON_SORT_KEYS"] = False
    
    # Enable CORS for all routes
    CORS(app, resources={r"/api/*": {"origins": "*"}})
    
    # Register blueprints
    from .routes import api_bp
    app.register_blueprint(api_bp, url_prefix="/api")
    
    # Root route
    @app.route("/")
    def index():
        return jsonify({
            "name": "Operational Efficiency API",
            "version": "1.0.0",
            "endpoints": {
                "health": "/api/health",
                "metrics": "/api/metrics",
                "summary": "/api/summary",
                "departments": "/api/departments",
                "employees": "/api/employees",
            }
        })
    
    # Error handlers
    @app.errorhandler(404)
    def not_found(error):
        return jsonify({"error": "Not found", "message": str(error)}), 404
    
    @app.errorhandler(500)
    def internal_error(error):
        logger.error(f"Internal error: {error}")
        return jsonify({"error": "Internal server error", "message": str(error)}), 500
    
    logger.info("✅ Flask app created successfully")
    return app


def run_server():
    """Run the development server."""
    app = create_app()
    
    # Initialize database
    from database import init_database
    init_database()
    
    host = API_CONFIG["host"]
    port = API_CONFIG["port"]
    debug = API_CONFIG["debug"]
    
    logger.info(f"🚀 Starting server on http://{host}:{port}")
    app.run(host=host, port=port, debug=debug)


if __name__ == "__main__":
    run_server()
