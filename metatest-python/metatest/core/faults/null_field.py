"""
Null field fault strategy - sets field values to null/None.
"""

from typing import Any, Dict
from .base import FaultStrategy
from ...config.config_loader import FaultType


class NullFieldStrategy(FaultStrategy):
    """Strategy that sets field values to null/None"""
    
    def get_fault_type(self) -> FaultType:
        """Return fault type"""
        return FaultType.NULL_FIELD
    
    def apply(self, response_data: Dict[str, Any], field_path: str) -> None:
        """Set the specified field to null"""
        if self._field_exists(response_data, field_path):
            self._set_field_value(response_data, field_path, None)
    
    def can_apply_to_field(self, response_data: Dict[str, Any], field_path: str) -> bool:
        """Check if null fault can be applied to field"""
        if not self._field_exists(response_data, field_path):
            return False
        
        # Get current value
        current_value = self._get_field_value(response_data, field_path)
        
        # Don't apply if already null
        return current_value is not None