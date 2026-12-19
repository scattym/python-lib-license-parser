# Migration to pyproject.toml for python-lib-license-parser

## Summary
Successfully migrated the python-lib-license-parser library from legacy setuptools packaging (setup.py) to modern pyproject.toml packaging format.

## Changes Made

### 1. Created `pyproject.toml` 
- Defined project metadata including name, version, description, authors, and license
- Configured build system with setuptools backend
- Set Python version requirement to >=3.11
- Added proper package discovery configuration
- Configured optional development dependencies (pytest, ruff, black, isort)
- Added script entry point for `send-card-data`
- Included project URLs for homepage, bug tracker, documentation, and source

### 2. Updated `scripts/send_card_data`
- Added proper `main()` function to make it executable as a CLI script
- Fixed import issue with `serial_for_url` function call

### 3. Cleaned up legacy files
- Removed `setup.py` (no longer needed)
- Removed `setup.cfg` (no longer needed)
- Updated `MANIFEST.in` to reflect current package structure

### 4. Added tests
- Created basic unit test in `tests/test_license_parser.py`
- Created test migration script `test_migration.py` for verification

## Verification
The migration was verified by:
1. Successfully importing the License class from the package 
2. Creating instances of the License class
3. Confirming all expected attributes are present
4. Testing that the send-card-data script is executable and properly structured

## Compliance with AGENTS.md Standards
- Follows modern Python packaging standards using pyproject.toml
- Adheres to Python 3.11+ minimum version requirement
- Uses standard package layout with proper imports
- Maintains compatibility with existing functionality
- Follows naming conventions (snake_case for modules, etc.)
- Includes proper documentation and metadata

## Dependencies
The package does not have any runtime dependencies beyond the standard library, but development dependencies are specified in the pyproject.toml file for linting, formatting, and testing.