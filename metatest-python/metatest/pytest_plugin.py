"""
Pytest plugin for metatest fault simulation.
Adds --metatest flag to pytest.
"""

import pytest
from pathlib import Path
from .core.runner.fault_runner import MetatestRunner
from .core.runner.context import TestContext, TestContextManager
from .config.config_loader import MetatestConfig


def pytest_addoption(parser):
    """Add --metatest option to pytest"""
    group = parser.getgroup("metatest")
    group.addoption(
        "--metatest",
        action="store_true",
        default=False,
        help="Enable metatest fault simulation"
    )
    group.addoption(
        "--metatest-config",
        action="store",
        default="config.yml",
        help="Path to metatest configuration file (default: config.yml)"
    )


def pytest_configure(config):
    """Configure pytest with metatest if enabled"""
    if config.getoption("--metatest"):
        # Enable metatest HTTP interception only (not test patching)
        config_path = config.getoption("--metatest-config")
        
        # Check if config exists - REQUIRE it
        if not Path(config_path).exists():
            print(f"Error: Metatest config file '{config_path}' not found. Config file is required.")
            print("Create a config.yml file or specify path with --metatest-config")
            import sys
            sys.exit(1)
        
        # Create and store runner instance
        from .core.interceptors.http_interceptor import HTTPInterceptor
        interceptor = HTTPInterceptor()
        interceptor.start()
        
        config._metatest_config_path = config_path
        config._metatest_interceptor = interceptor
        config._metatest_enabled = True
        
        print(f"[Metatest] HTTP interception enabled with config: {config_path}")


def pytest_unconfigure(config):
    """Clean up metatest when pytest finishes"""
    if getattr(config, '_metatest_enabled', False):
        if hasattr(config, '_metatest_interceptor'):
            config._metatest_interceptor.stop()
        
        # Generate report if we have results
        from .core.reporter.report_generator import global_reporter
        if global_reporter.has_results():
            config_path = getattr(config, '_metatest_config_path', 'config.yml')
            metatest_config = MetatestConfig(config_path)
            global_reporter.generate_report(metatest_config.report_output_path)
            
            # Show summary that will appear even without -s
            summary = global_reporter.get_results_summary()
            print(f"\n[Metatest] ===== FAULT SIMULATION SUMMARY =====")
            print(f"[Metatest] Total Tests: {summary['total_tests']}")
            print(f"[Metatest] Faults Caught: {summary['caught_faults']}")
            print(f"[Metatest] Faults Missed: {summary['missed_faults']}")
            if summary['total_tests'] > 0:
                detection_rate = (summary['caught_faults'] / summary['total_tests']) * 100
                print(f"[Metatest] Detection Rate: {detection_rate:.1f}%")
            print(f"[Metatest] Report: {metatest_config.report_output_path}")
            print(f"[Metatest] =========================================")
        
        print("[Metatest] Fault simulation completed")


def pytest_runtest_setup(item):
    """Set up test context before each test"""
    if getattr(item.config, '_metatest_enabled', False):
        context = TestContext()
        context.test_name = item.name
        TestContextManager.set_context(context)


def pytest_runtest_call(item):
    """Intercept test execution for fault simulation"""
    if not getattr(item.config, '_metatest_enabled', False):
        return  # Metatest not enabled, run test normally
    
    # Get metatest configuration
    config_path = getattr(item.config, '_metatest_config_path', 'config.yml')
    metatest_config = MetatestConfig(config_path)
    
    # Check if test should be excluded
    test_name = item.name
    if metatest_config.is_test_excluded(test_name):
        print(f"[Metatest] Skipping excluded test: {test_name}")
        return  # Let test run normally
    
    # Get context
    context = TestContextManager.get_context()
    if not context:
        return  # No context, run normally
    
    print(f"\n[Metatest] Starting test: {test_name}")
    print("[Metatest] Running original test to capture baseline...")
    
    # First, run the original test (HTTP interception will capture traffic)
    # This happens automatically - pytest will call the test function
    
    
def pytest_runtest_teardown(item):
    """Process fault simulation after test completes"""
    if not getattr(item.config, '_metatest_enabled', False):
        return
    
    context = TestContextManager.get_context()
    if not context or not context.has_http_traffic():
        TestContextManager.clear_context()
        return
    
    # Get configuration
    config_path = getattr(item.config, '_metatest_config_path', 'config.yml')
    metatest_config = MetatestConfig(config_path)
    
    # Check endpoint exclusions
    endpoint_url = context.original_request.url
    if metatest_config.is_endpoint_excluded(endpoint_url):
        print(f"[Metatest] Skipping excluded endpoint: {endpoint_url}")
        TestContextManager.clear_context()
        return
    
    # Run fault simulations
    from urllib.parse import urlparse
    endpoint_path = urlparse(endpoint_url).path
    
    print(f"[Metatest] Captured HTTP traffic for: {endpoint_path}")
    
    # Import fault simulation logic
    from .core.runner.fault_runner import MetatestRunner
    runner = MetatestRunner(config_path)
    
    # Create a mock test function to re-run
    original_test_func = item.function
    test_instance = item.instance
    
    # Execute fault simulations
    try:
        # Pass the request object to access fixtures
        runner._execute_fault_simulations_for_item(
            original_test_func, test_instance, context, endpoint_path, item
        )
    except Exception as e:
        print(f"[Metatest] Error during fault simulation: {e}")
    finally:
        # Always clean up
        TestContextManager.clear_context()


@pytest.fixture(scope="session")
def metatest_enabled(pytestconfig):
    """Fixture to check if metatest is enabled"""
    return pytestconfig.getoption("--metatest")