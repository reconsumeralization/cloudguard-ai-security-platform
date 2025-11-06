#!/usr/bin/env python3
"""
P5: Trust but Verify - Third-Party Access Policy Auto-Grader
Validates third-party/vendor access control policies and procedures
"""

import yaml
import json
from pathlib import Path
from typing import Dict, List, Set


class ThirdPartyAccessGrader:
    """Auto-grader for P5 challenge submissions"""

    def __init__(self):
        self.max_score = 200
        self.scores = {
            'structure': 0,  # 30 points
            'policies': 0,  # 70 points
            'controls': 0,  # 60 points
            'procedures': 0  # 40 points
        }
        self.errors = []
        self.warnings = []

        # Expected policy sections
        self.policy_sections = [
            'access_request_process',
            'authentication_requirements',
            'authorization_levels',
            'monitoring',
            'audit_logging',
            'session_management',
            'emergency_access',
            'vendor_vetting'
        ]

        # Expected access controls
        self.access_controls = [
            'mfa', 'least_privilege', 'time_based', 'network_segmentation',
            'vpn', 'jump_host', 'session_recording', 'approval_workflow'
        ]

    def grade(self, submission_path: str) -> Dict:
        """Grade a P5 submission"""
        try:
            submission_path = Path(submission_path)

            # Determine file type
            if submission_path.suffix in ['.yaml', '.yml']:
                with open(submission_path, 'r', encoding='utf-8') as f:
                    data = yaml.safe_load(f)
            elif submission_path.suffix == '.json':
                with open(submission_path, 'r', encoding='utf-8') as f:
                    data = json.load(f)
            else:
                return {
                    'score': 0,
                    'max_score': self.max_score,
                    'details': {
                        'breakdown': self.scores,
                        'errors': ['Unsupported file format (use YAML or JSON)'],
                        'warnings': []
                    }
                }

            # Grade structure
            self._grade_structure(data)

            # Grade policies
            self._grade_policies(data)

            # Grade controls
            self._grade_controls(data)

            # Grade procedures
            self._grade_procedures(data)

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

        except (yaml.YAMLError, json.JSONDecodeError) as e:
            return {
                'score': 0,
                'max_score': self.max_score,
                'details': {
                    'breakdown': self.scores,
                    'errors': [f"Parsing error: {str(e)}"],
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
        """Grade the overall structure (30 points)"""
        points = 0

        # Check top-level keys
        required_keys = ['version', 'policy', 'scope']
        for key in required_keys:
            if key in data:
                points += 5
            else:
                self.errors.append(f"Missing required key: {key}")

        # Check policy structure
        if 'policy' in data:
            policy = data['policy']
            if isinstance(policy, dict):
                points += 10
            else:
                self.errors.append("'policy' must be a dictionary")

            # Check for key policy components
            if 'third_party_access' in policy or 'vendor_access' in policy:
                points += 5
            else:
                self.errors.append("Missing 'third_party_access' or 'vendor_access' section")
        else:
            self.errors.append("Missing 'policy' section")

        self.scores['structure'] = min(points, 30)

    def _grade_policies(self, data: Dict):
        """Grade policy completeness (70 points)"""
        points = 0

        if 'policy' not in data:
            self.scores['policies'] = 0
            return

        policy = data['policy']
        access_policy = policy.get('third_party_access', policy.get('vendor_access', {}))

        if not isinstance(access_policy, dict):
            self.errors.append("Access policy should be a dictionary")
            self.scores['policies'] = 0
            return

        # Check policy sections coverage (40 points - 5 per section)
        sections_covered = 0
        for section in self.policy_sections:
            # Check various naming conventions
            if (section in access_policy or
                section.replace('_', '-') in access_policy or
                section in policy):
                sections_covered += 1

        section_score = min((sections_covered / len(self.policy_sections)) * 40, 40)
        points += section_score

        missing_sections = len(self.policy_sections) - sections_covered
        if missing_sections > 0:
            self.warnings.append(f"Missing {missing_sections} policy sections (expected {len(self.policy_sections)})")

        # Check vendor/contractor listing (30 points)
        has_vendor_list = False
        vendor_count = 0

        if 'vendors' in data or 'contractors' in data or 'third_parties' in data:
            vendor_list = data.get('vendors', data.get('contractors', data.get('third_parties', [])))

            if isinstance(vendor_list, list):
                has_vendor_list = True
                vendor_count = len(vendor_list)

                # Check vendor entry completeness
                complete_vendors = 0
                for vendor in vendor_list:
                    if isinstance(vendor, dict):
                        # Check if vendor has required fields
                        has_name = 'name' in vendor or 'vendor_name' in vendor
                        has_access_level = 'access_level' in vendor or 'permissions' in vendor
                        has_justification = 'business_justification' in vendor or 'purpose' in vendor

                        if has_name and has_access_level:
                            complete_vendors += 1

                # Award points based on vendor completeness
                if vendor_count >= 5 and complete_vendors == vendor_count:
                    points += 30
                elif vendor_count >= 3 and complete_vendors >= vendor_count * 0.8:
                    points += 25
                elif vendor_count >= 1:
                    points += 15
                    self.warnings.append(f"Vendor list incomplete or too small ({vendor_count} vendors)")

        if not has_vendor_list:
            self.warnings.append("No vendor/contractor list provided")

        self.scores['policies'] = int(min(points, 70))

    def _grade_controls(self, data: Dict):
        """Grade access control mechanisms (60 points)"""
        points = 0

        if 'policy' not in data:
            self.scores['controls'] = 0
            return

        policy = data['policy']

        # Look for controls in various sections
        controls_found = set()

        # Search entire policy structure for control keywords
        def search_controls(obj):
            if isinstance(obj, dict):
                for key, value in obj.items():
                    key_lower = key.lower()
                    for control in self.access_controls:
                        if control.replace('_', '') in key_lower or control in key_lower:
                            controls_found.add(control)
                    search_controls(value)
            elif isinstance(obj, list):
                for item in obj:
                    search_controls(item)
            elif isinstance(obj, str):
                obj_lower = obj.lower()
                for control in self.access_controls:
                    if control.replace('_', ' ') in obj_lower or control in obj_lower:
                        controls_found.add(control)

        search_controls(policy)

        # Award points for controls (40 points - 5 per control, max 40)
        control_score = min(len(controls_found) * 5, 40)
        points += control_score

        if len(controls_found) < 6:
            self.warnings.append(f"Only {len(controls_found)} access controls identified (expected at least 6)")

        # Check for technical implementation details (20 points)
        implementation_sections = [
            'authentication', 'authorization', 'network_controls',
            'monitoring', 'logging', 'incident_response'
        ]

        implementation_found = 0
        for section in implementation_sections:
            if section in policy or section in data:
                section_data = policy.get(section, data.get(section))
                if isinstance(section_data, dict) and len(section_data) > 0:
                    implementation_found += 1

        impl_score = min((implementation_found / len(implementation_sections)) * 20, 20)
        points += impl_score

        self.scores['controls'] = int(min(points, 60))

    def _grade_procedures(self, data: Dict):
        """Grade operational procedures (40 points)"""
        points = 0

        # Check for procedure documentation (25 points)
        procedure_sections = [
            'access_request_procedure',
            'access_approval_workflow',
            'access_provisioning',
            'access_review',
            'access_revocation'
        ]

        procedures_found = 0
        for section in procedure_sections:
            # Check in policy or at top level
            if section in data.get('policy', {}) or section in data:
                procedures_found += 1

        # Also check for 'procedures' section
        if 'procedures' in data:
            procedures = data['procedures']
            if isinstance(procedures, dict) and len(procedures) >= 3:
                procedures_found += 2

        procedure_score = min((procedures_found / len(procedure_sections)) * 25, 25)
        points += procedure_score

        if procedures_found < len(procedure_sections):
            self.warnings.append(f"Only {procedures_found} procedures documented (expected {len(procedure_sections)})")

        # Check for compliance/standards references (15 points)
        standards_found = False
        compliance_keywords = ['nist', 'iec', 'isa', 'nerc cip', 'iso 27001', 'soc 2', 'compliance']

        def search_compliance(obj):
            if isinstance(obj, str):
                return any(std in obj.lower() for std in compliance_keywords)
            elif isinstance(obj, dict):
                return any(search_compliance(v) for v in obj.values())
            elif isinstance(obj, list):
                return any(search_compliance(item) for item in obj)
            return False

        if search_compliance(data):
            standards_found = True
            points += 15
        else:
            self.warnings.append("No compliance/standards references found (NIST, IEC, ISA, etc.)")

        self.scores['procedures'] = min(points, 40)


def grade(submission_path: str) -> Dict:
    """Grade a P5 submission (function interface for MCP)"""
    grader = ThirdPartyAccessGrader()
    return grader.grade(submission_path)


if __name__ == "__main__":
    # Test grader
    import sys
    if len(sys.argv) > 1:
        result = grade(sys.argv[1])
        print(yaml.dump(result, default_flow_style=False))
    else:
        print("Usage: python grade_p5.py <submission.yaml|json>")
