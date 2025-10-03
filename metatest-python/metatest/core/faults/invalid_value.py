"""
Invalid value fault strategy - changes field values to invalid alternatives.
"""

from typing import Any, Dict
from .base import FaultStrategy
from ...config.config_loader import FaultType


class InvalidValueStrategy(FaultStrategy):
    """Strategy that changes field values to invalid alternatives"""
    
    # Mapping of valid values to invalid alternatives
    INVALID_MAPPINGS = {
        # Common status values
        "active": "invalid_status",
        "inactive": "invalid_status", 
        "pending": "invalid_status",
        "completed": "invalid_status",
        "succeeded": "invalid_status",
        "failed": "invalid_status",
        
        # Boolean alternatives
        True: "not_boolean",
        False: "not_boolean",
        
        # Common string patterns
        "user": "invalid_role",
        "admin": "invalid_role",
        "moderator": "invalid_role",
        
        # Currency codes
        "usd": "invalid_currency",
        "eur": "invalid_currency",
        "gbp": "invalid_currency",
    }
    
    def get_fault_type(self) -> FaultType:
        """Return fault type"""
        return FaultType.INVALID_VALUE
    
    def apply(self, response_data: Dict[str, Any], field_path: str) -> None:
        """Change field value to an invalid alternative"""
        if self.can_apply_to_field(response_data, field_path):
            current_value = self._get_field_value(response_data, field_path)
            invalid_value = self._get_invalid_value(current_value)
            self._set_field_value(response_data, field_path, invalid_value)
    
    def can_apply_to_field(self, response_data: Dict[str, Any], field_path: str) -> bool:
        """Check if invalid value fault can be applied to field"""
        if not self._field_exists(response_data, field_path):
            return False
        
        current_value = self._get_field_value(response_data, field_path)
        
        # Don't apply to None, complex objects, or already invalid values
        if current_value is None or isinstance(current_value, (dict, list)):
            return False
        
        # Check if we have an invalid mapping for this value
        return self._get_invalid_value(current_value) != current_value
    
    def _get_invalid_value(self, current_value: Any) -> Any:
        """Get invalid alternative for current value"""
        # Direct mapping
        if current_value in self.INVALID_MAPPINGS:
            return self.INVALID_MAPPINGS[current_value]
        
        # Type-based invalid values
        if isinstance(current_value, str):
            # For strings, return a clearly invalid value
            if current_value.isdigit():
                return "not_a_number"
            elif "@" in current_value:  # Email-like
                return "invalid_email_format"
            elif "/" in current_value:  # URL-like
                return "invalid_url_format"
            else:
                return f"invalid_{current_value}"
        
        elif isinstance(current_value, int):
            # For positive integers, return negative
            # For negative, return a string
            return "not_an_integer" if current_value >= 0 else -999999
        
        elif isinstance(current_value, float):
            return "not_a_float"
        
        else:
            # For other types, return a string
            return f"invalid_type_{type(current_value).__name__}"