"""
Cloud Security Module
Provides container escape detection and cloud security posture management tools.
"""

from .container_escape_tester import (
    ContainerEscapeTester,
    EscapeVulnerability,
    check_docker_socket,
    check_privileged_mode,
    check_kubernetes_escape,
    check_cloud_metadata_access,
    check_service_account_tokens
)

__all__ = [
    'ContainerEscapeTester',
    'EscapeVulnerability',
    'check_docker_socket',
    'check_privileged_mode',
    'check_kubernetes_escape',
    'check_cloud_metadata_access',
    'check_service_account_tokens'
]

__version__ = '1.0.0'

