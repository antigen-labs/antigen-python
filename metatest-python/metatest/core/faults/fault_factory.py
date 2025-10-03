"""
Fault strategy factory for creating and managing fault strategies.
"""

from typing import Dict, List
from .base import FaultStrategy
from .null_field import NullFieldStrategy
from .missing_field import MissingFieldStrategy
from .empty_string import EmptyStringStrategy
from .empty_list import EmptyListStrategy
from .invalid_value import InvalidValueStrategy
from ...config.config_loader import FaultType


class FaultStrategyFactory:
    """Factory for creating and managing fault injection strategies"""
    
    def __init__(self):
        self._strategies: Dict[FaultType, FaultStrategy] = {}
        self._register_default_strategies()
    
    def _register_default_strategies(self) -> None:
        """Register default fault strategies"""
        strategies = [
            NullFieldStrategy(),
            MissingFieldStrategy(),
            EmptyStringStrategy(),
            EmptyListStrategy(),
            InvalidValueStrategy(),
        ]
        
        for strategy in strategies:
            self._strategies[strategy.get_fault_type()] = strategy
    
    def get_strategy(self, fault_type: FaultType) -> FaultStrategy:
        """Get strategy for a specific fault type"""
        strategy = self._strategies.get(fault_type)
        if not strategy:
            raise ValueError(f"No strategy registered for fault type: {fault_type}")
        return strategy
    
    def get_all_strategies(self) -> Dict[FaultType, FaultStrategy]:
        """Get all registered strategies"""
        return self._strategies.copy()
    
    def register_strategy(self, strategy: FaultStrategy) -> None:
        """Register a custom fault strategy"""
        self._strategies[strategy.get_fault_type()] = strategy
    
    def get_applicable_strategies(self, response_data: dict, field_path: str) -> List[FaultStrategy]:
        """Get list of strategies that can be applied to a specific field"""
        applicable = []
        for strategy in self._strategies.values():
            if strategy.can_apply_to_field(response_data, field_path):
                applicable.append(strategy)
        return applicable
    
    def is_supported(self, fault_type: FaultType) -> bool:
        """Check if a fault type is supported"""
        return fault_type in self._strategies


# Global factory instance
fault_factory = FaultStrategyFactory()