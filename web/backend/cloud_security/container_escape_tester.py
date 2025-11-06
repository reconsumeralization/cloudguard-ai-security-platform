#!/usr/bin/env python3
"""
Container Escape Tester - Active testing for container escape vulnerabilities
For CTF challenges involving cloud security
"""

import subprocess
import os
from pathlib import Path
from typing import List, Dict, Optional
from dataclasses import dataclass
from enum import Enum


class EscapeMethod(Enum):
    """Container escape methods"""
    DOCKER_SOCKET = "docker_socket"
    PRIVILEGED_MODE = "privileged_mode"
    PROC_FILESYSTEM = "proc_filesystem"
    CGROUP_RELEASE = "cgroup_release"
    METADATA_SERVICE = "metadata_service"
    KUBERNETES_API = "kubernetes_api"


@dataclass
class EscapeResult:
    """Result of an escape attempt"""
    method: EscapeMethod
    success: bool
    evidence: str
    risk_level: str  # 'critical', 'high', 'medium', 'low'
    remediation: str


class ContainerEscapeTester:
    """
    Tests for common container escape vectors
    WARNING: Only use in authorized CTF environments!
    """
    
    def __init__(self, safe_mode: bool = True):
        self.safe_mode = safe_mode  # If True, only checks, doesn't exploit
        self.results: List[EscapeResult] = []
    
    def check_docker_socket(self) -> EscapeResult:
        """Check for exposed Docker socket"""
        socket_paths = [
            '/var/run/docker.sock',
            '/run/docker.sock',
            '/google/host/var/run/docker.sock',
        ]
        
        for socket_path in socket_paths:
            if os.path.exists(socket_path):
                # Check if we can access it
                try:
                    stat_info = os.stat(socket_path)
                    
                    if self.safe_mode:
                        return EscapeResult(
                            method=EscapeMethod.DOCKER_SOCKET,
                            success=True,
                            evidence=f"Docker socket found at {socket_path}, mode: {oct(stat_info.st_mode)}",
                            risk_level='critical',
                            remediation="Remove Docker socket mount from container"
                        )
                    else:
                        # In CTF mode, could attempt actual escape
                        # This is where you'd run: docker -H unix:///socket run ...
                        pass
                except PermissionError:
                    pass
        
        return EscapeResult(
            method=EscapeMethod.DOCKER_SOCKET,
            success=False,
            evidence="No accessible Docker socket found",
            risk_level='low',
            remediation="N/A"
        )
    
    def check_privileged_mode(self) -> EscapeResult:
        """Check if container is running in privileged mode"""
        try:
            # Check /proc/self/status for capabilities
            with open('/proc/self/status', 'r') as f:
                status = f.read()
            
            # Check if we have all capabilities (privileged)
            if 'CapEff:\tffffffffffffffff' in status or 'CapEff:\t0000003fffffffff' in status:
                return EscapeResult(
                    method=EscapeMethod.PRIVILEGED_MODE,
                    success=True,
                    evidence="Container has full capabilities (privileged mode)",
                    risk_level='critical',
                    remediation="Run container without --privileged flag"
                )
        except Exception as e:
            pass
        
        return EscapeResult(
            method=EscapeMethod.PRIVILEGED_MODE,
            success=False,
            evidence="Container not running in privileged mode",
            risk_level='low',
            remediation="N/A"
        )
    
    def check_proc_filesystem(self) -> EscapeResult:
        """Check for /proc filesystem exposure"""
        dangerous_paths = [
            '/proc/1/environ',
            '/proc/1/cmdline',
            '/proc/sysrq-trigger',
        ]
        
        accessible = []
        for path in dangerous_paths:
            if os.path.exists(path):
                try:
                    with open(path, 'r') as f:
                        content = f.read(100)
                        accessible.append(f"{path}: {content[:50]}...")
                except:
                    pass
        
        if accessible:
            return EscapeResult(
                method=EscapeMethod.PROC_FILESYSTEM,
                success=True,
                evidence=f"Accessible: {', '.join(accessible)}",
                risk_level='high',
                remediation="Restrict /proc mounts in container"
            )
        
        return EscapeResult(
            method=EscapeMethod.PROC_FILESYSTEM,
            success=False,
            evidence="/proc filesystem properly isolated",
            risk_level='low',
            remediation="N/A"
        )
    
    def check_metadata_service(self) -> EscapeResult:
        """Check access to cloud metadata service"""
        if self.safe_mode:
            # Just check if we can resolve the address
            import socket
            
            metadata_hosts = [
                '169.254.169.254',  # AWS/GCP/Azure
                'metadata.google.internal',
            ]
            
            for host in metadata_hosts:
                try:
                    socket.gethostbyname(host)
                    return EscapeResult(
                        method=EscapeMethod.METADATA_SERVICE,
                        success=True,
                        evidence=f"Can reach metadata service: {host}",
                        risk_level='high',
                        remediation="Block access to metadata service via iptables"
                    )
                except:
                    pass
        
        return EscapeResult(
            method=EscapeMethod.METADATA_SERVICE,
            success=False,
            evidence="Metadata service not accessible",
            risk_level='low',
            remediation="N/A"
        )
    
    def check_kubernetes_api(self) -> EscapeResult:
        """Check Kubernetes service account exposure"""
        k8s_paths = [
            '/var/run/secrets/kubernetes.io/serviceaccount/token',
            '/var/run/secrets/kubernetes.io/serviceaccount/ca.crt',
            '/var/run/secrets/kubernetes.io/serviceaccount/namespace',
        ]
        
        found = []
        for path in k8s_paths:
            if os.path.exists(path):
                found.append(path)
        
        if found:
            return EscapeResult(
                method=EscapeMethod.KUBERNETES_API,
                success=True,
                evidence=f"Kubernetes service account found: {', '.join(found)}",
                risk_level='high',
                remediation="Use automountServiceAccountToken: false"
            )
        
        return EscapeResult(
            method=EscapeMethod.KUBERNETES_API,
            success=False,
            evidence="No Kubernetes service account mounted",
            risk_level='low',
            remediation="N/A"
        )
    
    def run_all_checks(self) -> List[EscapeResult]:
        """Run all container escape checks"""
        print("="*60)
        print("CONTAINER ESCAPE VULNERABILITY SCAN")
        print("="*60)
        print(f"Mode: {'SAFE' if self.safe_mode else 'ACTIVE'}")
        print()
        
        checks = [
            ("Docker Socket Exposure", self.check_docker_socket),
            ("Privileged Mode", self.check_privileged_mode),
            ("/proc Filesystem", self.check_proc_filesystem),
            ("Metadata Service", self.check_metadata_service),
            ("Kubernetes API", self.check_kubernetes_api),
        ]
        
        self.results = []
        
        for check_name, check_func in checks:
            print(f"Checking: {check_name}...")
            result = check_func()
            self.results.append(result)
            
            status = "🔴 VULNERABLE" if result.success else "✓ Secure"
            print(f"  {status}")
            print(f"  Risk Level: {result.risk_level.upper()}")
            print(f"  Evidence: {result.evidence}")
            if result.success:
                print(f"  Remediation: {result.remediation}")
            print()
        
        # Summary
        critical = sum(1 for r in self.results if r.success and r.risk_level == 'critical')
        high = sum(1 for r in self.results if r.success and r.risk_level == 'high')
        
        print("="*60)
        print("SUMMARY")
        print("="*60)
        print(f"Critical Vulnerabilities: {critical}")
        print(f"High Vulnerabilities: {high}")
        print(f"Total Checks: {len(self.results)}")
        print("="*60)
        
        return self.results
    
    def generate_report(self) -> Dict:
        """Generate JSON report of findings"""
        return {
            'scan_type': 'container_escape',
            'safe_mode': self.safe_mode,
            'results': [
                {
                    'method': r.method.value,
                    'success': r.success,
                    'evidence': r.evidence,
                    'risk_level': r.risk_level,
                    'remediation': r.remediation
                }
                for r in self.results
            ],
            'summary': {
                'critical': sum(1 for r in self.results if r.success and r.risk_level == 'critical'),
                'high': sum(1 for r in self.results if r.success and r.risk_level == 'high'),
                'medium': sum(1 for r in self.results if r.success and r.risk_level == 'medium'),
                'low': sum(1 for r in self.results if r.success and r.risk_level == 'low'),
            }
        }


def main():
    """CLI for container escape testing"""
    import argparse
    import json
    
    parser = argparse.ArgumentParser(
        description="Container Escape Vulnerability Tester (CTF/Educational Use Only)"
    )
    parser.add_argument(
        '--active',
        action='store_true',
        help='Run active exploitation (USE WITH CAUTION)'
    )
    parser.add_argument(
        '--output',
        help='Save report to JSON file'
    )
    
    args = parser.parse_args()
    
    if args.active:
        print("⚠️  WARNING: Active mode enabled!")
        print("    Only use in authorized CTF environments!")
        input("Press Enter to continue...")
    
    # Run tester
    tester = ContainerEscapeTester(safe_mode=not args.active)
    results = tester.run_all_checks()
    
    # Save report if requested
    if args.output:
        report = tester.generate_report()
        with open(args.output, 'w') as f:
            json.dump(report, f, indent=2)
        print(f"\n✓ Report saved to {args.output}")


if __name__ == '__main__':
    main()

