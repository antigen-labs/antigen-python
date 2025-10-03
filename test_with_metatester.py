#!/usr/bin/env python3

import sys
import os
import pytest
from pathlib import Path

metatest_path = Path(__file__).parent / "metatest-python"
sys.path.insert(0, str(metatest_path))

import metatest


def run_tests_with_metatest():

    print("=== Testing Metatest with Existing Python Tests ===\n")

    config_path = "test-config.yml"
    print(f"1. Enabling metatest with config: {config_path}")

    try:
        metatest.enable(config_path)
        print("   [OK] Metatest enabled successfully")

        if metatest.is_enabled():
            print("   [STATUS] Metatest is active and ready for fault simulation")

        print("\n2. Running a single test to demonstrate functionality...")
        print("   [TEST] Target: test_payment.py::TestPayment::test_get_payment")

        test_args = [
            "tests/test_payment.py::TestPayment::test_get_payment",
            "-v",
            "--tb=short",
            "-s"
        ]

        print(f"   [RUN] Command: pytest {' '.join(test_args)}")
        exit_code = pytest.main(test_args)

        if exit_code == 0:
            print("   [OK] Test execution completed successfully")
        else:
            print(f"   [WARN] Test completed with exit code: {exit_code}")

    except Exception as e:
        print(f"   [ERROR] Error during test execution: {e}")
        import traceback
        traceback.print_exc()

    finally:
        print("\n3. Disabling metatest and generating report...")
        try:
            metatest.disable()
            print("   [OK] Metatest disabled, report should be generated")
        except Exception as e:
            print(f"   [WARN] Error during cleanup: {e}")

    report_path = Path("reports/metatest-report.json")
    if report_path.exists():
        print(f"\n4. [OK] Report generated successfully: {report_path}")

        size = report_path.stat().st_size
        print(f"   [INFO] Report size: {size} bytes")

        try:
            with open(report_path, 'r') as f:
                content = f.read()
                if len(content) > 200:
                    preview = content[:200] + "..."
                else:
                    preview = content
                print(f"   [PREVIEW] Report preview:\n{preview}")
        except Exception as e:
            print(f"   [WARN] Could not read report: {e}")
    else:
        print(f"\n4. [ERROR] No report found at {report_path}")


def run_simple_import_test():

    print("=== Testing Metatest Basic Functionality ===\n")

    try:
        print("1. Testing imports...")
        from metatest.config.config_loader import MetatestConfig, FaultType
        from metatest.core.faults import fault_factory
        from metatest.core.interceptors.http_interceptor import HTTPInterceptor
        print("   [OK] All imports successful")

        print("\n2. Testing configuration...")
        config = MetatestConfig("test-config.yml")
        enabled_faults = config.get_enabled_faults()
        print(f"   [OK] Config loaded, enabled faults: {[f.value for f in enabled_faults]}")

        print("\n3. Testing fault strategies...")
        for fault_type in enabled_faults:
            strategy = fault_factory.get_strategy(fault_type)
            print(f"   [OK] Strategy for {fault_type.value}: {strategy.__class__.__name__}")

        print("\n4. Testing HTTP interceptor...")
        interceptor = HTTPInterceptor()
        print(f"   [OK] HTTP interceptor created, active adapters: {len(interceptor.active_adapters)}")

        return True

    except Exception as e:
        print(f"[ERROR] Error during basic functionality test: {e}")
        import traceback
        traceback.print_exc()
        return False


def main():

    print("Starting metatest functionality tests...\n")

    basic_success = run_simple_import_test()

    if basic_success:
        print("\n" + "="*60 + "\n")
        run_tests_with_metatest()
    else:
        print("\n[ERROR] Basic functionality test failed, skipping full test")
        return 1

    print("\n" + "="*60)
    print("METATEST TEST COMPLETE")
    print("="*60)

    return 0


if __name__ == "__main__":
    sys.exit(main())