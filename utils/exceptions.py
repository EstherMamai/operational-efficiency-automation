# Custom Exception Classes for Operational Efficiency Automation

class OperationalEfficiencyError(Exception):
    """Base exception for all operational efficiency errors."""
    
    def __init__(self, message: str, details: dict = None):
        self.message = message
        self.details = details or {}
        super().__init__(self.message)
    
    def __str__(self):
        if self.details:
            return f"{self.message} | Details: {self.details}"
        return self.message


class DataValidationError(OperationalEfficiencyError):
    """Raised when data validation fails."""
    
    def __init__(self, message: str, field: str = None, value=None, expected=None):
        details = {}
        if field:
            details["field"] = field
        if value is not None:
            details["value"] = str(value)
        if expected:
            details["expected"] = expected
        super().__init__(message, details)


class DataProcessingError(OperationalEfficiencyError):
    """Raised when data processing/transformation fails."""
    
    def __init__(self, message: str, step: str = None, source_file: str = None):
        details = {}
        if step:
            details["step"] = step
        if source_file:
            details["source_file"] = source_file
        super().__init__(message, details)


class ExportError(OperationalEfficiencyError):
    """Raised when data export fails."""
    
    def __init__(self, message: str, destination: str = None, format_type: str = None):
        details = {}
        if destination:
            details["destination"] = destination
        if format_type:
            details["format"] = format_type
        super().__init__(message, details)


class ConfigurationError(OperationalEfficiencyError):
    """Raised when configuration is invalid or missing."""
    
    def __init__(self, message: str, config_key: str = None):
        details = {}
        if config_key:
            details["config_key"] = config_key
        super().__init__(message, details)


class DatabaseError(OperationalEfficiencyError):
    """Raised when database operations fail."""
    
    def __init__(self, message: str, operation: str = None, table: str = None):
        details = {}
        if operation:
            details["operation"] = operation
        if table:
            details["table"] = table
        super().__init__(message, details)


class APIError(OperationalEfficiencyError):
    """Raised when API operations fail."""
    
    def __init__(self, message: str, endpoint: str = None, status_code: int = None):
        details = {}
        if endpoint:
            details["endpoint"] = endpoint
        if status_code:
            details["status_code"] = status_code
        super().__init__(message, details)


class SchedulerError(OperationalEfficiencyError):
    """Raised when scheduled tasks fail."""
    
    def __init__(self, message: str, task_name: str = None, attempt: int = None):
        details = {}
        if task_name:
            details["task_name"] = task_name
        if attempt:
            details["attempt"] = attempt
        super().__init__(message, details)
