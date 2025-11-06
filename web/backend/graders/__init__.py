"""
OT-DefRec CTF Auto-Graders
Auto-discovery plugin system - automatically loads all grade_*.py modules
"""

import importlib
from pathlib import Path

# Auto-discover all grader modules
_grader_dir = Path(__file__).parent
_graders = {}

for file in _grader_dir.glob('grade_*.py'):
    module_name = file.stem
    challenge = module_name.replace('grade_', '')

    try:
        # Dynamically import the module
        module = importlib.import_module(f'.{module_name}', package='graders')

        # Check if module has a grade function
        if hasattr(module, 'grade'):
            _graders[challenge] = module.grade
            print(f"[Grader] Loaded {challenge}: {module_name}")
        else:
            print(f"[Grader] Warning: {module_name} has no grade() function")

    except Exception as e:
        print(f"[Grader] Error loading {module_name}: {e}")

# Export discovered graders
def get_graders():
    """Get dictionary of all available graders"""
    return _graders.copy()

def get_grader(challenge: str):
    """Get grader function for a specific challenge"""
    return _graders.get(challenge)

__all__ = ['get_graders', 'get_grader']
