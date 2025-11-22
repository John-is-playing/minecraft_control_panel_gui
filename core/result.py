"""
Result objects for operation responses
"""
from dataclasses import dataclass
from typing import Optional, Any


@dataclass
class OperationResult:
    """Represents the result of a server operation"""
    success: bool
    message: str
    error: Optional[str] = None
    data: Optional[Any] = None
    
    @classmethod
    def ok(cls, message: str, data: Any = None):
        """Create a successful result"""
        return cls(success=True, message=message, data=data)
    
    @classmethod
    def fail(cls, message: str, error: str = None):
        """Create a failed result"""
        return cls(success=False, message=message, error=error)
    
    def __bool__(self):
        """Allow using result in boolean context"""
        return self.success
