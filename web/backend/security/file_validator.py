#!/usr/bin/env python3
"""
File Upload Security - Virus Gate and Validation
Validates uploaded files for security threats and compliance
"""

import hashlib
import magic
import os
from pathlib import Path
from typing import Dict, Tuple, List


class FileValidator:
    """Validates uploaded files for security and compliance"""

    def __init__(self):
        # Max file sizes (in bytes)
        self.max_sizes = {
            'yaml': 5 * 1024 * 1024,  # 5MB
            'yml': 5 * 1024 * 1024,
            'json': 5 * 1024 * 1024,
            'csv': 10 * 1024 * 1024,  # 10MB
            'xlsx': 10 * 1024 * 1024,
            'md': 2 * 1024 * 1024,  # 2MB
            'txt': 2 * 1024 * 1024,
            'acl': 2 * 1024 * 1024
        }

        # Allowed MIME types
        self.allowed_mimes = {
            'text/plain',
            'text/yaml',
            'text/x-yaml',
            'application/x-yaml',
            'application/yaml',
            'application/json',
            'text/csv',
            'application/csv',
            'application/vnd.ms-excel',
            'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet',
            'text/markdown',
            'application/octet-stream'  # Generic binary (for ACL files)
        }

        # Forbidden patterns (suspicious content)
        self.forbidden_patterns = [
            b'<script',
            b'javascript:',
            b'<?php',
            b'<%',
            b'eval(',
            b'exec(',
            b'system(',
            b'__import__',
            b'subprocess'
        ]

        # Hash whitelist/blacklist (can be populated from database)
        self.hash_allowlist = set()
        self.hash_blocklist = set()

    def validate(self, filepath: Path, extension: str) -> Tuple[bool, List[str]]:
        """
        Validate a file for security threats

        Returns:
            (is_valid, errors)
        """
        errors = []

        # Check file exists
        if not filepath.exists():
            errors.append("File does not exist")
            return False, errors

        # Check file size
        file_size = filepath.stat().st_size
        max_size = self.max_sizes.get(extension, 1 * 1024 * 1024)  # Default 1MB

        if file_size > max_size:
            errors.append(f"File too large: {file_size} bytes (max {max_size})")
            return False, errors

        if file_size == 0:
            errors.append("File is empty")
            return False, errors

        # Calculate file hash
        file_hash = self._calculate_hash(filepath)

        # Check hash blocklist
        if file_hash in self.hash_blocklist:
            errors.append("File hash is blocked (known malicious file)")
            return False, errors

        # Check MIME type
        try:
            mime_type = magic.from_file(str(filepath), mime=True)
            if mime_type not in self.allowed_mimes:
                errors.append(f"Invalid MIME type: {mime_type}")
                return False, errors
        except Exception as e:
            # python-magic not installed, fallback to basic checks
            pass

        # Check for suspicious content
        suspicious = self._scan_content(filepath)
        if suspicious:
            errors.extend(suspicious)
            return False, errors

        # Check for executable permissions (should not be set)
        if os.access(filepath, os.X_OK):
            errors.append("File has executable permissions (security risk)")
            return False, errors

        return True, []

    def _calculate_hash(self, filepath: Path) -> str:
        """Calculate SHA256 hash of file"""
        sha256 = hashlib.sha256()
        with open(filepath, 'rb') as f:
            for chunk in iter(lambda: f.read(4096), b''):
                sha256.update(chunk)
        return sha256.hexdigest()

    def _scan_content(self, filepath: Path) -> List[str]:
        """Scan file content for suspicious patterns"""
        errors = []

        try:
            with open(filepath, 'rb') as f:
                # Read first 1MB for scanning
                content = f.read(1024 * 1024)

                for pattern in self.forbidden_patterns:
                    if pattern.lower() in content.lower():
                        errors.append(f"Suspicious pattern detected: {pattern.decode('utf-8', errors='ignore')}")

                # Check for excessive binary content (> 10% non-printable)
                if len(content) > 0:
                    binary_count = sum(1 for byte in content if byte < 32 and byte not in [9, 10, 13])
                    binary_ratio = binary_count / len(content)

                    if binary_ratio > 0.1:
                        # Allow for some file types
                        if not str(filepath).endswith(('.xlsx',)):
                            errors.append(f"High binary content ratio: {binary_ratio:.2%}")

        except Exception as e:
            errors.append(f"Content scanning error: {str(e)}")

        return errors

    def add_to_allowlist(self, file_hash: str):
        """Add hash to allowlist"""
        self.hash_allowlist.add(file_hash)

    def add_to_blocklist(self, file_hash: str):
        """Add hash to blocklist"""
        self.hash_blocklist.add(file_hash)

    def is_allowed_hash(self, file_hash: str) -> bool:
        """Check if hash is in allowlist"""
        if not self.hash_allowlist:
            return True  # If allowlist is empty, allow all (except blocklist)
        return file_hash in self.hash_allowlist


class VirusScanner:
    """
    Virus scanner integration
    Supports ClamAV or Windows Defender integration
    """

    def __init__(self):
        self.scanner_available = self._detect_scanner()

    def _detect_scanner(self) -> str:
        """Detect available antivirus scanner"""
        # Check for ClamAV
        if os.system('which clamscan > /dev/null 2>&1') == 0:
            return 'clamav'

        # Check for Windows Defender (Windows only)
        if os.name == 'nt':
            defender_path = r'C:\Program Files\Windows Defender\MpCmdRun.exe'
            if Path(defender_path).exists():
                return 'defender'

        return None

    def scan(self, filepath: Path) -> Tuple[bool, str]:
        """
        Scan file for viruses

        Returns:
            (is_clean, message)
        """
        if not self.scanner_available:
            # No scanner available, log warning but allow
            return True, "No virus scanner available (skipped)"

        if self.scanner_available == 'clamav':
            return self._scan_clamav(filepath)
        elif self.scanner_available == 'defender':
            return self._scan_defender(filepath)

        return True, "Unknown scanner"

    def _scan_clamav(self, filepath: Path) -> Tuple[bool, str]:
        """Scan with ClamAV"""
        import subprocess

        try:
            result = subprocess.run(
                ['clamscan', '--no-summary', str(filepath)],
                capture_output=True,
                text=True,
                timeout=30
            )

            if result.returncode == 0:
                return True, "Clean (ClamAV)"
            else:
                return False, f"Virus detected (ClamAV): {result.stdout}"

        except subprocess.TimeoutExpired:
            return False, "Scan timeout"
        except Exception as e:
            return True, f"Scan error (allowing): {str(e)}"

    def _scan_defender(self, filepath: Path) -> Tuple[bool, str]:
        """Scan with Windows Defender"""
        import subprocess

        try:
            defender_path = r'C:\Program Files\Windows Defender\MpCmdRun.exe'
            result = subprocess.run(
                [defender_path, '-Scan', '-ScanType', '3', '-File', str(filepath)],
                capture_output=True,
                text=True,
                timeout=30
            )

            if result.returncode == 0:
                return True, "Clean (Windows Defender)"
            else:
                return False, f"Threat detected (Windows Defender)"

        except subprocess.TimeoutExpired:
            return False, "Scan timeout"
        except Exception as e:
            return True, f"Scan error (allowing): {str(e)}"


def validate_upload(filepath: Path, extension: str, enable_virus_scan: bool = True) -> Dict:
    """
    Complete upload validation

    Returns:
        {
            'valid': bool,
            'errors': list,
            'warnings': list,
            'file_hash': str,
            'file_size': int
        }
    """
    errors = []
    warnings = []

    # File validation
    validator = FileValidator()
    is_valid, validation_errors = validator.validate(filepath, extension)

    if not is_valid:
        errors.extend(validation_errors)

    # Virus scan
    if enable_virus_scan:
        scanner = VirusScanner()
        is_clean, message = scanner.scan(filepath)

        if not is_clean:
            errors.append(f"Virus scan failed: {message}")
        elif "skipped" in message.lower():
            warnings.append(message)

    # Calculate hash and size
    file_hash = hashlib.sha256(filepath.read_bytes()).hexdigest()
    file_size = filepath.stat().st_size

    return {
        'valid': len(errors) == 0,
        'errors': errors,
        'warnings': warnings,
        'file_hash': file_hash,
        'file_size': file_size
    }


if __name__ == "__main__":
    # Test
    import sys
    if len(sys.argv) > 1:
        test_file = Path(sys.argv[1])
        ext = test_file.suffix.lstrip('.')
        result = validate_upload(test_file, ext)

        print("Validation Result:")
        print(f"  Valid: {result['valid']}")
        print(f"  Hash: {result['file_hash']}")
        print(f"  Size: {result['file_size']} bytes")

        if result['errors']:
            print(f"  Errors: {result['errors']}")
        if result['warnings']:
            print(f"  Warnings: {result['warnings']}")
    else:
        print("Usage: python file_validator.py <file_path>")
