"""
Base classes for fault injection strategies.
"""

from abc import ABC, abstractmethod
from typing import Any, Dict
from ...config.config_loader import FaultType


class FaultStrategy(ABC):
    """Abstract base class for fault injection strategies"""
    
    @abstractmethod
    def get_fault_type(self) -> FaultType:
        """Return the fault type this strategy handles"""
        pass
    
    @abstractmethod
    def apply(self, response_data: Dict[str, Any], field_path: str) -> None:
        """
        Apply fault to the specified field in response data.
        
        Args:
            response_data: Mutable dictionary representing JSON response
            field_path: Dot-notation path to the field (e.g., 'user.profile.name')
        """
        pass
    
    def can_apply_to_field(self, response_data: Dict[str, Any], field_path: str) -> bool:
        """
        Check if this fault can be applied to the specified field.
        Override in subclasses for field-specific logic.
        
        Args:
            response_data: Response data dictionary
            field_path: Field path to check
            
        Returns:
            True if fault can be applied to this field
        """
        return self._field_exists(response_data, field_path)
    
    def _field_exists(self, data: Dict[str, Any], field_path: str) -> bool:
        """Check if a field path exists in the data"""
        try:
            self._get_field_value(data, field_path)
            return True
        except (KeyError, TypeError, IndexError):
            return False
    
    def _get_field_value(self, data: Dict[str, Any], field_path: str) -> Any:
        """Get value at field path"""
        current = data
        parts = field_path.split('.')
        
        for part in parts:
            # Handle array indices like 'items[0]'
            if '[' in part and ']' in part:
                field_name, index_part = part.split('[', 1)
                index = int(index_part.rstrip(']'))
                
                if field_name:
                    current = current[field_name]
                current = current[index]
            else:
                current = current[part]
        
        return current
    
    def _set_field_value(self, data: Dict[str, Any], field_path: str, value: Any) -> None:
        """Set value at field path"""
        parts = field_path.split('.')
        current = data
        
        # Navigate to parent of target field
        for part in parts[:-1]:
            if '[' in part and ']' in part:
                field_name, index_part = part.split('[', 1)
                index = int(index_part.rstrip(']'))
                
                if field_name:
                    current = current[field_name]
                current = current[index]
            else:
                current = current[part]
        
        # Set the final field value
        final_part = parts[-1]
        if '[' in final_part and ']' in final_part:
            field_name, index_part = final_part.split('[', 1)
            index = int(index_part.rstrip(']'))
            
            if field_name:
                current = current[field_name]
            current[index] = value
        else:
            current[final_part] = value
    
    def _delete_field(self, data: Dict[str, Any], field_path: str) -> None:
        """Delete field at field path"""
        parts = field_path.split('.')
        current = data
        
        # Navigate to parent of target field
        for part in parts[:-1]:
            if '[' in part and ']' in part:
                field_name, index_part = part.split('[', 1)
                index = int(index_part.rstrip(']'))
                
                if field_name:
                    current = current[field_name]
                current = current[index]
            else:
                current = current[part]
        
        # Delete the final field
        final_part = parts[-1]
        if '[' in final_part and ']' in final_part:
            field_name, index_part = final_part.split('[', 1)
            index = int(index_part.rstrip(']'))
            
            if field_name:
                current = current[field_name]
            if isinstance(current, list) and 0 <= index < len(current):
                current.pop(index)
        else:
            if isinstance(current, dict) and final_part in current:
                del current[final_part]