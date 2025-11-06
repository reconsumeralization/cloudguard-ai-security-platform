#!/usr/bin/env python3
"""
Defensive OSINT Module
Teaches safe Google Dorking for defensive security auditing

IMPORTANT: Only use on domains you own or have explicit permission to audit.
This module is for DEFENSIVE purposes only - finding YOUR OWN exposed assets.
"""

import requests
import time
from typing import List, Dict
from urllib.parse import quote_plus


class DefensiveOSINT:
    """
    Defensive OSINT for finding exposed assets on YOUR OWN domains

    LEGAL USE ONLY:
    - Audit your own websites/infrastructure
    - With explicit written permission
    - For defensive security purposes
    - Report findings internally

    ILLEGAL:
    - Scanning others' domains without permission
    - Exploiting discovered vulnerabilities
    - Accessing unauthorized systems
    """

    def __init__(self, authorized_domains: List[str]):
        """
        Initialize with list of domains you OWN or have permission to audit

        Args:
            authorized_domains: List of domains you're authorized to scan
                               e.g., ['example.com', 'mycompany.org']
        """
        self.authorized_domains = authorized_domains
        self.user_agent = 'Mozilla/5.0 (Defensive Security Audit)'

        # Common exposure patterns (for defensive discovery)
        self.defensive_dorks = {
            'exposed_directories': 'site:{domain} intitle:"index of"',
            'config_files': 'site:{domain} filetype:env OR filetype:config',
            'backup_files': 'site:{domain} filetype:bak OR filetype:old OR filetype:backup',
            'database_dumps': 'site:{domain} filetype:sql',
            'log_files': 'site:{domain} filetype:log',
            'error_pages': 'site:{domain} intitle:"error" OR intitle:"warning"',
            'admin_panels': 'site:{domain} inurl:admin OR inurl:login',
            'api_keys': 'site:{domain} "api_key" OR "apikey" OR "api-key"',
            'credentials': 'site:{domain} "password" filetype:txt OR filetype:log',
            'git_exposure': 'site:{domain} inurl:.git',
        }

    def generate_audit_checklist(self, domain: str) -> Dict:
        """
        Generate a defensive audit checklist for a domain

        Args:
            domain: Domain to audit (must be in authorized_domains)

        Returns:
            Dictionary of dork queries to manually run
        """
        if domain not in self.authorized_domains:
            raise PermissionError(
                f"Domain {domain} not in authorized list. "
                "Only audit domains you own or have explicit permission for."
            )

        checklist = {
            'domain': domain,
            'authorization': f'Authorized for audit: {domain in self.authorized_domains}',
            'dork_queries': {},
            'instructions': (
                "MANUAL EXECUTION REQUIRED:\n"
                "1. Copy each query below\n"
                "2. Paste into Google Search\n"
                "3. Review results for exposed assets\n"
                "4. Document findings\n"
                "5. Remediate exposures immediately\n\n"
                "DO NOT use automated scrapers - violates Google TOS"
            )
        }

        for check_name, dork_template in self.defensive_dorks.items():
            query = dork_template.format(domain=domain)
            checklist['dork_queries'][check_name] = {
                'query': query,
                'search_url': f'https://www.google.com/search?q={quote_plus(query)}',
                'description': self._get_check_description(check_name)
            }

        return checklist

    def _get_check_description(self, check_name: str) -> str:
        """Get description of what each check finds"""
        descriptions = {
            'exposed_directories': 'Open directory listings that may expose file structure',
            'config_files': 'Configuration files that may contain secrets',
            'backup_files': 'Backup files that may contain sensitive data',
            'database_dumps': 'SQL dumps that may expose database contents',
            'log_files': 'Log files that may contain credentials or PII',
            'error_pages': 'Error pages that may leak system information',
            'admin_panels': 'Admin/login pages that should be behind VPN',
            'api_keys': 'Exposed API keys or tokens',
            'credentials': 'Files containing passwords or credentials',
            'git_exposure': 'Exposed .git directories with source code'
        }
        return descriptions.get(check_name, 'Security exposure')

    def generate_remediation_guide(self, finding_type: str) -> Dict:
        """
        Generate remediation steps for a finding

        Args:
            finding_type: Type of exposure found

        Returns:
            Remediation guide
        """
        remediations = {
            'exposed_directories': {
                'severity': 'MEDIUM',
                'immediate_actions': [
                    'Disable directory listing (Apache: Options -Indexes)',
                    'Add index.html to all directories',
                    'Verify no sensitive files in web root'
                ],
                'long_term': [
                    'Review file permissions',
                    'Implement access controls',
                    'Move sensitive files outside web root'
                ]
            },
            'config_files': {
                'severity': 'CRITICAL',
                'immediate_actions': [
                    'Remove .env, .config files from public web root',
                    'Add to .gitignore if using Git',
                    'Rotate any exposed credentials IMMEDIATELY',
                    'Block .env, .config in web server config'
                ],
                'long_term': [
                    'Use environment variables instead of config files',
                    'Implement secrets management (HashiCorp Vault, AWS Secrets Manager)',
                    'Add pre-commit hooks to prevent secret commits'
                ]
            },
            'backup_files': {
                'severity': 'HIGH',
                'immediate_actions': [
                    'Remove all .bak, .old, .backup files from web root',
                    'Move backups to private storage',
                    'Verify backups are not indexed'
                ],
                'long_term': [
                    'Automate backup rotation',
                    'Store backups in private S3/storage',
                    'Encrypt backups at rest'
                ]
            },
            'database_dumps': {
                'severity': 'CRITICAL',
                'immediate_actions': [
                    'Remove SQL dumps immediately',
                    'Rotate all database credentials',
                    'Notify affected users if PII exposed',
                    'File security incident report'
                ],
                'long_term': [
                    'Never store dumps in web-accessible locations',
                    'Use private backup solutions',
                    'Implement database access logging'
                ]
            },
            'api_keys': {
                'severity': 'CRITICAL',
                'immediate_actions': [
                    'Revoke exposed API keys immediately',
                    'Generate new keys',
                    'Review API usage logs for abuse',
                    'Remove files containing keys'
                ],
                'long_term': [
                    'Use secret scanning tools (trufflehog, git-secrets)',
                    'Implement key rotation policy',
                    'Use environment variables for keys'
                ]
            },
            'git_exposure': {
                'severity': 'CRITICAL',
                'immediate_actions': [
                    'Remove .git directory from web root',
                    'Add "RedirectMatch 404 /\\.git" to Apache config',
                    'Review commit history for exposed secrets',
                    'Rotate any credentials in commit history'
                ],
                'long_term': [
                    'Deploy from clean builds, not git checkouts',
                    'Use CI/CD pipelines',
                    'Implement git-secrets hooks'
                ]
            }
        }

        return remediations.get(finding_type, {
            'severity': 'UNKNOWN',
            'immediate_actions': ['Investigate finding', 'Consult security team'],
            'long_term': ['Review security practices']
        })

    def export_audit_report(self, domain: str, output_format: str = 'markdown') -> str:
        """
        Export audit checklist as a report

        Args:
            domain: Domain to audit
            output_format: 'markdown', 'html', or 'json'

        Returns:
            Formatted report
        """
        checklist = self.generate_audit_checklist(domain)

        if output_format == 'markdown':
            report = f"# Defensive OSINT Audit Checklist\n\n"
            report += f"**Domain:** {domain}\n"
            report += f"**Authorization:** {checklist['authorization']}\n\n"
            report += f"## Instructions\n\n{checklist['instructions']}\n\n"
            report += f"## Dork Queries\n\n"

            for check_name, details in checklist['dork_queries'].items():
                report += f"### {check_name.replace('_', ' ').title()}\n\n"
                report += f"**Description:** {details['description']}\n\n"
                report += f"**Query:**\n```\n{details['query']}\n```\n\n"
                report += f"**Search URL:** {details['search_url']}\n\n"

                remediation = self.generate_remediation_guide(check_name)
                report += f"**Severity:** {remediation['severity']}\n\n"
                report += f"**If Found - Immediate Actions:**\n"
                for action in remediation['immediate_actions']:
                    report += f"- {action}\n"
                report += "\n---\n\n"

            return report

        elif output_format == 'json':
            import json
            return json.dumps(checklist, indent=2)

        else:
            raise ValueError(f"Unsupported format: {output_format}")


# Example usage (defensive only)
def create_ctf_audit_checklist():
    """
    Create a defensive audit checklist for CTF infrastructure

    This is for CTF organizers to audit THEIR OWN infrastructure
    """
    # Only audit domains you own!
    authorized_domains = [
        # 'your-ctf-domain.com',  # Add your actual domain here
    ]

    if not authorized_domains:
        return {
            'error': 'No authorized domains configured',
            'message': 'Add your CTF domain to authorized_domains list'
        }

    osint = DefensiveOSINT(authorized_domains)

    reports = {}
    for domain in authorized_domains:
        reports[domain] = osint.export_audit_report(domain, 'markdown')

    return reports


# Educational example queries (no actual scanning)
EDUCATIONAL_EXAMPLES = {
    'description': 'Educational examples of Google Dork patterns (DO NOT RUN ON OTHERS)',
    'examples': {
        'Finding your exposed configs': 'site:yourdomain.com filetype:env',
        'Finding your exposed directories': 'site:yourdomain.com intitle:"index of"',
        'Finding your exposed backups': 'site:yourdomain.com filetype:bak',
        'Finding your exposed git': 'site:yourdomain.com inurl:.git',
        'Finding your exposed logs': 'site:yourdomain.com filetype:log',
    },
    'legal_reminder': (
        'LEGAL USE ONLY:\n'
        '✅ Search YOUR OWN domains\n'
        '✅ With written permission\n'
        '✅ For defensive purposes\n'
        '✅ Report findings internally\n\n'
        '❌ Do NOT scan others without permission\n'
        '❌ Do NOT exploit findings\n'
        '❌ Do NOT access unauthorized systems\n\n'
        'Violating these rules may violate Computer Fraud and Abuse Act (CFAA)'
    )
}
