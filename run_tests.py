import os
import sys
import unittest
import subprocess
from pathlib import Path

def setup_test_environment():
    """Setup test environment and directories"""
    # Create test directories if they don't exist
    test_dirs = [
        'tests/unit',
        'tests/integration',
        'tests/performance',
        'tests/regression',
        'tests/system',
        'tests/e2e'
    ]
    
    for dir_path in test_dirs:
        Path(dir_path).mkdir(parents=True, exist_ok=True)
    
    # Create results directory
    Path('system_test_results').mkdir(exist_ok=True)

def install_dependencies():
    """Install required packages"""
    requirements = [
        'chess>=1.9.4',
        'pytest>=7.3.1',
        'pytest-cov>=4.1.0',
        'psutil>=5.9.0'
    ]
    
    # Write temporary requirements file
    with open('test_requirements.txt', 'w') as f:
        for req in requirements:
            f.write(f"{req}\n")
    
    # Install requirements
    subprocess.run([sys.executable, '-m', 'pip', 'install', '-r', 'test_requirements.txt'])
    
    # Cleanup
    os.remove('test_requirements.txt')

def run_all_tests():
    """Run all test suites"""
    # Add source directories to path
    sys.path.append(str(Path.cwd() / 'src'))
    sys.path.append(str(Path.cwd()))
    
    # Discover and run tests
    loader = unittest.TestLoader()
    start_dir = 'tests'
    suite = loader.discover(start_dir)
    
    runner = unittest.TextTestRunner(verbosity=2)
    result = runner.run(suite)
    
    return result.wasSuccessful()

def main():
    print("Setting up test environment...")
    setup_test_environment()
    
    print("\nInstalling dependencies...")
    install_dependencies()
    
    print("\nRunning all tests...")
    success = run_all_tests()
    
    if success:
        print("\nAll tests passed!")
        sys.exit(0)
    else:
        print("\nSome tests failed!")
        sys.exit(1)

if __name__ == '__main__':
    main() 