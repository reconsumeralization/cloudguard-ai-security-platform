#!/usr/bin/env python3
"""
ERA (Enhanced Risk Assessment) Calculator
Calculates ERA scores from Definitive Record submissions
"""

import yaml
from pathlib import Path
from typing import Dict, List, Tuple


class ERACalculator:
    """Calculate ERA scores for OT assets"""

    def __init__(self):
        # ERA scoring factors (from CISA guidance)
        self.exposure_weights = {
            'internet': 1.0,
            'dmz': 0.7,
            'enterprise': 0.5,
            'ot': 0.3,
            'isolated': 0.1
        }

        self.criticality_weights = {
            'safety_critical': 1.0,
            'production_critical': 0.8,
            'support': 0.5,
            'monitoring': 0.3
        }

        self.vulnerability_weights = {
            'critical': 1.0,
            'high': 0.7,
            'medium': 0.4,
            'low': 0.1
        }

    def calculate_asset_era(self, asset: dict) -> Tuple[float, dict]:
        """
        Calculate ERA score for a single asset

        Returns:
            (era_score, breakdown_dict)
        """
        # Extract asset properties
        name = asset.get('name', 'Unknown')
        zone = asset.get('zone', 'unknown').lower()
        criticality = asset.get('criticality', 'support').lower()
        vulnerabilities = asset.get('vulnerabilities', [])

        # Map zone to exposure
        zone_exposure_map = {
            'level 0': 'isolated',
            'level 1': 'ot',
            'level 2': 'ot',
            'level 3': 'enterprise',
            'level 4': 'enterprise',
            'dmz': 'dmz',
            'internet': 'internet'
        }

        exposure = zone_exposure_map.get(zone, 'ot')
        exposure_score = self.exposure_weights.get(exposure, 0.5)

        # Criticality score
        criticality_score = self.criticality_weights.get(criticality, 0.5)

        # Vulnerability score (highest severity)
        vuln_score = 0.0
        if vulnerabilities:
            for vuln in vulnerabilities:
                severity = vuln.get('severity', 'low').lower()
                vuln_score = max(vuln_score, self.vulnerability_weights.get(severity, 0.1))

        # Calculate ERA (weighted average)
        # ERA = 0.4 * Exposure + 0.4 * Criticality + 0.2 * Vulnerability
        era_score = (
            0.4 * exposure_score +
            0.4 * criticality_score +
            0.2 * vuln_score
        )

        breakdown = {
            'exposure': {
                'zone': zone,
                'level': exposure,
                'score': exposure_score,
                'weight': 0.4
            },
            'criticality': {
                'level': criticality,
                'score': criticality_score,
                'weight': 0.4
            },
            'vulnerability': {
                'count': len(vulnerabilities),
                'max_severity': max((v.get('severity', 'low') for v in vulnerabilities), default='none'),
                'score': vuln_score,
                'weight': 0.2
            },
            'era_score': era_score
        }

        return era_score, breakdown

    def calculate_from_dr(self, dr_filepath: Path) -> Dict:
        """
        Calculate ERA scores from a Definitive Record YAML file

        Returns:
            {
                'assets': [
                    {
                        'name': str,
                        'era_score': float,
                        'breakdown': dict
                    }
                ],
                'summary': {
                    'total_assets': int,
                    'avg_era': float,
                    'high_risk_count': int,  # ERA > 0.7
                    'medium_risk_count': int,  # 0.4 < ERA <= 0.7
                    'low_risk_count': int  # ERA <= 0.4
                }
            }
        """
        try:
            with open(dr_filepath, 'r') as f:
                dr_data = yaml.safe_load(f)

            if not dr_data or 'assets' not in dr_data:
                return {
                    'error': 'No assets found in Definitive Record',
                    'assets': [],
                    'summary': {}
                }

            assets = dr_data['assets']
            era_results = []
            total_era = 0.0

            for asset in assets:
                era_score, breakdown = self.calculate_asset_era(asset)
                era_results.append({
                    'name': asset.get('name', 'Unknown'),
                    'zone': asset.get('zone', 'Unknown'),
                    'criticality': asset.get('criticality', 'Unknown'),
                    'era_score': round(era_score, 3),
                    'breakdown': breakdown
                })
                total_era += era_score

            # Calculate summary stats
            total_assets = len(era_results)
            avg_era = total_era / total_assets if total_assets > 0 else 0.0

            high_risk = sum(1 for a in era_results if a['era_score'] > 0.7)
            medium_risk = sum(1 for a in era_results if 0.4 < a['era_score'] <= 0.7)
            low_risk = sum(1 for a in era_results if a['era_score'] <= 0.4)

            # Sort by ERA score (highest first)
            era_results.sort(key=lambda x: x['era_score'], reverse=True)

            return {
                'assets': era_results,
                'summary': {
                    'total_assets': total_assets,
                    'avg_era': round(avg_era, 3),
                    'high_risk_count': high_risk,
                    'medium_risk_count': medium_risk,
                    'low_risk_count': low_risk
                }
            }

        except Exception as e:
            return {
                'error': str(e),
                'assets': [],
                'summary': {}
            }


def calculate_era_for_submission(dr_filepath: str) -> dict:
    """Convenience function to calculate ERA from a file path"""
    calculator = ERACalculator()
    return calculator.calculate_from_dr(Path(dr_filepath))
