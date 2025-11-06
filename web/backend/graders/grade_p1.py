#!/usr/bin/env python3
"""
P1: Build the Record - Definitive Record Validation
Uses the official validate_dr.py from schemas/validators
"""

import sys
from pathlib import Path

# Add validators to path
sys.path.insert(0, str(Path(__file__).parent.parent.parent.parent / "schemas" / "validators"))

try:
    from validate_dr import DefinitiveRecordValidator
    VALIDATOR_AVAILABLE = True
except ImportError:
    VALIDATOR_AVAILABLE = False


def grade(filepath: str) -> dict:
    """
    Grade P1: Build the Record submission

    Args:
        filepath: Path to submitted YAML file

    Returns:
        {
            'score': int,
            'max_score': 200,
            'details': {
                'breakdown': dict,
                'errors': list,
                'warnings': list
            }
        }
    """
    MAX_SCORE = 200

    if not VALIDATOR_AVAILABLE:
        return {
            'score': 0,
            'max_score': MAX_SCORE,
            'details': {
                'error': 'Validator module not available',
                'breakdown': {},
                'errors': ['validate_dr.py not found in schemas/validators'],
                'warnings': []
            }
        }

    # Use the official validator
    validator = DefinitiveRecordValidator()

    try:
        is_valid, errors = validator.validate_file(Path(filepath))

        if is_valid:
            score = MAX_SCORE
        else:
            # Partial credit based on number of errors
            # Fewer errors = more points
            error_penalty = min(len(errors) * 20, MAX_SCORE)
            score = max(0, MAX_SCORE - error_penalty)

        return {
            'score': score,
            'max_score': MAX_SCORE,
            'details': {
                'breakdown': {
                    'validation_passed': is_valid,
                    'error_count': len(errors),
                    'error_penalty': MAX_SCORE - score if not is_valid else 0
                },
                'errors': errors if not is_valid else [],
                'warnings': []
            }
        }

    except Exception as e:
        return {
            'score': 0,
            'max_score': MAX_SCORE,
            'details': {
                'error': f'Grading error: {str(e)}',
                'breakdown': {},
                'errors': [str(e)],
                'warnings': []
            }
        }
