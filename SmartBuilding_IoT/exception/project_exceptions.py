class SmartBuildingError(Exception):
    """Base exception for the Smart Building application."""

class ValidationError(SmartBuildingError):
    pass

class RuleViolationError(SmartBuildingError):
    pass

class RecordNotFoundError(SmartBuildingError):
    pass

class TechnicianUnavailableError(SmartBuildingError):
    pass

class DuplicateRecordError(SmartBuildingError):
    pass
