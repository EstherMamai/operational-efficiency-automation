# Operational Efficiency Automation

A production-ready operational efficiency tracking and analytics platform with automated data processing, REST API, and interactive dashboards.

## 🚀 Features

- **Automated Data Pipeline**: Weekly scheduled data processing with retry logic
- **Multiple KPIs**: Efficiency Score, Productivity Index, Trend Score, Performance Rating
- **Data Validation**: Schema validation, range checking, anomaly detection
- **REST API**: Flask-based API with comprehensive endpoints
- **Web Dashboard**: Modern, responsive dashboard with dark/light themes
- **Power BI Integration**: Auto-export data for Power BI consumption
- **Database Support**: SQLite (dev) / PostgreSQL (prod) ready
- **Health Monitoring**: System health checks and alerting
- **Email Notifications**: Workflow completion alerts

## 📁 Project Structure

```
operational-efficiency-automation/
├── api/                    # Flask REST API
│   ├── app.py             # Application factory
│   └── routes.py          # API endpoints
├── database/              # Database layer
│   ├── models.py          # SQLAlchemy models
│   └── connection.py      # Session management
├── scripts/               # Processing scripts
│   ├── automate.py        # Scheduler with retries
│   ├── clean_transform.py # Data transformation
│   ├── data_validator.py  # Data validation
│   ├── aggregate_reports.py # Report generation
│   └── monitor.py         # Health monitoring
├── utils/                 # Utilities
│   ├── logger.py          # Logging system
│   └── exceptions.py      # Custom exceptions
├── web/                   # Web dashboard
│   ├── index.html
│   ├── styles.css
│   └── dashboard.js
├── tests/                 # Test suite
├── data/                  # Data files
├── config.py              # Configuration
└── requirements.txt       # Dependencies
```

## 🛠️ Installation

1. **Clone and navigate to project**:
   ```bash
   cd operational-efficiency-automation
   ```

2. **Create virtual environment**:
   ```bash
   python -m venv venv
   venv\Scripts\activate  # Windows
   # source venv/bin/activate  # Linux/Mac
   ```

3. **Install dependencies**:
   ```bash
   pip install -r requirements.txt
   ```

4. **Configure environment** (optional):
   ```bash
   copy .env.example .env
   # Edit .env with your settings
   ```

## 📊 Quick Start

### Process Data
```bash
# Run data validation
python scripts/data_validator.py

# Clean and transform data
python scripts/clean_transform.py

# Generate reports
python scripts/aggregate_reports.py
```

### Start API Server
```bash
python api/app.py
# Visit http://localhost:5000
```

### Open Dashboard
Open `web/index.html` in your browser.

### Run Scheduler
```bash
# Start weekly automation
python scripts/automate.py

# Or run immediately
python scripts/automate.py --run-now
```

### Health Check
```bash
python scripts/monitor.py
```

## 🔌 API Endpoints

| Endpoint | Method | Description |
|----------|--------|-------------|
| `/api/health` | GET | Health check |
| `/api/metrics` | GET | Get all metrics (with filters) |
| `/api/metrics/department/<name>` | GET | Department metrics |
| `/api/metrics/employee/<name>` | GET | Employee metrics |
| `/api/summary` | GET | Dashboard summary |
| `/api/departments` | GET | List departments |
| `/api/employees` | GET | List employees |
| `/api/rankings/top` | GET | Top performers |
| `/api/refresh` | POST | Trigger data refresh |

**Filters**: `?department=sales&employee=alice&start_date=2025-10-01&limit=50`

## 📈 KPIs Calculated

| KPI | Formula | Description |
|-----|---------|-------------|
| Efficiency Score | Output / Hours | Basic productivity metric |
| Productivity Index | (Output × Quality) / Hours | Quality-weighted productivity |
| Hourly Output | Output / Hours | Output rate per hour |
| Performance Rating | Percentile-based (1-5) | Comparative performance |
| Trend Score | 7-day moving average | Performance trend |

## 🧪 Testing

```bash
# Run all tests
python -m pytest tests/ -v

# Run with coverage
python -m pytest tests/ --cov=scripts --cov-report=html
```

## ⚙️ Configuration

Key settings in `config.py`:

```python
# Scheduler
SCHEDULER_CONFIG = {
    "run_day": "monday",
    "run_time": "07:00",
    "retry_attempts": 3,
}

# Validation thresholds
VALIDATION_CONFIG = {
    "max_hours_per_day": 24,
    "efficiency_warning_threshold": 5.0,
}
```

## 🔧 Environment Variables

| Variable | Description | Default |
|----------|-------------|---------|
| `APP_ENV` | Environment (development/production) | development |
| `API_PORT` | API server port | 5000 |
| `LOG_LEVEL` | Logging level | INFO |
| `EMAIL_ENABLED` | Enable email notifications | false |

## 📝 License

MIT License - Feel free to use and modify.
