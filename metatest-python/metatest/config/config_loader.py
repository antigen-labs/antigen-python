"""
Configuration loader for Metatest fault simulation settings.
"""

import os
import yaml
from typing import Dict, List, Any, Optional
from dataclasses import dataclass
from enum import Enum


class FaultType(Enum):
    """Enumeration of available fault types"""
    NULL_FIELD = "null_field"
    MISSING_FIELD = "missing_field"
    EMPTY_STRING = "empty_string"
    EMPTY_LIST = "empty_list"
    INVALID_DATA_TYPE = "invalid_data_type"
    INVALID_VALUE = "invalid_value"
    HTTP_METHOD_CHANGE = "http_method_change"
    STATUS_CODE_CHANGE = "status_code_change"
    DELAY_INJECTION = "delay_injection"


@dataclass
class FaultConfig:
    """Configuration for a specific fault type"""
    enabled: bool
    delay_ms: Optional[int] = None  # For delay injection


@dataclass
class MetatestConfig:
    """Main configuration class for Metatest"""
    
    def __init__(self, config_path: str = "config.yml"):
        self.config_path = config_path
        self.faults: Dict[FaultType, FaultConfig] = {}
        self.excluded_endpoints: List[str] = []
        self.excluded_tests: List[str] = []
        self.report_format: str = "json"
        self.report_output_path: str = "./reports/simulator-report.json"
        
        # Require config file to exist
        if not os.path.exists(config_path):
            raise FileNotFoundError(f"Metatest config file '{config_path}' not found. Config file is required.")
        
        # Load configuration
        self._load_config()
    
    def _load_config(self) -> None:
        """Load configuration from YAML file"""
        try:
            with open(self.config_path, 'r', encoding='utf-8') as file:
                config_data = yaml.safe_load(file) or {}
            
            # Load fault configurations
            faults_config = config_data.get('faults', {})
            for fault_name, fault_data in faults_config.items():
                try:
                    fault_type = FaultType(fault_name)
                    enabled = fault_data.get('enabled', False) if isinstance(fault_data, dict) else fault_data
                    delay_ms = fault_data.get('delay_ms') if isinstance(fault_data, dict) else None
                    
                    self.faults[fault_type] = FaultConfig(enabled=enabled, delay_ms=delay_ms)
                except ValueError:
                    print(f"Warning: Unknown fault type '{fault_name}' in configuration")
            
            # Load exclusions
            endpoints = config_data.get('endpoints', {})
            self.excluded_endpoints = endpoints.get('exclude', [])
            
            tests = config_data.get('tests', {})
            self.excluded_tests = tests.get('exclude', [])
            
            # Load report settings
            report_config = config_data.get('report', {})
            self.report_format = report_config.get('format', 'json')
            self.report_output_path = report_config.get('output_path', './reports/simulator-report.json')
            
        except Exception as e:
            print(f"Error loading configuration from {self.config_path}: {e}")
            print("Using default configuration")
            self._load_default_config()
    
    def _load_default_config(self) -> None:
        """Load default configuration"""
        # Enable basic fault types by default
        self.faults = {
            FaultType.NULL_FIELD: FaultConfig(enabled=True),
            FaultType.MISSING_FIELD: FaultConfig(enabled=True),
            FaultType.EMPTY_STRING: FaultConfig(enabled=True),
            FaultType.EMPTY_LIST: FaultConfig(enabled=True),
            FaultType.INVALID_DATA_TYPE: FaultConfig(enabled=False),
            FaultType.INVALID_VALUE: FaultConfig(enabled=True),
            FaultType.HTTP_METHOD_CHANGE: FaultConfig(enabled=False),
            FaultType.STATUS_CODE_CHANGE: FaultConfig(enabled=False),
            FaultType.DELAY_INJECTION: FaultConfig(enabled=False, delay_ms=500),
        }
    
    def get_enabled_faults(self) -> List[FaultType]:
        """Get list of enabled fault types"""
        return [fault_type for fault_type, config in self.faults.items() if config.enabled]
    
    def is_fault_enabled(self, fault_type: FaultType) -> bool:
        """Check if a specific fault type is enabled"""
        return self.faults.get(fault_type, FaultConfig(enabled=False)).enabled
    
    def is_endpoint_excluded(self, url: str) -> bool:
        """Check if an endpoint URL matches exclusion patterns"""
        import fnmatch
        return any(fnmatch.fnmatch(url, pattern) for pattern in self.excluded_endpoints)
    
    def is_test_excluded(self, test_name: str) -> bool:
        """Check if a test name matches exclusion patterns"""
        import fnmatch
        return any(fnmatch.fnmatch(test_name, pattern) for pattern in self.excluded_tests)
    
    def get_delay_ms(self, fault_type: FaultType) -> Optional[int]:
        """Get delay in milliseconds for delay injection fault"""
        fault_config = self.faults.get(fault_type)
        return fault_config.delay_ms if fault_config else None
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert configuration to dictionary for serialization"""
        return {
            'faults': {
                fault_type.value: {
                    'enabled': config.enabled,
                    'delay_ms': config.delay_ms
                } for fault_type, config in self.faults.items()
            },
            'endpoints': {'exclude': self.excluded_endpoints},
            'tests': {'exclude': self.excluded_tests},
            'report': {
                'format': self.report_format,
                'output_path': self.report_output_path
            }
        }