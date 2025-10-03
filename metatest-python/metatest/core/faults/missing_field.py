"""
Missing field fault strategy - removes fields from response.
"""

from typing import Any, Dict
from .base import FaultStrategy
from ...config.config_loader import FaultType


class MissingFieldStrategy(FaultStrategy):
    """Strategy that removes fields from the response"""
    
    def get_fault_type(self) -> FaultType:
        """Return fault type"""
        return FaultType.MISSING_FIELD
    
    def apply(self, response_data: Dict[str, Any], field_path: str) -> None:
        """Remove the specified field from response"""
        if self._field_exists(response_data, field_path):
            self._delete_field(response_data, field_path)
    
    def can_apply_to_field(self, response_data: Dict[str, Any], field_path: str) -> bool:
        """Check if missing field fault can be applied"""
        # Can only remove fields that exist
        return self._field_exists(response_data, field_path)