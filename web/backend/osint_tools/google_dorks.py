#!/usr/bin/env python3
"""
Google Dorks for CTF OSINT Reconnaissance
Automated Google Hacking Database queries for intelligence gathering
"""

from typing import List, Dict, Optional
from dataclasses import dataclass
import time
from enum import Enum


class DorkCategory(Enum):
    """Categories from GHDB"""
    FOOTHOLDS = "footholds"
    FILES = "files"
    DIRECTORIES = "directories"
    WEB_SERVERS = "web_servers"
    VULNERABLE_FILES = "vulnerable_files"
    VULNERABLE_SERVERS = "vulnerable_servers"
    ERROR_MESSAGES = "error_messages"
    FILES_WITH_JUICY_INFO = "files_with_juicy_info"
    FILES_WITH_PASSWORDS = "files_with_passwords"
    SENSITIVE_DIRECTORIES = "sensitive_directories"
    WEB_SERVER_DETECTION = "web_server_detection"
    VULNERABLE_APPS = "vulnerable_apps"
    DATABASES = "databases"
    ADVISORIES = "advisories"
    DEVICES = "devices"


@dataclass
class GoogleDork:
    """A Google Dork query"""
    id: int
    query: str
    category: DorkCategory
    description: str
    author: Optional[str] = None
    date_added: Optional[str] = None
    confidence: float = 0.70
    
    def build_query(self, target: Optional[str] = None) -> str:
        """Build final query with optional target scope"""
        if target:
            return f"site:{target} {self.query}"
        return self.query


class GoogleDorkDatabase:
    """Collection of CTF-relevant Google Dorks"""
    
    def __init__(self):
        self.dorks: List[GoogleDork] = []
        self._load_ctf_dorks()
    
    def _load_ctf_dorks(self):
        """Load CTF-relevant dorks"""
        
        # Files with juicy info
        self.dorks.extend([
            GoogleDork(
                id=1,
                query='filetype:txt inurl:"password"',
                category=DorkCategory.FILES_WITH_PASSWORDS,
                description="Password files",
                confidence=0.85
            ),
            GoogleDork(
                id=2,
                query='filetype:yaml intitle:"definitive record"',
                category=DorkCategory.FILES_WITH_JUICY_INFO,
                description="Definitive records (OT assets)",
                confidence=0.90
            ),
            GoogleDork(
                id=3,
                query='filetype:csv intext:"PLC" OR intext:"SCADA"',
                category=DorkCategory.FILES_WITH_JUICY_INFO,
                description="OT/ICS configuration files",
                confidence=0.85
            ),
            GoogleDork(
                id=4,
                query='filetype:log intext:"error" OR intext:"exception"',
                category=DorkCategory.ERROR_MESSAGES,
                description="Log files with errors",
                confidence=0.75
            ),
            GoogleDork(
                id=5,
                query='filetype:sql intext:"database dump"',
                category=DorkCategory.DATABASES,
                description="Database dumps",
                confidence=0.90
            ),
            GoogleDork(
                id=6,
                query='filetype:pcap OR filetype:cap',
                category=DorkCategory.FILES_WITH_JUICY_INFO,
                description="Packet capture files",
                confidence=0.85
            ),
            GoogleDork(
                id=7,
                query='filetype:json intext:"api_key" OR intext:"secret"',
                category=DorkCategory.FILES_WITH_PASSWORDS,
                description="API keys and secrets",
                confidence=0.88
            ),
            GoogleDork(
                id=8,
                query='filetype:xml intext:"password" OR intext:"credential"',
                category=DorkCategory.FILES_WITH_PASSWORDS,
                description="Config files with credentials",
                confidence=0.85
            ),
            GoogleDork(
                id=9,
                query='intext:"flag{" OR intext:"CTF{"',
                category=DorkCategory.FILES_WITH_JUICY_INFO,
                description="CTF flags in public files",
                confidence=0.95
            ),
            GoogleDork(
                id=10,
                query='filetype:env intext:"DB_PASSWORD" OR intext:"API_KEY"',
                category=DorkCategory.FILES_WITH_PASSWORDS,
                description="Environment files with secrets",
                confidence=0.92
            ),
        ])
        
        # Login portals and pages
        self.dorks.extend([
            GoogleDork(
                id=11,
                query='inurl:login OR intitle:"login page"',
                category=DorkCategory.FOOTHOLDS,
                description="Login pages",
                confidence=0.70
            ),
            GoogleDork(
                id=12,
                query='inurl:admin OR intitle:"admin panel"',
                category=DorkCategory.FOOTHOLDS,
                description="Admin panels",
                confidence=0.75
            ),
            GoogleDork(
                id=13,
                query='inurl:dashboard intitle:"dashboard"',
                category=DorkCategory.FOOTHOLDS,
                description="Dashboard pages",
                confidence=0.72
            ),
        ])
        
        # Exposed directories
        self.dorks.extend([
            GoogleDork(
                id=14,
                query='intitle:"index of" intext:"parent directory"',
                category=DorkCategory.DIRECTORIES,
                description="Directory listings",
                confidence=0.80
            ),
            GoogleDork(
                id=15,
                query='intitle:"index of" intext:"backup"',
                category=DorkCategory.SENSITIVE_DIRECTORIES,
                description="Backup directories",
                confidence=0.85
            ),
            GoogleDork(
                id=16,
                query='intitle:"index of" intext:"log"',
                category=DorkCategory.SENSITIVE_DIRECTORIES,
                description="Log directories",
                confidence=0.78
            ),
        ])
        
        # Error messages
        self.dorks.extend([
            GoogleDork(
                id=17,
                query='intext:"sql syntax near" OR intext:"mysql error"',
                category=DorkCategory.ERROR_MESSAGES,
                description="SQL errors",
                confidence=0.82
            ),
            GoogleDork(
                id=18,
                query='intext:"Warning: include" OR intext:"Warning: require"',
                category=DorkCategory.ERROR_MESSAGES,
                description="PHP include errors",
                confidence=0.80
            ),
            GoogleDork(
                id=19,
                query='intext:"Fatal error" OR intext:"Stack trace"',
                category=DorkCategory.ERROR_MESSAGES,
                description="Application crashes",
                confidence=0.75
            ),
        ])
        
        # Devices and IoT
        self.dorks.extend([
            GoogleDork(
                id=20,
                query='inurl:"view/view.shtml"',
                category=DorkCategory.DEVICES,
                description="Exposed webcams",
                confidence=0.88
            ),
            GoogleDork(
                id=21,
                query='inurl:"top.htm" intext:"Axis"',
                category=DorkCategory.DEVICES,
                description="Axis security cameras",
                confidence=0.90
            ),
            GoogleDork(
                id=22,
                query='intitle:"Device Status" intext:"PLC"',
                category=DorkCategory.DEVICES,
                description="Industrial control devices",
                confidence=0.85
            ),
        ])
        
        # OT/ICS specific
        self.dorks.extend([
            GoogleDork(
                id=23,
                query='intext:"SCADA" OR intext:"HMI" filetype:pdf',
                category=DorkCategory.FILES_WITH_JUICY_INFO,
                description="SCADA/HMI documentation",
                confidence=0.80
            ),
            GoogleDork(
                id=24,
                query='intitle:"Modbus" OR intext:"DNP3" filetype:log',
                category=DorkCategory.FILES_WITH_JUICY_INFO,
                description="Industrial protocol logs",
                confidence=0.82
            ),
            GoogleDork(
                id=25,
                query='filetype:conf intext:"firewall" OR intext:"ACL"',
                category=DorkCategory.FILES_WITH_JUICY_INFO,
                description="Firewall configurations",
                confidence=0.87
            ),
        ])
        
        # Version disclosure
        self.dorks.extend([
            GoogleDork(
                id=26,
                query='inurl:readme.txt OR inurl:changelog.txt',
                category=DorkCategory.WEB_SERVER_DETECTION,
                description="Version information files",
                confidence=0.70
            ),
            GoogleDork(
                id=27,
                query='intitle:"phpinfo()" intext:"PHP Version"',
                category=DorkCategory.WEB_SERVER_DETECTION,
                description="PHP info disclosure",
                confidence=0.92
            ),
        ])
        
        # Git/SVN exposed
        self.dorks.extend([
            GoogleDork(
                id=28,
                query='inurl:"/.git" intitle:"index of"',
                category=DorkCategory.SENSITIVE_DIRECTORIES,
                description="Exposed Git repositories",
                confidence=0.93
            ),
            GoogleDork(
                id=29,
                query='inurl:"/.svn/entries"',
                category=DorkCategory.SENSITIVE_DIRECTORIES,
                description="Exposed SVN repositories",
                confidence=0.90
            ),
        ])
        
        # Cloud storage
        self.dorks.extend([
            GoogleDork(
                id=30,
                query='site:s3.amazonaws.com intext:"backup"',
                category=DorkCategory.FILES_WITH_JUICY_INFO,
                description="AWS S3 backup buckets",
                confidence=0.85
            ),
            GoogleDork(
                id=31,
                query='site:blob.core.windows.net',
                category=DorkCategory.FILES_WITH_JUICY_INFO,
                description="Azure blob storage",
                confidence=0.80
            ),
        ])
    
    def get_by_category(self, category: DorkCategory) -> List[GoogleDork]:
        """Get all dorks in a category"""
        return [d for d in self.dorks if d.category == category]
    
    def get_high_confidence(self, min_confidence: float = 0.85) -> List[GoogleDork]:
        """Get high-confidence dorks"""
        return [d for d in self.dorks if d.confidence >= min_confidence]
    
    def search_dorks(self, keyword: str) -> List[GoogleDork]:
        """Search dorks by keyword"""
        keyword_lower = keyword.lower()
        return [
            d for d in self.dorks
            if keyword_lower in d.description.lower() or keyword_lower in d.query.lower()
        ]
    
    def get_ctf_relevant(self) -> List[GoogleDork]:
        """Get CTF-relevant dorks"""
        ctf_categories = [
            DorkCategory.FILES_WITH_PASSWORDS,
            DorkCategory.FILES_WITH_JUICY_INFO,
            DorkCategory.DATABASES,
            DorkCategory.ERROR_MESSAGES,
            DorkCategory.SENSITIVE_DIRECTORIES
        ]
        return [d for d in self.dorks if d.category in ctf_categories]


class DorkScanner:
    """
    Automated Google Dork scanner
    
    IMPORTANT: Only use with explicit permission!
    """
    
    def __init__(self):
        self.db = GoogleDorkDatabase()
        self.results = []
        self.delay = 2.0  # Rate limiting delay
    
    def generate_queries(self, target: Optional[str] = None) -> List[str]:
        """Generate all dork queries"""
        queries = []
        for dork in self.db.dorks:
            queries.append(dork.build_query(target))
        return queries
    
    def generate_ctf_queries(self, challenge_name: str) -> List[str]:
        """Generate CTF-specific queries"""
        base_dorks = [
            f'intext:"{challenge_name}" filetype:txt',
            f'intext:"{challenge_name}" filetype:yaml',
            f'intext:"{challenge_name}" filetype:csv',
            f'intext:"{challenge_name}" intext:"flag{{"',
            f'site:github.com "{challenge_name}"',
            f'site:pastebin.com "{challenge_name}"',
        ]
        return base_dorks
    
    def get_ethical_guidelines(self) -> Dict[str, List[str]]:
        """Get ethical usage guidelines"""
        return {
            "LEGAL": [
                "✓ Search only systems you own",
                "✓ Obtain explicit written permission",
                "✓ Use for educational purposes only",
                "✓ Report vulnerabilities responsibly",
                "✓ Follow responsible disclosure policies"
            ],
            "ILLEGAL": [
                "✗ Unauthorized access to systems",
                "✗ Exploiting vulnerabilities for gain",
                "✗ Downloading confidential information",
                "✗ Distributing stolen data",
                "✗ Bypassing access controls"
            ],
            "LAWS": [
                "Computer Fraud and Abuse Act (CFAA) - USA",
                "Computer Misuse Act 1990 - UK",
                "Cybercrime Act - Various countries",
                "GDPR - Data protection",
                "Local cybersecurity laws"
            ]
        }
    
    def export_dorks(self, filename: str, format: str = "txt"):
        """Export dorks to file"""
        if format == "txt":
            with open(filename, 'w') as f:
                for dork in self.db.dorks:
                    f.write(f"# {dork.description}\n")
                    f.write(f"{dork.query}\n\n")
        
        elif format == "json":
            import json
            with open(filename, 'w') as f:
                json.dump([{
                    'id': d.id,
                    'query': d.query,
                    'category': d.category.value,
                    'description': d.description,
                    'confidence': d.confidence
                } for d in self.db.dorks], f, indent=2)
        
        elif format == "csv":
            import csv
            with open(filename, 'w', newline='') as f:
                writer = csv.writer(f)
                writer.writerow(['ID', 'Category', 'Query', 'Description', 'Confidence'])
                for d in self.db.dorks:
                    writer.writerow([d.id, d.category.value, d.query, d.description, d.confidence])


# Ethical warning banner
ETHICAL_WARNING = """
╔═══════════════════════════════════════════════════════════════════╗
║                    ⚠️  ETHICAL USAGE WARNING ⚠️                    ║
╠═══════════════════════════════════════════════════════════════════╣
║                                                                   ║
║  Google Dorks are POWERFUL reconnaissance tools                   ║
║                                                                   ║
║  ✓ LEGAL:                                                         ║
║    - Search systems YOU OWN                                       ║
║    - Explicit written permission                                  ║
║    - Educational/research purposes                                ║
║    - Responsible disclosure                                       ║
║                                                                   ║
║  ✗ ILLEGAL:                                                       ║
║    - Unauthorized access                                          ║
║    - Exploiting vulnerabilities                                   ║
║    - Stealing/distributing data                                   ║
║                                                                   ║
║  📜 LAWS: CFAA (USA), Computer Misuse Act (UK), etc.              ║
║                                                                   ║
║  ⚖️  Violations carry SERIOUS legal consequences                  ║
║                                                                   ║
╚═══════════════════════════════════════════════════════════════════╝
"""


if __name__ == "__main__":
    print(ETHICAL_WARNING)
    
    # Example usage
    db = GoogleDorkDatabase()
    
    print(f"\n📊 Loaded {len(db.dorks)} Google Dorks")
    print(f"\n🎯 CTF-Relevant Dorks: {len(db.get_ctf_relevant())}")
    print(f"⭐ High-Confidence Dorks: {len(db.get_high_confidence())}")
    
    print("\n📋 Sample Dorks:")
    for dork in db.get_high_confidence()[:5]:
        print(f"\n  [{dork.id}] {dork.description}")
        print(f"      Query: {dork.query}")
        print(f"      Confidence: {dork.confidence:.0%}")

