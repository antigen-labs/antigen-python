#!/usr/bin/env python3

import subprocess
import sys
import os
from pathlib import Path

metatest_path = Path(__file__).parent / "metatest-python"
sys.path.insert(0, str(metatest_path))

import metatest

def main():
    print("=== METATEST DEMO: Running Existing Tests ===")
    print("This shows how metatest works with existing tests without code changes.\n")

    print("1. Using existing files:")
    print("   - config.yml (existing)")
    print("   - tests/ folder (existing)")
    print("   - No code changes required!\n")

    print("2. Enabling metatest...")
    try:
        metatest.enable('config.yml')
        print("   [OK] Metatest enabled with existing config.yml\n")

        print("3. Running ONE test to show fault simulation...")
        print("   Target: tests/test_payment.py::TestPayment::test_get_payment")

        import pytest

        result = pytest.main([
            'tests/test_payment.py::TestPayment::test_get_payment',
            '-v', '-s'
        ])

        print(f"\n   Test completed with exit code: {result}")

    except Exception as e:
        print(f"   [ERROR] {e}")
        import traceback
        traceback.print_exc()

    finally:
        print("\n4. Disabling metatest and generating report...")
        metatest.disable()

        report_path = Path("reports/simulator-report.json")
        if report_path.exists():
            print(f"   [OK] Report generated: {report_path}")
            with open(report_path, 'r') as f:
                content = f.read()
                lines = content.split('\n')
                if len(lines) > 10:
                    preview = '\n'.join(lines[:10]) + '\n...'
                else:
                    preview = content
                print(f"   Report preview:\n{preview}")
        else:
            print("   [INFO] No HTTP traffic captured, so no report generated")

    print("\n=== SUMMARY ===")
    print("To use metatest with your tests:")
    print("1. Install: pip install metatest-python")
    print("2. Create config.yml (or use: metatest init)")
    print("3. Run: metatest pytest tests/")
    print("4. Review the generated report")
    print("\nNO CODE CHANGES REQUIRED!")

if __name__ == '__main__':
    main()