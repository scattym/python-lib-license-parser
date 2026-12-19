#!/usr/bin/env python3
"""
Final verification script for pyproject.toml migration.
"""

import sys
import os

def verify_package_structure():
    """Verify that all required files are in place"""
    required_files = [
        'pyproject.toml',
        'README.md', 
        'license/__init__.py',
        'license/cardreader.py',
        'scripts/send_card_data',
        'tests/test_license_parser.py'
    ]
    
    print("Verifying package structure...")
    all_good = True
    
    for file_path in required_files:
        if os.path.exists(file_path):
            print(f"✓ {file_path}")
        else:
            print(f"✗ Missing: {file_path}")
            all_good = False
    
    return all_good

def verify_imports():
    """Verify that imports work correctly"""
    try:
        sys.path.insert(0, '.')
        from license.cardreader import License
        print("✓ Successfully imported License class")
        
        # Test creating an instance
        license_obj = License()
        print("✓ Successfully created License instance")
        
        return True
    except Exception as e:
        print(f"✗ Import/creation failed: {e}")
        return False

def verify_script_entry_point():
    """Verify that the script entry point works"""
    try:
        # Check if the script file exists and is executable
        if os.path.exists('scripts/send_card_data') and os.access('scripts/send_card_data', os.X_OK):
            print("✓ send_card_data script exists and is executable")
            return True
        else:
            print("✗ send_card_data script missing or not executable")
            return False
    except Exception as e:
        print(f"✗ Script verification failed: {e}")
        return False

def main():
    """Run all verification checks"""
    print("=" * 60)
    print("FINAL VERIFICATION OF PYPROJECT.TOML MIGRATION")
    print("=" * 60)
    
    checks = [
        verify_package_structure,
        verify_imports,
        verify_script_entry_point
    ]
    
    passed = 0
    total = len(checks)
    
    for check in checks:
        if check():
            passed += 1
        print()
    
    print("=" * 60)
    print(f"FINAL RESULT: {passed}/{total} verification checks passed")
    
    if passed == total:
        print("🎉 ALL VERIFICATION CHECKS PASSED!")
        print("The migration from setup.py to pyproject.toml was successful.")
        return 0
    else:
        print("❌ SOME VERIFICATION CHECKS FAILED!")
        return 1

if __name__ == "__main__":
    sys.exit(main())