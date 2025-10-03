"""
Report generation for fault simulation results.
"""

import json
import os
import threading
from typing import Dict, List, Any, Optional
from dataclasses import dataclass, asdict
from datetime import datetime
from pathlib import Path


@dataclass
class TestResult:
    """Result of a single test execution with fault simulation"""
    test: str
    caught: bool
    error: Optional[str] = None
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary for JSON serialization"""
        return {
            "test": self.test,
            "caught": self.caught,
            "error": self.error
        }


class FaultSimulationReporter:
    """Thread-safe reporter for fault simulation results"""
    
    def __init__(self):
        self._results: Dict[str, Dict[str, Dict[str, List[TestResult]]]] = {}
        self._lock = threading.Lock()
        self._metadata = {
            "generated_at": None,
            "total_endpoints": 0,
            "total_fields": 0,
            "total_faults": 0,
            "total_tests": 0,
            "caught_faults": 0,
            "missed_faults": 0
        }
    
    def record_result(self, endpoint: str, field: str, fault_type: str, result: TestResult) -> None:
        """
        Record a fault simulation result.
        
        Args:
            endpoint: API endpoint path (e.g., '/api/v1/users')
            field: Field name that was mutated
            fault_type: Type of fault that was applied
            result: Test execution result
        """
        with self._lock:
            # Ensure nested structure exists
            if endpoint not in self._results:
                self._results[endpoint] = {}
            
            if field not in self._results[endpoint]:
                self._results[endpoint][field] = {}
            
            if fault_type not in self._results[endpoint][field]:
                self._results[endpoint][field][fault_type] = []
            
            # Add the result
            self._results[endpoint][field][fault_type].append(result)
    
    def generate_report(self, output_path: str) -> None:
        """
        Generate and save the fault simulation report.
        
        Args:
            output_path: Path where to save the report
        """
        with self._lock:
            # Prepare report data
            report_data = {}
            
            # Convert results to dictionary format
            for endpoint, fields in self._results.items():
                report_data[endpoint] = {}
                for field, faults in fields.items():
                    report_data[endpoint][field] = {}
                    for fault_type, results in faults.items():
                        report_data[endpoint][field][fault_type] = [
                            result.to_dict() for result in results
                        ]
            
            # Calculate metadata
            self._calculate_metadata()
            
            # Create full report structure
            full_report = {
                "metadata": self._metadata,
                "results": report_data
            }
            
            # Ensure output directory exists
            output_dir = Path(output_path).parent
            output_dir.mkdir(parents=True, exist_ok=True)
            
            # Write report to file
            with open(output_path, 'w', encoding='utf-8') as f:
                json.dump(full_report, f, indent=2, ensure_ascii=False)
            
            print(f"[Metatest] Fault simulation report generated: {output_path}")
            self._print_summary()
    
    def _calculate_metadata(self) -> None:
        """Calculate report metadata statistics"""
        self._metadata["generated_at"] = datetime.now().isoformat()
        self._metadata["total_endpoints"] = len(self._results)
        
        total_fields = 0
        total_faults = 0
        total_tests = 0
        caught_faults = 0
        
        for endpoint, fields in self._results.items():
            total_fields += len(fields)
            
            for field, faults in fields.items():
                total_faults += len(faults)
                
                for fault_type, results in faults.items():
                    total_tests += len(results)
                    caught_faults += sum(1 for result in results if result.caught)
        
        self._metadata["total_fields"] = total_fields
        self._metadata["total_faults"] = total_faults
        self._metadata["total_tests"] = total_tests
        self._metadata["caught_faults"] = caught_faults
        self._metadata["missed_faults"] = total_tests - caught_faults
    
    def _print_summary(self) -> None:
        """Print a summary of the fault simulation results"""
        metadata = self._metadata
        total_tests = metadata["total_tests"]
        caught = metadata["caught_faults"]
        missed = metadata["missed_faults"]
        
        if total_tests == 0:
            print("[Metatest] No fault simulations were executed")
            return
        
        catch_rate = (caught / total_tests) * 100 if total_tests > 0 else 0
        
        print("\n" + "="*60)
        print("METATEST FAULT SIMULATION SUMMARY")
        print("="*60)
        print(f"Total Endpoints:    {metadata['total_endpoints']}")
        print(f"Total Fields:       {metadata['total_fields']}")
        print(f"Total Fault Types:  {metadata['total_faults']}")
        print(f"Total Test Runs:    {total_tests}")
        print(f"Faults Caught:      {caught}")
        print(f"Faults Missed:      {missed}")
        print(f"Detection Rate:     {catch_rate:.1f}%")
        print("="*60)
        
        if missed > 0:
            print(f"\n[WARN] {missed} faults were NOT detected by your tests!")
            print("   Consider reviewing and strengthening your assertions.")
        else:
            print("\n[OK] All simulated faults were detected by your tests!")
    
    def get_results_summary(self) -> Dict[str, Any]:
        """Get summary statistics of the results"""
        with self._lock:
            self._calculate_metadata()
            return self._metadata.copy()
    
    def clear_results(self) -> None:
        """Clear all recorded results"""
        with self._lock:
            self._results.clear()
            self._metadata = {
                "generated_at": None,
                "total_endpoints": 0,
                "total_fields": 0,
                "total_faults": 0,
                "total_tests": 0,
                "caught_faults": 0,
                "missed_faults": 0
            }
    
    def has_results(self) -> bool:
        """Check if any results have been recorded"""
        with self._lock:
            return len(self._results) > 0


# Global reporter instance
global_reporter = FaultSimulationReporter()