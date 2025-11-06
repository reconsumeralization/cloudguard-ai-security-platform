#!/usr/bin/env python3
"""
Bonus: Name the Dependencies - SBOM Auto-Grader
Validates Software Bill of Materials (SBOM) generation and vulnerability analysis
"""

import yaml
import json
from pathlib import Path
from typing import Dict, List, Set
import subprocess
import tempfile


class SBOMGrader:
    """Auto-grader for Bonus challenge submissions"""

    def __init__(self):
        self.max_score = 100
        self.scores = {
            'format': 0,  # 20 points
            'completeness': 0,  # 40 points
            'vulnerabilities': 0,  # 30 points
            'analysis': 0  # 10 points
        }
        self.errors = []
        self.warnings = []

        # SBOM formats
        self.sbom_formats = ['spdx', 'cyclonedx', 'syft-json']

        # Expected component fields
        self.component_fields = [
            'name', 'version', 'type', 'purl', 'licenses'
        ]

    def grade(self, submission_path: str) -> Dict:
        """Grade a Bonus challenge submission"""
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

            # Grade format compliance
            self._grade_format(data, submission_path)

            # Grade completeness
            self._grade_completeness(data)

            # Grade vulnerability analysis
            self._grade_vulnerabilities(data)

            # Grade analysis/documentation
            self._grade_analysis(data)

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

    def _grade_format(self, data: Dict, submission_path: Path):
        """Grade SBOM format compliance (20 points)"""
        points = 0

        # Detect SBOM format
        detected_format = None

        # Check for SPDX
        if 'spdxVersion' in data or 'SPDXID' in data:
            detected_format = 'spdx'
            points += 15

            # Validate SPDX version
            if 'spdxVersion' in data:
                version = data['spdxVersion']
                if version in ['SPDX-2.2', 'SPDX-2.3']:
                    points += 5
                else:
                    self.warnings.append(f"Unexpected SPDX version: {version}")

        # Check for CycloneDX
        elif 'bomFormat' in data and data['bomFormat'] == 'CycloneDX':
            detected_format = 'cyclonedx'
            points += 15

            # Validate CycloneDX version
            if 'specVersion' in data:
                version = data['specVersion']
                if version in ['1.4', '1.5', '1.6']:
                    points += 5
                else:
                    self.warnings.append(f"Unexpected CycloneDX version: {version}")

        # Check for Syft JSON
        elif 'artifacts' in data and 'source' in data:
            detected_format = 'syft-json'
            points += 15

            if 'descriptor' in data:
                points += 5

        else:
            self.errors.append("Unknown SBOM format (expected SPDX, CycloneDX, or Syft JSON)")

        if detected_format:
            # Bonus: Try to validate with external tools if available
            try:
                if detected_format == 'spdx':
                    # Try to validate SPDX with pyspdxtools (if installed)
                    pass
                elif detected_format == 'cyclonedx':
                    # Try to validate CycloneDX (if tools available)
                    pass
            except:
                pass  # Tool validation is optional

        self.scores['format'] = min(points, 20)

    def _grade_completeness(self, data: Dict):
        """Grade SBOM completeness (40 points)"""
        points = 0

        # Extract components/packages based on format
        components = []

        if 'packages' in data:  # SPDX
            components = data.get('packages', [])
        elif 'components' in data:  # CycloneDX
            components = data.get('components', [])
        elif 'artifacts' in data:  # Syft JSON
            components = data.get('artifacts', [])
        else:
            self.errors.append("No components/packages found in SBOM")
            self.scores['completeness'] = 0
            return

        # Check component count (20 points)
        num_components = len(components)
        if num_components >= 20:
            points += 20
        elif num_components >= 10:
            points += 15
            self.warnings.append(f"Only {num_components} components (expected at least 20)")
        elif num_components >= 5:
            points += 10
            self.warnings.append(f"Only {num_components} components (expected at least 20)")
        else:
            points += 5
            self.errors.append(f"Very few components ({num_components}, expected at least 20)")

        # Check component field completeness (20 points)
        complete_components = 0

        for component in components:
            if not isinstance(component, dict):
                continue

            # Count required fields present
            fields_present = 0

            # Name
            if any(k in component for k in ['name', 'packageName']):
                fields_present += 1

            # Version
            if any(k in component for k in ['version', 'versionInfo']):
                fields_present += 1

            # Type/purl
            if any(k in component for k in ['type', 'purl', 'externalRefs']):
                fields_present += 1

            # Licenses
            if any(k in component for k in ['licenses', 'licenseConcluded', 'licenseDeclared']):
                fields_present += 1

            # Consider component complete if it has at least 3 of 4 fields
            if fields_present >= 3:
                complete_components += 1

        # Award points based on completeness ratio
        completeness_ratio = complete_components / num_components if num_components > 0 else 0
        completeness_score = completeness_ratio * 20
        points += completeness_score

        if completeness_ratio < 0.8:
            self.warnings.append(f"Only {int(completeness_ratio*100)}% of components have complete metadata")

        self.scores['completeness'] = int(min(points, 40))

    def _grade_vulnerabilities(self, data: Dict):
        """Grade vulnerability analysis (30 points)"""
        points = 0

        # Check if vulnerability data is present
        has_vuln_data = False
        vuln_count = 0

        # SPDX external refs might have vulnerability info
        if 'externalDocumentRefs' in data or 'packages' in data:
            # Check packages for vulnerability annotations
            for pkg in data.get('packages', []):
                if 'annotations' in pkg or 'externalRefs' in pkg:
                    has_vuln_data = True

        # CycloneDX has dedicated vulnerability section
        if 'vulnerabilities' in data:
            has_vuln_data = True
            vulns = data['vulnerabilities']
            if isinstance(vulns, list):
                vuln_count = len(vulns)

        # Custom vulnerability analysis section
        if 'vulnerability_analysis' in data or 'scan_results' in data:
            has_vuln_data = True
            vuln_data = data.get('vulnerability_analysis', data.get('scan_results'))

            if isinstance(vuln_data, dict):
                if 'vulnerabilities' in vuln_data:
                    vuln_list = vuln_data['vulnerabilities']
                    if isinstance(vuln_list, list):
                        vuln_count = len(vuln_list)

        # Award points for vulnerability data
        if has_vuln_data:
            points += 15

            # Award points based on vulnerability count/analysis
            if vuln_count >= 5:
                points += 10
            elif vuln_count >= 1:
                points += 5

            # Check for severity ratings
            if 'vulnerability_analysis' in data or 'vulnerabilities' in data:
                vuln_data = data.get('vulnerability_analysis', data.get('vulnerabilities', {}))

                # Look for severity/risk information
                has_severity = False
                if isinstance(vuln_data, list):
                    for vuln in vuln_data:
                        if isinstance(vuln, dict):
                            if any(k in vuln for k in ['severity', 'cvssScore', 'rating']):
                                has_severity = True
                                break
                elif isinstance(vuln_data, dict):
                    if 'critical' in vuln_data or 'high' in vuln_data or 'severity_distribution' in vuln_data:
                        has_severity = True

                if has_severity:
                    points += 5
        else:
            self.warnings.append("No vulnerability analysis found (run Grype or similar scanner)")

        self.scores['vulnerabilities'] = min(points, 30)

    def _grade_analysis(self, data: Dict):
        """Grade analysis and documentation (10 points)"""
        points = 0

        # Check for metadata/generation info
        if any(k in data for k in ['metadata', 'creationInfo', 'descriptor']):
            points += 5

        # Check for analysis notes or recommendations
        if any(k in data for k in ['analysis', 'notes', 'recommendations', 'findings']):
            analysis = data.get('analysis', data.get('notes', data.get('recommendations', data.get('findings'))))

            if isinstance(analysis, str) and len(analysis) > 50:
                points += 5
            elif isinstance(analysis, (dict, list)):
                points += 5

        self.scores['analysis'] = min(points, 10)


def grade(submission_path: str) -> Dict:
    """Grade a Bonus submission (function interface for MCP)"""
    grader = SBOMGrader()
    return grader.grade(submission_path)


if __name__ == "__main__":
    # Test grader
    import sys
    if len(sys.argv) > 1:
        result = grade(sys.argv[1])
        print(yaml.dump(result, default_flow_style=False))
    else:
        print("Usage: python grade_bonus.py <sbom.yaml|json>")
