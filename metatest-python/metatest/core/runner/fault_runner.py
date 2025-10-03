"""
Main fault simulation runner that orchestrates test execution and fault injection.
"""

import inspect
import json
import sys
from typing import Any, Callable, Dict, List, Optional
from urllib.parse import urlparse

from .context import TestContext, TestContextManager
from ..interceptors.http_interceptor import HTTPInterceptor
from ..faults.fault_factory import fault_factory
from ..reporter.report_generator import TestResult, global_reporter
from ...config.config_loader import MetatestConfig


class MetatestRunner:
    """Main runner for fault simulation"""
    
    def __init__(self, config_path: str = "config.yml"):
        self.config = MetatestConfig(config_path)
        self.http_interceptor = HTTPInterceptor()
        self._original_test_functions = {}
        self._active = False
    
    def start(self) -> None:
        """Start fault simulation by enabling HTTP interception"""
        if self._active:
            return
        
        print("[Metatest] Starting fault simulation...")
        self.http_interceptor.start()
        self._patch_test_execution()
        self._active = True
        print("[Metatest] Fault simulation enabled")
    
    def stop(self) -> None:
        """Stop fault simulation and generate report"""
        if not self._active:
            return
        
        print("[Metatest] Stopping fault simulation...")
        self.http_interceptor.stop()
        self._unpatch_test_execution()
        self._active = False
        
        # Generate report if we have results
        if global_reporter.has_results():
            global_reporter.generate_report(self.config.report_output_path)
        
        print("[Metatest] Fault simulation completed")
    
    def _patch_test_execution(self) -> None:
        """Patch test execution to intercept test functions"""
        # We'll patch test frameworks dynamically based on what's available
        self._patch_pytest_if_available()
        self._patch_unittest_if_available()
    
    def _unpatch_test_execution(self) -> None:
        """Restore original test execution"""
        # Restore any patched test functions
        for module_name, original_func in self._original_test_functions.items():
            try:
                module = sys.modules.get(module_name)
                if module and hasattr(module, original_func.__name__):
                    setattr(module, original_func.__name__, original_func)
            except Exception as e:
                print(f"[Metatest] Warning: Failed to unpatch {module_name}: {e}")
        
        self._original_test_functions.clear()
    
    def _patch_pytest_if_available(self) -> None:
        """Patch pytest if available"""
        try:
            import pytest
            from _pytest.python import Function
            
            # Store original runtest method
            original_runtest = Function.runtest
            
            # Store reference to the runner instance
            runner_instance = self
            
            def patched_runtest(test_function_self):
                """Patched pytest runtest with fault simulation"""
                return runner_instance._run_test_with_fault_simulation(
                    original_runtest, test_function_self, test_function_self.name
                )
            
            # Apply patch
            Function.runtest = patched_runtest
            self._original_test_functions['_pytest.python.Function'] = original_runtest
            print("[Metatest] Patched pytest test execution")
            
        except ImportError:
            # pytest not available
            pass
        except Exception as e:
            print(f"[Metatest] Warning: Failed to patch pytest: {e}")
    
    def _patch_unittest_if_available(self) -> None:
        """Patch unittest if available"""
        try:
            import unittest
            
            # Store original _run_test method  
            original_run_test = unittest.TestCase._testMethodName.__class__
            
            # This is more complex for unittest - we'd need to patch the test runner
            # For now, we'll focus on pytest support
            
        except Exception as e:
            print(f"[Metatest] Warning: Failed to patch unittest: {e}")
    
    def _run_test_with_fault_simulation(self, original_func: Callable, test_instance: Any, test_name: str) -> Any:
        """
        Run a test with fault simulation.
        
        Args:
            original_func: Original test function
            test_instance: Test instance object
            test_name: Name of the test
        """
        # Check if test should be excluded
        if self.config.is_test_excluded(test_name):
            print(f"[Metatest] Skipping excluded test: {test_name}")
            return original_func(test_instance)
        
        # Initialize context for this test
        context = TestContext()
        context.test_name = test_name
        TestContextManager.set_context(context)
        
        try:
            print(f"\n[Metatest] Starting test: {test_name}")
            
            # Run original test to capture baseline HTTP traffic
            print("[Metatest] Running original test to capture baseline...")
            original_result = original_func(test_instance)
            
            # Check if we captured any HTTP traffic
            if not context.has_http_traffic():
                print(f"[Metatest] No HTTP traffic captured for test: {test_name}")
                return original_result
            
            # Check if endpoint should be excluded
            endpoint_url = context.original_request.url
            endpoint_path = self._extract_endpoint_path(endpoint_url)
            
            if self.config.is_endpoint_excluded(endpoint_url):
                print(f"[Metatest] Skipping excluded endpoint: {endpoint_path}")
                return original_result
            
            print(f"[Metatest] Captured HTTP traffic for: {endpoint_path}")
            
            # Run fault simulations
            self._execute_fault_simulations(original_func, test_instance, context, endpoint_path)
            
        finally:
            # Always clean up context
            TestContextManager.clear_context()
        
        return original_result
    
    def _execute_fault_simulations(self, original_func: Callable, test_instance: Any, 
                                  context: TestContext, endpoint_path: str) -> None:
        """Execute fault simulations for all enabled faults and fields"""
        response_fields = context.get_response_fields()
        enabled_faults = self.config.get_enabled_faults()
        
        if not response_fields:
            print("[Metatest] No response fields found for fault injection")
            return
        
        print(f"[Metatest] Found {len(response_fields)} fields for fault injection")
        print(f"[Metatest] Enabled fault types: {[f.value for f in enabled_faults]}")
        
        # Iterate through each field and fault combination
        for field_path, field_value in response_fields.items():
            for fault_type in enabled_faults:
                self._run_single_fault_simulation(
                    original_func, test_instance, context, 
                    endpoint_path, field_path, fault_type
                )
    
    def _run_single_fault_simulation(self, original_func: Callable, test_instance: Any,
                                   context: TestContext, endpoint_path: str,
                                   field_path: str, fault_type) -> None:
        """Run a single fault simulation for a specific field and fault type"""
        try:
            # Get fault strategy
            strategy = fault_factory.get_strategy(fault_type)
            
            # Check if strategy can be applied to this field
            original_response_data = context.original_response.get_json()
            if not original_response_data or not strategy.can_apply_to_field(original_response_data, field_path):
                return
            
            # Create mutated response
            mutated_data = json.loads(json.dumps(original_response_data))  # Deep copy
            strategy.apply(mutated_data, field_path)
            mutated_body = json.dumps(mutated_data)
            
            # Set up simulation context
            simulated_response = context.original_response.with_body(mutated_body)
            context.set_simulated_response(simulated_response)
            context.current_fault = fault_type.value
            context.current_field = field_path
            
            print(f"  [Metatest] Testing fault '{fault_type.value}' on field '{field_path}'")
            
            # Execute test with fault
            test_result = TestResult(test=context.test_name, caught=False)
            
            try:
                original_func(test_instance)
                # If test passed, fault was not detected
                test_result.caught = False
                print(f"    [MISS] Fault NOT detected - test passed unexpectedly")
                
            except Exception as e:
                # If test failed, fault was detected (good!)
                test_result.caught = True
                test_result.error = str(e)
                print(f"    [OK] Fault detected - test failed as expected")
            
            # Record result
            global_reporter.record_result(endpoint_path, field_path, fault_type.value, test_result)
            
        except Exception as e:
            print(f"    [WARN] Error during fault simulation: {e}")
            
        finally:
            # Always clear simulation state
            context.clear_simulation()
    
    def _extract_endpoint_path(self, url: str) -> str:
        """Extract endpoint path from full URL"""
        try:
            parsed = urlparse(url)
            return parsed.path or "/"
        except Exception:
            return url
    
    def is_active(self) -> bool:
        """Check if fault simulation is currently active"""
        return self._active
    
    def _execute_fault_simulations_for_item(self, original_test_func: Callable, test_instance: Any, 
                                          context: TestContext, endpoint_path: str, pytest_item) -> None:
        """Execute fault simulations for a pytest item"""
        def test_runner():
            """Wrapper to run the pytest item through pytest's internal mechanism"""
            try:
                # Use pytest's runtest method instead of calling function directly
                from _pytest.python import Function
                
                # Create a new instance to avoid modifying the original
                if hasattr(pytest_item, 'runtest'):
                    # Just run the test as is - this will handle fixtures properly
                    pytest_item.runtest()
                else:
                    # Fallback: try to get fixtures manually but skip external dependencies
                    fixtures = {}
                    if hasattr(pytest_item, 'fixturenames') and hasattr(pytest_item, '_request'):
                        for argname in pytest_item.fixturenames:
                            # Skip wiremock and other external service fixtures
                            if argname in ['wiremock_server', 'api_client', 'auth_headers']:
                                print(f"[Metatest] Skipping external fixture: {argname}")
                                continue
                            try:
                                fixtures[argname] = pytest_item._request.getfixturevalue(argname)
                            except Exception as e:
                                print(f"[Metatest] Warning: Could not get fixture {argname}: {e}")
                    
                    if test_instance:
                        return original_test_func(test_instance, **fixtures)
                    else:
                        return original_test_func(**fixtures)
                        
            except Exception as e:
                # Test failed - this means the fault was detected!
                # Don't skip, just let the exception propagate normally
                raise e
        
        # Run the custom fault simulation logic for pytest items
        self._execute_fault_simulations_for_pytest_item(test_runner, context, endpoint_path)
    
    def _execute_fault_simulations_for_pytest_item(self, test_runner: Callable, 
                                                   context: TestContext, endpoint_path: str) -> None:
        """Execute fault simulations for pytest items with proper fixture handling"""
        response_fields = context.get_response_fields()
        enabled_faults = self.config.get_enabled_faults()
        
        if not response_fields:
            print("[Metatest] No response fields found for fault injection")
            return
        
        print(f"[Metatest] Found {len(response_fields)} fields for fault injection")
        print(f"[Metatest] Enabled fault types: {[f.value for f in enabled_faults]}")
        
        # Iterate through each field and fault combination
        for field_path, field_value in response_fields.items():
            for fault_type in enabled_faults:
                self._run_single_fault_simulation_pytest(
                    test_runner, context, endpoint_path, field_path, fault_type
                )
    
    def _run_single_fault_simulation_pytest(self, test_runner: Callable, context: TestContext,
                                           endpoint_path: str, field_path: str, fault_type) -> None:
        """Run a single fault simulation for pytest with proper test runner"""
        try:
            # Get fault strategy
            strategy = fault_factory.get_strategy(fault_type)
            
            # Check if strategy can be applied to this field
            original_response_data = context.original_response.get_json()
            if not original_response_data or not strategy.can_apply_to_field(original_response_data, field_path):
                return
            
            # Create mutated response
            mutated_data = json.loads(json.dumps(original_response_data))  # Deep copy
            strategy.apply(mutated_data, field_path)
            mutated_body = json.dumps(mutated_data)
            
            # Set up simulation context
            simulated_response = context.original_response.with_body(mutated_body)
            context.set_simulated_response(simulated_response)
            context.current_fault = fault_type.value
            context.current_field = field_path
            
            print(f"  [Metatest] Testing fault '{fault_type.value}' on field '{field_path}'")
            
            # Execute test with fault
            test_result = TestResult(test=context.test_name, caught=False)
            
            try:
                test_runner()  # Call test runner without arguments - it handles fixtures internally
                # If test passed, fault was not detected
                test_result.caught = False
                print(f"    [MISS] Fault NOT detected - test passed unexpectedly")
                
            except Exception as e:
                # If test failed, fault was detected (good!)
                test_result.caught = True
                test_result.error = str(e)
                print(f"    [OK] Fault detected - test failed as expected")
            
            # Record result
            global_reporter.record_result(endpoint_path, field_path, fault_type.value, test_result)
            
        except Exception as e:
            print(f"    [WARN] Error during fault simulation: {e}")
            
        finally:
            # Always clear simulation state
            context.clear_simulation()