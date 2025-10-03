"""
Thread-local context management for test execution and HTTP interception.
"""

import threading
from typing import Optional, Dict, Any
from dataclasses import dataclass, field


@dataclass
class HTTPRequest:
    """Represents an HTTP request"""
    method: str
    url: str
    headers: Dict[str, str] = field(default_factory=dict)
    body: Optional[str] = None
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary for serialization"""
        return {
            'method': self.method,
            'url': self.url,
            'headers': self.headers,
            'body': self.body
        }


@dataclass
class HTTPResponse:
    """Represents an HTTP response"""
    status_code: int
    headers: Dict[str, str] = field(default_factory=dict)
    body: str = ""
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary for serialization"""
        return {
            'status_code': self.status_code,
            'headers': self.headers,
            'body': self.body
        }
    
    def get_json(self) -> Optional[Dict[str, Any]]:
        """Parse response body as JSON"""
        import json
        try:
            return json.loads(self.body) if self.body else None
        except (json.JSONDecodeError, TypeError):
            return None
    
    def with_body(self, new_body: str) -> 'HTTPResponse':
        """Create a new response with modified body"""
        return HTTPResponse(
            status_code=self.status_code,
            headers=self.headers.copy(),
            body=new_body
        )


class TestContext:
    """Context for a single test execution with fault simulation"""
    
    def __init__(self):
        self.original_request: Optional[HTTPRequest] = None
        self.original_response: Optional[HTTPResponse] = None
        self.simulated_response: Optional[HTTPResponse] = None
        self.test_name: str = ""
        self.is_simulation_run: bool = False
        self.current_fault: Optional[str] = None
        self.current_field: Optional[str] = None
    
    def set_original_request(self, request: HTTPRequest) -> None:
        """Set the original HTTP request"""
        self.original_request = request
    
    def set_original_response(self, response: HTTPResponse) -> None:
        """Set the original HTTP response"""
        self.original_response = response
    
    def set_simulated_response(self, response: HTTPResponse) -> None:
        """Set the simulated faulty response"""
        self.simulated_response = response
        self.is_simulation_run = True
    
    def clear_simulation(self) -> None:
        """Clear simulation state for next fault iteration"""
        self.simulated_response = None
        self.is_simulation_run = False
        self.current_fault = None
        self.current_field = None
    
    def is_original_run(self) -> bool:
        """Check if this is the original test run (not a simulation)"""
        return self.original_response is None
    
    def has_http_traffic(self) -> bool:
        """Check if HTTP traffic was captured"""
        return self.original_request is not None and self.original_response is not None
    
    def get_response_fields(self) -> Dict[str, Any]:
        """Get fields from the original response for fault injection"""
        if not self.original_response:
            return {}
        
        response_json = self.original_response.get_json()
        if not response_json:
            return {}
        
        return self._flatten_json(response_json)
    
    def _flatten_json(self, obj: Any, prefix: str = "") -> Dict[str, Any]:
        """Flatten nested JSON object to field paths"""
        result = {}
        
        if isinstance(obj, dict):
            for key, value in obj.items():
                field_path = f"{prefix}.{key}" if prefix else key
                if isinstance(value, (dict, list)):
                    result.update(self._flatten_json(value, field_path))
                else:
                    result[field_path] = value
        elif isinstance(obj, list) and obj:
            # For lists, include the list itself and first element structure
            result[prefix] = obj
            if obj and isinstance(obj[0], dict):
                result.update(self._flatten_json(obj[0], f"{prefix}[0]"))
        else:
            result[prefix] = obj
            
        return result


class TestContextManager:
    """Thread-safe manager for test contexts"""
    
    _context_storage = threading.local()
    
    @classmethod
    def set_context(cls, context: TestContext) -> None:
        """Set context for current thread"""
        cls._context_storage.context = context
    
    @classmethod
    def get_context(cls) -> Optional[TestContext]:
        """Get context for current thread"""
        return getattr(cls._context_storage, 'context', None)
    
    @classmethod
    def clear_context(cls) -> None:
        """Clear context for current thread"""
        if hasattr(cls._context_storage, 'context'):
            del cls._context_storage.context
    
    @classmethod
    def ensure_context(cls) -> TestContext:
        """Ensure context exists, create if needed"""
        context = cls.get_context()
        if context is None:
            context = TestContext()
            cls.set_context(context)
        return context