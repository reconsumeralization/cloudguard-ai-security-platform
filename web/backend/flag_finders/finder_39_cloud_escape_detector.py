#!/usr/bin/env python3
"""
Cloud Escape Detector - Finds container escape vulnerabilities and cloud misconfigurations
Inspired by Google Cloud Shell escape techniques
"""

from typing import List
from pathlib import Path
import re

from .base import BaseFlagFinder, FlagResult


class CloudEscapeDetector(BaseFlagFinder):
    """
    Detects container escape paths and cloud security misconfigurations
    Based on real-world cloud vulnerabilities
    """
    
    def __init__(self):
        super().__init__()
        self.priority = 39
        
        # Dangerous paths and configurations
        self.escape_vectors = {
            # Docker socket exposure
            'docker_socket': [
                r'/run/docker\.sock',
                r'/var/run/docker\.sock',
                r'/google/host/var/run/docker\.sock',
                r'unix:///.*docker\.sock',
            ],
            
            # Kubernetes config exposure
            'k8s_config': [
                r'/etc/kubernetes/manifests/',
                r'/etc/kubernetes/.*\.yaml',
                r'\.kube/config',
                r'kubeconfig',
            ],
            
            # Container runtime exposure
            'runtime_exposure': [
                r'/proc/1/environ',
                r'/proc/self/cgroup',
                r'/.dockerenv',
                r'/sys/fs/cgroup',
            ],
            
            # Cloud metadata services
            'metadata_endpoints': [
                r'169\.254\.169\.254',
                r'metadata\.google\.internal',
                r'metadata\.google\.com',
                r'http://169\.254\.169\.254/latest/meta-data/',
            ],
            
            # Privileged configurations
            'privileged_config': [
                r'privileged:\s*true',
                r'--privileged',
                r'cap-add=ALL',
                r'--cap-add\s*ALL',
                r'hostPID:\s*true',
                r'hostNetwork:\s*true',
            ],
            
            # Service account tokens
            'service_tokens': [
                r'/var/run/secrets/kubernetes\.io/',
                r'KUBERNETES_SERVICE_HOST',
                r'serviceaccount',
            ],
        }
    
    async def find_flags(self, filepath: Path, content: bytes) -> List[FlagResult]:
        results = []
        
        # Try to decode content
        try:
            text = content.decode('utf-8', errors='ignore')
        except:
            return results
        
        # Check for escape vectors
        for vector_type, patterns in self.escape_vectors.items():
            for pattern in patterns:
                matches = re.finditer(pattern, text, re.IGNORECASE)
                
                for match in matches:
                    # Extract context around match
                    start = max(0, match.start() - 50)
                    end = min(len(text), match.end() + 50)
                    context_text = text[start:end]
                    
                    # Look for flags near the vulnerability
                    flag_pattern = re.compile(
                        r'flag\{[A-Za-z0-9_\-!@#$%^&*()+=]{6,}\}|'
                        r'CTF\{[^}]{6,}\}',
                        re.IGNORECASE
                    )
                    
                    # Check in wider context
                    wide_start = max(0, match.start() - 200)
                    wide_end = min(len(text), match.end() + 200)
                    wide_context = text[wide_start:wide_end]
                    
                    flag_matches = flag_pattern.finditer(wide_context)
                    
                    for flag_match in flag_matches:
                        confidence = self._calculate_confidence(vector_type, match.group(0))
                        
                        results.append(FlagResult(
                            flag=flag_match.group(0),
                            confidence=confidence,
                            finder=self.__class__.__name__,
                            location=f"{filepath.name} offset {match.start()}",
                            context=f"Found near {vector_type}: {match.group(0)[:50]}"
                        ))
        
        # Check for cloud provider credentials
        cloud_cred_patterns = [
            (r'GOOGLE_APPLICATION_CREDENTIALS', 0.88, 'GCP credentials'),
            (r'AWS_ACCESS_KEY_ID', 0.88, 'AWS credentials'),
            (r'AZURE_CLIENT_ID', 0.88, 'Azure credentials'),
            (r'gcloud\s+auth', 0.85, 'gcloud authentication'),
            (r'kubectl\s+config', 0.85, 'kubectl config'),
        ]
        
        for pattern, base_conf, desc in cloud_cred_patterns:
            matches = re.finditer(pattern, text, re.IGNORECASE)
            
            for match in matches:
                # Look for nearby flags
                start = max(0, match.start() - 300)
                end = min(len(text), match.end() + 300)
                region = text[start:end]
                
                flag_pattern = re.compile(
                    r'flag\{[A-Za-z0-9_\-!@#$%^&*()+=]{6,}\}|'
                    r'CTF\{[^}]{6,}\}',
                    re.IGNORECASE
                )
                
                for flag_match in flag_pattern.finditer(region):
                    results.append(FlagResult(
                        flag=flag_match.group(0),
                        confidence=base_conf,
                        finder=self.__class__.__name__,
                        location=str(filepath),
                        context=f"Found near {desc}"
                    ))
        
        # Check for container escape commands
        escape_commands = [
            (r'docker\s+-H\s+unix://.*docker\.sock', 0.92, 'Docker socket exploitation'),
            (r'nsenter\s+--target\s+1', 0.90, 'nsenter escape'),
            (r'chroot\s+/host', 0.88, 'chroot escape'),
            (r'mount\s+.*proc.*sys.*rootfs', 0.89, 'filesystem mount escape'),
        ]
        
        for pattern, conf, desc in escape_commands:
            matches = re.finditer(pattern, text, re.IGNORECASE)
            
            for match in matches:
                # Look for flags in proximity
                start = max(0, match.start() - 400)
                end = min(len(text), match.end() + 400)
                region = text[start:end]
                
                flag_pattern = re.compile(
                    r'flag\{[A-Za-z0-9_\-!@#$%^&*()+=]{6,}\}|'
                    r'CTF\{[^}]{6,}\}',
                    re.IGNORECASE
                )
                
                for flag_match in flag_pattern.finditer(region):
                    results.append(FlagResult(
                        flag=flag_match.group(0),
                        confidence=conf,
                        finder=self.__class__.__name__,
                        location=str(filepath),
                        context=f"Container escape technique: {desc}"
                    ))
        
        return results
    
    def _calculate_confidence(self, vector_type: str, matched_text: str) -> float:
        """Calculate confidence based on vector type"""
        confidence_map = {
            'docker_socket': 0.92,  # Very high - direct escape path
            'k8s_config': 0.88,     # High - configuration access
            'runtime_exposure': 0.85,  # High - container detection
            'metadata_endpoints': 0.90,  # Very high - cloud metadata
            'privileged_config': 0.93,  # Very high - privileged mode
            'service_tokens': 0.87,  # High - service account access
        }
        
        return confidence_map.get(vector_type, 0.75)


if __name__ == '__main__':
    import asyncio
    
    async def test():
        finder = CloudEscapeDetector()
        
        # Test case with Docker socket exposure
        test_content = b"""
        # Container escape via Docker socket
        sudo docker -H unix:///google/host/var/run/docker.sock pull alpine:latest
        
        flag{docker_socket_escape_ftw}
        
        # The flag is hidden in the container config
        """
        
        results = await finder.find_flags(Path("test.txt"), test_content)
        
        print("Cloud Escape Detection Results:")
        for r in results:
            print(f"  ✓ {r.flag}")
            print(f"    Confidence: {r.confidence:.2f}")
            print(f"    Context: {r.context}\n")
    
    asyncio.run(test())

