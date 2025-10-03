"""
Empty string fault strategy - sets string fields to empty string.
"""

from typing import Any, Dict
from .base import FaultStrategy
from ...config.config_loader import FaultType


class EmptyStringStrategy(FaultStrategy):
    """Strategy that sets string fields to empty string"""
    
    def get_fault_type(self) -> FaultType:
        """Return fault type"""
        return FaultType.EMPTY_STRING
    
    def apply(self, response_data: Dict[str, Any], field_path: str) -> None:
        """Set the specified field to empty string"""
        if self.can_apply_to_field(response_data, field_path):
            self._set_field_value(response_data, field_path, "")
    
    def can_apply_to_field(self, response_data: Dict[str, Any], field_path: str) -> bool:
        """Check if empty string fault can be applied to field"""
        if not self._field_exists(response_data, field_path):
            return False
        
        # Get current value
        current_value = self._get_field_value(response_data, field_path)
        
        # Only apply to string fields that are not already empty
        return isinstance(current_value, str) and current_value != ""