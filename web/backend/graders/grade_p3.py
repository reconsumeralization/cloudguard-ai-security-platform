#!/usr/bin/env python3
"""
P3: Classify the Risk - Risk Categorization Auto-Grader
Validates risk assessment and categorization of OT assets and zones
"""

import yaml
from pathlib import Path
from typing import Dict, List, Set


class RiskCategoryGrader:
    """Auto-grader for P3 challenge submissions"""

    def __init__(self):
        self.max_score = 200
        self.scores = {
            'structure': 0,  # 40 points
            'asset_risk': 0,  # 60 points
            'zone_risk': 0,  # 50 points
            'methodology': 0  # 50 points
        }
        self.errors = []
        self.warnings = []

        # Expected risk levels
        self.risk_levels = ['critical', 'high', 'medium', 'low']

        # Expected risk factors
        self.risk_factors = [
            'safety_impact',
            'availability_impact',
            'integrity_impact',
            'confidentiality_impact',
            'exposure',
            'exploitability'
        ]

    def grade(self, submission_path: str) -> Dict:
        """Grade a P3 submission"""
        try:
            submission_path = Path(submission_path)
            with open(submission_path, 'r', encoding='utf-8') as f:
                data = yaml.safe_load(f)

            # Grade structure
            self._grade_structure(data)

            # Grade asset risk assessments
            self._grade_asset_risk(data)

            # Grade zone risk assessments
            self._grade_zone_risk(data)

            # Grade methodology
            self._grade_methodology(data)

            total = sum(self.scores.values())

            return {
                'score': total,
                'max_score': self.max_score,
                'details': {
                    'breakdown': self.scores,
                    'errors': self.errors,
                    'warnings': self.warnings
                }
            }

        except yaml.YAMLError as e:
            return {
                'score': 0,
                'max_score': self.max_score,
                'details': {
                    'breakdown': self.scores,
                    'errors': [f"YAML parsing error: {str(e)}"],
                    'warnings': []
                }
            }
        except Exception as e:
            return {
                'score': 0,
                'max_score': self.max_score,
                'details': {
                    'breakdown': self.scores,
                    'errors': [f"Grading error: {str(e)}"],
                    'warnings': []
                }
            }

    def _grade_structure(self, data: Dict):
        """Grade the overall structure (40 points)"""
        points = 0

        # Check top-level keys
        required_keys = ['version', 'risk_assessment', 'methodology', 'references']
        for key in required_keys:
            if key in data:
                points += 5
            else:
                self.errors.append(f"Missing required key: {key}")

        # Check risk_assessment structure
        if 'risk_assessment' in data:
            risk_data = data['risk_assessment']
            if isinstance(risk_data, dict):
                points += 5
            else:
                self.errors.append("'risk_assessment' must be a dictionary")

            # Check for asset_risks and zone_risks
            if 'asset_risks' in risk_data:
                points += 7
            else:
                self.errors.append("Missing 'asset_risks' in risk_assessment")

            if 'zone_risks' in risk_data:
                points += 8
            else:
                self.errors.append("Missing 'zone_risks' in risk_assessment")
        else:
            self.errors.append("Missing 'risk_assessment' section")

        self.scores['structure'] = min(points, 40)

    def _grade_asset_risk(self, data: Dict):
        """Grade asset risk assessments (60 points)"""
        points = 0

        if 'risk_assessment' not in data or 'asset_risks' not in data['risk_assessment']:
            self.scores['asset_risk'] = 0
            return

        asset_risks = data['risk_assessment']['asset_risks']

        if not isinstance(asset_risks, list):
            self.errors.append("'asset_risks' should be a list")
            self.scores['asset_risk'] = 0
            return

        # Check coverage (20 points - expect at least 10 assets)
        num_assets = len(asset_risks)
        coverage_score = min((num_assets / 10) * 20, 20)
        points += coverage_score

        if num_assets < 10:
            self.warnings.append(f"Only {num_assets} assets assessed (expected at least 10)")

        # Check risk level distribution (20 points)
        risk_levels_used = set()
        for asset in asset_risks:
            if isinstance(asset, dict) and 'risk_level' in asset:
                risk_levels_used.add(asset['risk_level'])

        # Expect diverse risk levels (not all critical, not all low)
        if len(risk_levels_used) >= 3:
            points += 20
        elif len(risk_levels_used) >= 2:
            points += 15
            self.warnings.append("Limited risk level diversity (expected 3+)")
        else:
            points += 5
            self.warnings.append("Very limited risk level diversity")

        # Check risk factor completeness (20 points)
        complete_assessments = 0
        for asset in asset_risks:
            if not isinstance(asset, dict):
                continue

            # Check if asset has risk factors
            factors_present = 0
            for factor in ['safety_impact', 'availability_impact', 'integrity_impact']:
                if factor in asset:
                    factors_present += 1

            # Also check for justification
            if 'justification' in asset and factors_present >= 2:
                complete_assessments += 1

        factor_score = min((complete_assessments / num_assets) * 20, 20) if num_assets > 0 else 0
        points += factor_score

        if complete_assessments < num_assets:
            self.warnings.append(f"Only {complete_assessments}/{num_assets} assets have complete risk analysis")

        self.scores['asset_risk'] = int(points)

    def _grade_zone_risk(self, data: Dict):
        """Grade zone risk assessments (50 points)"""
        points = 0

        if 'risk_assessment' not in data or 'zone_risks' not in data['risk_assessment']:
            self.scores['zone_risk'] = 0
            return

        zone_risks = data['risk_assessment']['zone_risks']

        if not isinstance(zone_risks, list):
            self.errors.append("'zone_risks' should be a list")
            self.scores['zone_risk'] = 0
            return

        # Check coverage (20 points - expect at least 5 zones)
        num_zones = len(zone_risks)
        coverage_score = min((num_zones / 5) * 20, 20)
        points += coverage_score

        if num_zones < 5:
            self.warnings.append(f"Only {num_zones} zones assessed (expected at least 5)")

        # Check aggregate risk calculation (30 points)
        complete_zone_assessments = 0
        for zone in zone_risks:
            if not isinstance(zone, dict):
                continue

            # Check if zone has:
            # 1. Zone name
            # 2. Risk level
            # 3. Contributing assets list
            # 4. Aggregate calculation method
            has_name = 'zone_name' in zone
            has_risk = 'risk_level' in zone
            has_assets = 'contributing_assets' in zone
            has_method = 'aggregation_method' in zone or 'calculation' in zone

            if has_name and has_risk and has_assets:
                complete_zone_assessments += 1

            if has_method:
                # Bonus points for showing methodology
                points += 2

        zone_score = min((complete_zone_assessments / num_zones) * 20, 20) if num_zones > 0 else 0
        points += zone_score

        if complete_zone_assessments < num_zones:
            self.warnings.append(f"Only {complete_zone_assessments}/{num_zones} zones have complete assessments")

        self.scores['zone_risk'] = int(min(points, 50))

    def _grade_methodology(self, data: Dict):
        """Grade methodology and references (50 points)"""
        points = 0

        # Check methodology (30 points)
        if 'methodology' in data:
            methodology = data['methodology']

            if isinstance(methodology, dict):
                # Check for key methodology components
                components = ['framework', 'likelihood_scoring', 'impact_scoring', 'risk_matrix']

                for component in components:
                    if component in methodology:
                        points += 5
                    else:
                        self.warnings.append(f"Missing methodology component: {component}")

                # Check if risk matrix is defined
                if 'risk_matrix' in methodology:
                    matrix = methodology['risk_matrix']
                    if isinstance(matrix, (dict, list)):
                        points += 10
                    else:
                        self.warnings.append("Risk matrix should be a structured definition")

            elif isinstance(methodology, str) and len(methodology) > 200:
                points += 20
                self.warnings.append("Methodology is text description (structured format recommended)")
            else:
                points += 10
                self.errors.append("Methodology should be detailed (200+ chars or structured)")

        # Check references (20 points)
        if 'references' in data:
            references = data['references']
            if isinstance(references, list):
                if len(references) >= 5:
                    points += 20
                elif len(references) >= 3:
                    points += 15
                else:
                    points += 10
                    self.warnings.append(f"Only {len(references)} references (expected at least 5)")

                # Check for industry standards (NIST, IEC, etc.)
                standards_mentioned = False
                for ref in references:
                    ref_str = str(ref).lower()
                    if any(std in ref_str for std in ['nist', 'iec', 'isa', 'nerc', 'iso']):
                        standards_mentioned = True
                        break

                if not standards_mentioned:
                    self.warnings.append("No industry standards referenced (NIST, IEC, ISA, etc.)")
            else:
                self.errors.append("'references' should be a list")

        self.scores['methodology'] = min(points, 50)


def grade(submission_path: str) -> Dict:
    """Grade a P3 submission (function interface for MCP)"""
    grader = RiskCategoryGrader()
    return grader.grade(submission_path)


if __name__ == "__main__":
    # Test grader
    import sys
    if len(sys.argv) > 1:
        result = grade(sys.argv[1])
        print(yaml.dump(result, default_flow_style=False))
    else:
        print("Usage: python grade_p3.py <submission.yaml>")
