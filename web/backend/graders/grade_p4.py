#!/usr/bin/env python3
"""
P4: Draw the Line - Network Connectivity Auto-Grader
Validates network diagrams and connectivity analysis from PCAP files
"""

import yaml
import json
from pathlib import Path
from typing import Dict, List, Set, Tuple
import ipaddress


class ConnectivityGrader:
    """Auto-grader for P4 challenge submissions"""

    def __init__(self):
        self.max_score = 200
        self.scores = {
            'structure': 0,  # 30 points
            'connections': 0,  # 70 points
            'protocols': 0,  # 50 points
            'documentation': 0  # 50 points
        }
        self.errors = []
        self.warnings = []

        # Expected OT protocols
        self.ot_protocols = [
            'modbus', 'dnp3', 's7comm', 'profinet', 'opcua',
            'ethernet/ip', 'bacnet', 'mqtt', 'iec104'
        ]

        # Expected IT protocols
        self.it_protocols = [
            'http', 'https', 'ssh', 'rdp', 'smb', 'dns', 'ntp', 'snmp'
        ]

    def grade(self, submission_path: str) -> Dict:
        """Grade a P4 submission"""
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

            # Grade connections
            self._grade_connections(data)

            # Grade protocols
            self._grade_protocols(data)

            # Grade documentation
            self._grade_documentation(data)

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
        required_keys = ['version', 'network_map', 'analysis_source']
        for key in required_keys:
            if key in data:
                points += 5
            else:
                self.errors.append(f"Missing required key: {key}")

        # Check network_map structure
        if 'network_map' in data:
            network_map = data['network_map']
            if isinstance(network_map, dict):
                points += 5
            else:
                self.errors.append("'network_map' must be a dictionary")

            # Check for connections list
            if 'connections' in network_map:
                points += 10
            else:
                self.errors.append("Missing 'connections' in network_map")
        else:
            self.errors.append("Missing 'network_map' section")

        self.scores['structure'] = min(points, 30)

    def _grade_connections(self, data: Dict):
        """Grade connection mappings (70 points)"""
        points = 0

        if 'network_map' not in data or 'connections' not in data['network_map']:
            self.scores['connections'] = 0
            return

        connections = data['network_map']['connections']

        if not isinstance(connections, list):
            self.errors.append("'connections' should be a list")
            self.scores['connections'] = 0
            return

        # Check coverage (30 points - expect at least 20 connections)
        num_connections = len(connections)
        coverage_score = min((num_connections / 20) * 30, 30)
        points += coverage_score

        if num_connections < 20:
            self.warnings.append(f"Only {num_connections} connections (expected at least 20)")

        # Check connection completeness (40 points)
        complete_connections = 0
        unique_ips = set()
        zone_connections = set()

        for conn in connections:
            if not isinstance(conn, dict):
                continue

            # Check required fields
            has_source = 'source' in conn or 'src' in conn
            has_dest = 'destination' in conn or 'dst' in conn
            has_protocol = 'protocol' in conn
            has_port = 'port' in conn or 'dst_port' in conn

            if has_source and has_dest and has_protocol:
                complete_connections += 1

                # Collect unique IPs
                source = conn.get('source', conn.get('src', ''))
                dest = conn.get('destination', conn.get('dst', ''))

                if source:
                    unique_ips.add(source)
                if dest:
                    unique_ips.add(dest)

                # Check for zone information
                if 'source_zone' in conn and 'dest_zone' in conn:
                    zone_pair = (conn['source_zone'], conn['dest_zone'])
                    zone_connections.add(zone_pair)

        # Award points for completeness
        completeness_score = min((complete_connections / num_connections) * 25, 25) if num_connections > 0 else 0
        points += completeness_score

        # Award points for diversity (unique IPs)
        if len(unique_ips) >= 15:
            points += 10
        elif len(unique_ips) >= 10:
            points += 7
        elif len(unique_ips) >= 5:
            points += 4

        # Award points for zone mapping
        if len(zone_connections) >= 5:
            points += 5

        if complete_connections < num_connections:
            self.warnings.append(f"Only {complete_connections}/{num_connections} connections have complete info")

        if len(unique_ips) < 15:
            self.warnings.append(f"Only {len(unique_ips)} unique IPs identified (expected 15+)")

        self.scores['connections'] = int(min(points, 70))

    def _grade_protocols(self, data: Dict):
        """Grade protocol identification (50 points)"""
        points = 0

        if 'network_map' not in data or 'connections' not in data['network_map']:
            self.scores['protocols'] = 0
            return

        connections = data['network_map']['connections']
        protocols_found = set()

        # Extract protocols from connections
        for conn in connections:
            if isinstance(conn, dict) and 'protocol' in conn:
                protocol = conn['protocol'].lower()
                protocols_found.add(protocol)

        # Check for OT protocols (25 points)
        ot_found = set()
        for proto in protocols_found:
            for ot_proto in self.ot_protocols:
                if ot_proto.lower() in proto or proto in ot_proto.lower():
                    ot_found.add(ot_proto)

        ot_score = min((len(ot_found) / 5) * 25, 25)  # Expect at least 5 OT protocols
        points += ot_score

        if len(ot_found) < 5:
            self.warnings.append(f"Only {len(ot_found)} OT protocols identified (expected at least 5)")

        # Check for IT protocols (15 points)
        it_found = set()
        for proto in protocols_found:
            for it_proto in self.it_protocols:
                if it_proto.lower() in proto or proto in it_proto.lower():
                    it_found.add(it_proto)

        it_score = min((len(it_found) / 5) * 15, 15)  # Expect at least 5 IT protocols
        points += it_score

        # Check for protocol analysis (10 points)
        if 'protocol_summary' in data['network_map']:
            summary = data['network_map']['protocol_summary']
            if isinstance(summary, (dict, list)) and len(str(summary)) > 50:
                points += 10
            else:
                self.warnings.append("Protocol summary is too brief")

        self.scores['protocols'] = int(min(points, 50))

    def _grade_documentation(self, data: Dict):
        """Grade documentation and analysis (50 points)"""
        points = 0

        # Check analysis_source (20 points)
        if 'analysis_source' in data:
            source = data['analysis_source']
            if isinstance(source, dict):
                # Check for PCAP metadata
                if 'pcap_file' in source or 'capture_file' in source:
                    points += 10

                if 'capture_duration' in source or 'packet_count' in source:
                    points += 5

                if 'capture_date' in source or 'timestamp' in source:
                    points += 5
            elif isinstance(source, str) and len(source) > 50:
                points += 15
                self.warnings.append("Analysis source is text (structured format recommended)")

        # Check for network diagram (15 points)
        if 'diagram' in data or 'network_diagram' in data:
            diagram = data.get('diagram', data.get('network_diagram'))
            if isinstance(diagram, dict):
                # Check for nodes and edges
                if 'nodes' in diagram and 'edges' in diagram:
                    points += 15
                else:
                    points += 10
                    self.warnings.append("Diagram should include 'nodes' and 'edges'")
            elif isinstance(diagram, str):
                # Could be a URL or path to image
                points += 10

        # Check for anomalies/observations (15 points)
        if 'anomalies' in data or 'observations' in data or 'findings' in data:
            findings = data.get('anomalies', data.get('observations', data.get('findings')))
            if isinstance(findings, list):
                if len(findings) >= 5:
                    points += 15
                elif len(findings) >= 3:
                    points += 10
                else:
                    points += 5
            elif isinstance(findings, str) and len(findings) > 100:
                points += 10

        self.scores['documentation'] = min(points, 50)


def grade(submission_path: str) -> Dict:
    """Grade a P4 submission (function interface for MCP)"""
    grader = ConnectivityGrader()
    return grader.grade(submission_path)


if __name__ == "__main__":
    # Test grader
    import sys
    if len(sys.argv) > 1:
        result = grade(sys.argv[1])
        print(yaml.dump(result, default_flow_style=False))
    else:
        print("Usage: python grade_p4.py <submission.yaml|json>")
