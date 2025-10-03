"""
Empty list fault strategy - sets list/array fields to empty list.
"""

from typing import Any, Dict
from .base import FaultStrategy
from ...config.config_loader import FaultType


class EmptyListStrategy(FaultStrategy):
    """Strategy that sets list/array fields to empty list"""
    
    def get_fault_type(self) -> FaultType:
        """Return fault type"""
        return FaultType.EMPTY_LIST
    
    def apply(self, response_data: Dict[str, Any], field_path: str) -> None:
        """Set the specified field to empty list"""
        if self.can_apply_to_field(response_data, field_path):
            self._set_field_value(response_data, field_path, [])
    
    def can_apply_to_field(self, response_data: Dict[str, Any], field_path: str) -> bool:
        """Check if empty list fault can be applied to field"""
        if not self._field_exists(response_data, field_path):
            return False
        
        # Get current value
        current_value = self._get_field_value(response_data, field_path)
        
        # Only apply to list fields that are not already empty
        return isinstance(current_value, list) and len(current_value) > 0