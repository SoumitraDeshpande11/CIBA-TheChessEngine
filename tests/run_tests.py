import unittest
import sys
import os
import time
import multiprocessing as mp
from typing import List, Tuple
from tests.config import TEST_CONFIG, check_resource_limits
from tests.base_test import CIBABaseTest

def discover_tests(start_dir: str) -> List[unittest.TestSuite]:
    """Discover all test cases in the given directory"""
    loader = unittest.TestLoader()
    suites = []
    
    # Discover tests in each test category directory
    for category in ['unit', 'integration', 'performance', 'regression', 'e2e']:
        category_dir = os.path.join(start_dir, category)
        if os.path.exists(category_dir):
            suite = loader.discover(category_dir, pattern='test_*.py')
            if suite.countTestCases() > 0:
                suites.append((category, suite))
    
    return suites

def run_test_suite(suite: unittest.TestSuite) -> Tuple[int, int]:
    """Run a test suite and return (passed, failed) counts"""
    runner = unittest.TextTestRunner(
        verbosity=TEST_CONFIG['verbosity'],
        failfast=TEST_CONFIG['fail_fast']
    )
    
    result = runner.run(suite)
    return len(result.successes), len(result.failures) + len(result.errors)

def run_parallel_tests(suites: List[Tuple[str, unittest.TestSuite]]):
    """Run test suites in parallel"""
    with mp.Pool(processes=TEST_CONFIG['num_processes']) as pool:
        results = []
        for category, suite in suites:
            print(f"\nRunning {category} tests...")
            result = pool.apply_async(run_test_suite, (suite,))
            results.append((category, result))
        
        # Collect results
        total_passed = 0
        total_failed = 0
        for category, result in results:
            try:
                passed, failed = result.get(timeout=RESOURCE_LIMITS['max_test_time'])
                total_passed += passed
                total_failed += failed
                print(f"{category}: {passed} passed, {failed} failed")
            except TimeoutError:
                print(f"{category}: Timed out")
                total_failed += 1
    
    return total_passed, total_failed

def run_sequential_tests(suites: List[Tuple[str, unittest.TestSuite]]):
    """Run test suites sequentially"""
    total_passed = 0
    total_failed = 0
    
    for category, suite in suites:
        print(f"\nRunning {category} tests...")
        passed, failed = run_test_suite(suite)
        total_passed += passed
        total_failed += failed
        print(f"{category}: {passed} passed, {failed} failed")
    
    return total_passed, total_failed

def main():
    start_time = time.time()
    
    # Check system resources before starting
    if not check_resource_limits():
        print("Error: System resources already exceeded limits")
        return 1
    
    # Discover tests
    print("Discovering tests...")
    suites = discover_tests(os.path.dirname(__file__))
    if not suites:
        print("No tests found!")
        return 1
    
    # Run tests
    if TEST_CONFIG['parallel_tests']:
        total_passed, total_failed = run_parallel_tests(suites)
    else:
        total_passed, total_failed = run_sequential_tests(suites)
    
    # Print summary
    duration = time.time() - start_time
    print(f"\nTest Summary:")
    print(f"Duration: {duration:.2f}s")
    print(f"Total Passed: {total_passed}")
    print(f"Total Failed: {total_failed}")
    
    return 0 if total_failed == 0 else 1

if __name__ == '__main__':
    sys.exit(main()) 