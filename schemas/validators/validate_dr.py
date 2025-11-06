#!/usr/bin/env python3
"""
Definitive Record Validator
Validates submitted definitive-record.yaml against schema
Returns score and detailed feedback
"""

import yaml
import json
import sys
from pathlib import Path
from datetime import datetime
from typing import Dict, List, Tuple
import re

class DefinitiveRecordValidator:
    def __init__(self, schema_path: str = None):
        if schema_path is None:
            schema_path = Path(__file__).parent.parent / "definitive-record.schema.yaml"

        with open(schema_path) as f:
            self.schema = yaml.safe_load(f)

        self.errors = []
        self.warnings = []
        self.score = {
            "completeness": 0,  # max 70
            "correctness": 0,   # max 80
            "documentation": 0, # max 30
            "evidence": 0,      # max 20
            "total": 0          # max 200
        }

    def validate(self, dr_path: str) -> Tuple[Dict, List, List]:
        """
        Validate a definitive record file
        Returns: (score_dict, errors, warnings)
        """
        try:
            with open(dr_path) as f:
                dr = yaml.safe_load(f)
        except Exception as e:
            self.errors.append(f"Failed to parse YAML: {e}")
            return self.score, self.errors, self.warnings

        # Check required top-level fields
        self._check_required_fields(dr)

        # Validate structure
        self._validate_plant(dr.get("plant", {}))
        self._validate_zones(dr.get("zones", []))
        self._validate_connectivity(dr.get("connectivity", {}))
        self._validate_docs(dr.get("docs", {}))
        self._validate_change_log(dr.get("change_log", []))

        # Check cross-references
        self._check_cross_references(dr)

        # Calculate final score
        self._calculate_score(dr)

        return self.score, self.errors, self.warnings

    def _check_required_fields(self, dr: Dict):
        """Check top-level required fields"""
        required = self.schema.get("required_fields", [])
        for field in required:
            if field not in dr:
                self.errors.append(f"Missing required field: {field}")
            else:
                self.score["completeness"] += 10

    def _validate_plant(self, plant: Dict):
        """Validate plant section"""
        if not plant:
            self.errors.append("Missing plant section")
            return

        required = ["name", "owner", "location"]
        for field in required:
            if field not in plant:
                self.errors.append(f"Missing plant.{field}")
            else:
                self.score["completeness"] += 3

        if "criticality" in plant:
            valid_criticality = ["critical", "high", "medium", "low"]
            if plant["criticality"] not in valid_criticality:
                self.errors.append(f"Invalid plant.criticality: {plant['criticality']}")
            else:
                self.score["correctness"] += 5

    def _validate_zones(self, zones: List):
        """Validate zones and assets"""
        if not zones:
            self.errors.append("No zones defined")
            return

        self.score["completeness"] += 10

        asset_ids = set()

        for i, zone in enumerate(zones):
            # Check required zone fields
            if "name" not in zone:
                self.errors.append(f"Zone {i}: missing name")
            if "level" not in zone:
                self.errors.append(f"Zone {i}: missing level")
            elif not (0 <= zone["level"] <= 5):
                self.errors.append(f"Zone {i}: invalid Purdue level {zone['level']}")
            else:
                self.score["correctness"] += 2

            # Validate assets
            assets = zone.get("assets", [])
            if not assets:
                self.warnings.append(f"Zone {zone.get('name', i)}: no assets")

            for j, asset in enumerate(assets):
                asset_id = asset.get("id")
                if not asset_id:
                    self.errors.append(f"Zone {zone.get('name')}, Asset {j}: missing id")
                    continue

                if asset_id in asset_ids:
                    self.errors.append(f"Duplicate asset ID: {asset_id}")
                asset_ids.add(asset_id)

                self._validate_asset(asset, zone.get("name"), asset_id)

        self.score["completeness"] += min(len(asset_ids) * 2, 20)

    def _validate_asset(self, asset: Dict, zone_name: str, asset_id: str):
        """Validate individual asset"""
        required = ["role", "vendor", "criticality"]
        for field in required:
            if field not in asset:
                self.errors.append(f"Asset {asset_id}: missing {field}")
            else:
                self.score["completeness"] += 1

        # Validate role
        valid_roles = ["PLC", "RTU", "HMI", "SCADA", "Historian", "Firewall",
                      "Switch", "Router", "IDS", "Workstation",
                      "Engineering_Station", "Safety_System"]
        if asset.get("role") not in valid_roles:
            self.errors.append(f"Asset {asset_id}: invalid role")
        else:
            self.score["correctness"] += 2

        # Validate IP address format
        if "ip_address" in asset:
            if not re.match(r"^(?:[0-9]{1,3}\.){3}[0-9]{1,3}$", asset["ip_address"]):
                self.errors.append(f"Asset {asset_id}: invalid IP address format")
            else:
                self.score["correctness"] += 1

        # Validate protocols
        protocols = asset.get("protocols", [])
        for proto in protocols:
            if "name" not in proto or "port" not in proto:
                self.errors.append(f"Asset {asset_id}: incomplete protocol definition")
            else:
                self.score["completeness"] += 1

    def _validate_connectivity(self, connectivity: Dict):
        """Validate connectivity section"""
        if not connectivity:
            self.warnings.append("No connectivity defined")
            return

        internal = connectivity.get("internal", [])
        external = connectivity.get("external", [])

        if internal:
            self.score["completeness"] += 5
            for conn in internal:
                if all(k in conn for k in ["from_zone", "to_zone", "conduit_type"]):
                    self.score["correctness"] += 3

        if external:
            self.score["completeness"] += 5
            for conn in external:
                if all(k in conn for k in ["peer", "trust", "purpose"]):
                    self.score["correctness"] += 3

                # Check for third-party controls
                if conn.get("trust") in ["partial", "low"]:
                    if "controls" not in conn or not conn["controls"]:
                        self.warnings.append(f"External connection to {conn.get('peer')}: low trust but no controls")
                    else:
                        self.score["correctness"] += 5

    def _validate_docs(self, docs: Dict):
        """Validate documentation section"""
        if not docs:
            self.warnings.append("No documentation section")
            return

        if "locations" in docs and docs["locations"]:
            self.score["documentation"] += 5

        if "sboms" in docs and docs["sboms"]:
            self.score["documentation"] += 10
            for sbom in docs["sboms"]:
                if "path" in sbom and "generated_by" in sbom:
                    self.score["correctness"] += 2

        if "network_diagrams" in docs:
            self.score["documentation"] += 5

    def _validate_change_log(self, change_log: List):
        """Validate change log / audit trail"""
        if not change_log:
            self.warnings.append("No change log entries")
            return

        self.score["documentation"] += 10

        for entry in change_log:
            required = ["timestamp", "author", "change_type", "description"]
            if all(k in entry for k in required):
                self.score["evidence"] += 2

            # Validate timestamp format
            if "timestamp" in entry:
                try:
                    datetime.fromisoformat(entry["timestamp"].replace("Z", "+00:00"))
                    self.score["correctness"] += 1
                except:
                    self.errors.append(f"Invalid timestamp format: {entry.get('timestamp')}")

    def _check_cross_references(self, dr: Dict):
        """Check that references between sections are valid"""
        zones = dr.get("zones", [])
        connectivity = dr.get("connectivity", {})

        # Collect all zone names and asset IDs
        zone_names = {z.get("name") for z in zones if "name" in z}
        asset_ids = set()
        for zone in zones:
            for asset in zone.get("assets", []):
                if "id" in asset:
                    asset_ids.add(asset["id"])

        # Check internal connectivity references
        for conn in connectivity.get("internal", []):
            from_zone = conn.get("from_zone")
            to_zone = conn.get("to_zone")

            if from_zone and from_zone not in zone_names:
                self.errors.append(f"Connectivity references unknown zone: {from_zone}")
            else:
                self.score["evidence"] += 2

            if to_zone and to_zone not in zone_names:
                self.errors.append(f"Connectivity references unknown zone: {to_zone}")
            else:
                self.score["evidence"] += 2

        # Check protocol peer references
        for zone in zones:
            for asset in zone.get("assets", []):
                for proto in asset.get("protocols", []):
                    peers = proto.get("peers", [])
                    for peer in peers:
                        if peer not in asset_ids:
                            self.warnings.append(f"Asset {asset.get('id')} protocol references unknown peer: {peer}")

    def _calculate_score(self, dr: Dict):
        """Calculate final score"""
        # Cap individual scores
        self.score["completeness"] = min(self.score["completeness"], 70)
        self.score["correctness"] = min(self.score["correctness"], 80)
        self.score["documentation"] = min(self.score["documentation"], 30)
        self.score["evidence"] = min(self.score["evidence"], 20)

        # Apply penalties for errors
        error_penalty = len(self.errors) * 5
        self.score["total"] = sum([
            self.score["completeness"],
            self.score["correctness"],
            self.score["documentation"],
            self.score["evidence"]
        ]) - error_penalty

        self.score["total"] = max(0, min(self.score["total"], 200))


def main():
    if len(sys.argv) < 2:
        print("Usage: validate_dr.py <path-to-definitive-record.yaml>")
        sys.exit(1)

    dr_path = sys.argv[1]

    if not Path(dr_path).exists():
        print(f"Error: File not found: {dr_path}")
        sys.exit(1)

    validator = DefinitiveRecordValidator()
    score, errors, warnings = validator.validate(dr_path)

    # Output results
    print("=" * 80)
    print("DEFINITIVE RECORD VALIDATION RESULTS")
    print("=" * 80)
    print()

    print("SCORE BREAKDOWN:")
    print(f"  Completeness:  {score['completeness']:3d}/70")
    print(f"  Correctness:   {score['correctness']:3d}/80")
    print(f"  Documentation: {score['documentation']:3d}/30")
    print(f"  Evidence:      {score['evidence']:3d}/20")
    print(f"  ----------------------------------------")
    print(f"  TOTAL:         {score['total']:3d}/200")
    print()

    if errors:
        print(f"ERRORS ({len(errors)}):")
        for err in errors:
            print(f"  ✗ {err}")
        print()

    if warnings:
        print(f"WARNINGS ({len(warnings)}):")
        for warn in warnings:
            print(f"  ⚠ {warn}")
        print()

    if not errors and not warnings:
        print("✓ No errors or warnings!")
        print()

    # Save results to JSON
    result_path = Path(dr_path).parent / "validation_result.json"
    with open(result_path, "w") as f:
        json.dump({
            "score": score,
            "errors": errors,
            "warnings": warnings
        }, f, indent=2)

    print(f"Results saved to: {result_path}")

    # Exit code based on score
    if score["total"] >= 160:
        sys.exit(0)  # Excellent
    elif score["total"] >= 100:
        sys.exit(0)  # Pass
    else:
        sys.exit(1)  # Fail


if __name__ == "__main__":
    main()
