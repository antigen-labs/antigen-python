"""
Metatest - Fault Simulation Library for API Tests

A Python library for testing the effectiveness of API tests through fault simulation,
similar to mutation testing. Works with any Python test framework and HTTP client.
"""

__version__ = "0.1.0"
__author__ = "Metatest Team"

from .core.runner.fault_runner import MetatestRunner
from .config.config_loader import MetatestConfig

# Main API entry points
__all__ = [
    "MetatestRunner", 
    "MetatestConfig",
    "enable",
    "disable"
]

_enabled = False
_runner = None

def enable(config_path="config.yml"):
    """Enable metatest fault simulation"""
    global _enabled, _runner
    if not _enabled:
        _runner = MetatestRunner(config_path)
        _runner.start()
        _enabled = True

def disable():
    """Disable metatest fault simulation"""
    global _enabled, _runner
    if _enabled and _runner:
        _runner.stop()
        _enabled = False
        _runner = None

def is_enabled():
    """Check if metatest is currently enabled"""
    return _enabled