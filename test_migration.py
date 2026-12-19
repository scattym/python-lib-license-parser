#!/usr/bin/env python3

"""
Test script to verify that the pyproject.toml migration was successful.
This verifies:
1. The package can be imported
2. Basic functionality works
"""

import sys
import os

# Add the current directory to Python path so we can import our package
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

def test_import():
    """Test that we can import the license module"""
    try:
        from license.cardreader import License
        print("✓ Successfully imported License class")
        return True
    except Exception as e:
        print(f"✗ Failed to import License class: {e}")
        return False

def test_basic_functionality():
    """Test basic functionality of the License class"""
    try:
        from license.cardreader import License
        # Create an instance
        license_obj = License()
        print("✓ Successfully created License instance")
        
        # Check that it has expected attributes
        if hasattr(license_obj, 'fields'):
            print("✓ License object has fields attribute")
        else:
            print("✗ License object missing fields attribute")
            return False
            
        return True
    except Exception as e:
        print(f"✗ Failed basic functionality test: {e}")
        return False

def main():
    """Run all tests"""
    print("Testing pyproject.toml migration...")
    print("=" * 50)
    
    tests = [
        test_import,
        test_basic_functionality
    ]
    
    passed = 0
    total = len(tests)
    
    for test in tests:
        if test():
            passed += 1
    
    print("=" * 50)
    print(f"Results: {passed}/{total} tests passed")
    
    if passed == total:
        print("✓ All tests passed! Migration successful.")
        return 0
    else:
        print("✗ Some tests failed.")
        return 1

if __name__ == "__main__":
    sys.exit(main())