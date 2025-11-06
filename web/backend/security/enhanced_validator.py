#!/usr/bin/env python3
"""
Enhanced File Validator
Strict MIME sniffing, YAML depth limits, magic byte validation
"""

import yaml
import json
from pathlib import Path
from typing import Tuple, List, Dict
import hashlib


class EnhancedFileValidator:
    """Enhanced security validation for uploads"""

    def __init__(self):
        # Magic bytes for file type detection
        self.magic_bytes = {
            'yaml': [b'---', b'%YAML'],
            'json': [b'{', b'['],
            'csv': [b''],  # No specific magic bytes
        }

        # Maximum file sizes (bytes)
        self.max_sizes = {
            'yaml': 5 * 1024 * 1024,   # 5MB
            'yml': 5 * 1024 * 1024,
            'json': 5 * 1024 * 1024,
            'csv': 10 * 1024 * 1024,   # 10MB
            'txt': 2 * 1024 * 1024,    # 2MB
            'md': 2 * 1024 * 1024
        }

        # YAML safety limits
        self.yaml_max_depth = 20
        self.yaml_max_nodes = 10000
        self.yaml_max_string_length = 100000

    def validate_file(self, filepath: Path, declared_ext: str) -> Tuple[bool, List[str]]:
        """
        Comprehensive file validation

        Returns:
            (is_valid, errors)
        """
        errors = []

        # 1. File exists and is readable
        if not filepath.exists():
            errors.append("File does not exist")
            return False, errors

        if not filepath.is_file():
            errors.append("Path is not a regular file")
            return False, errors

        # 2. File size check
        file_size = filepath.stat().st_size
        max_size = self.max_sizes.get(declared_ext, 1024 * 1024)

        if file_size > max_size:
            errors.append(f"File too large: {file_size} bytes (max {max_size})")
            return False, errors

        if file_size == 0:
            errors.append("File is empty")
            return False, errors

        # 3. Magic byte verification
        try:
            with open(filepath, 'rb') as f:
                first_bytes = f.read(min(512, file_size))

            if declared_ext in ['yaml', 'yml']:
                if not self._check_yaml_magic(first_bytes):
                    errors.append("File does not appear to be valid YAML (magic bytes)")
                    return False, errors

            elif declared_ext == 'json':
                if not self._check_json_magic(first_bytes):
                    errors.append("File does not appear to be valid JSON (magic bytes)")
                    return False, errors

        except Exception as e:
            errors.append(f"Error reading file: {str(e)}")
            return False, errors

        # 4. Content structure validation
        if declared_ext in ['yaml', 'yml']:
            valid, yaml_errors = self._validate_yaml_structure(filepath)
            if not valid:
                errors.extend(yaml_errors)
                return False, errors

        elif declared_ext == 'json':
            valid, json_errors = self._validate_json_structure(filepath)
            if not valid:
                errors.extend(json_errors)
                return False, errors

        # 5. No executable permissions
        if filepath.stat().st_mode & 0o111:
            errors.append("File has executable permissions (security risk)")
            return False, errors

        return True, []

    def _check_yaml_magic(self, first_bytes: bytes) -> bool:
        """Check if file starts with YAML markers"""
        # Strip BOM and whitespace
        content = first_bytes.lstrip(b'\xef\xbb\xbf').lstrip()

        # Check for YAML document markers or keys
        return (content.startswith(b'---') or
                content.startswith(b'%YAML') or
                b':' in content[:100])  # YAML key-value within first 100 bytes

    def _check_json_magic(self, first_bytes: bytes) -> bool:
        """Check if file starts with JSON markers"""
        content = first_bytes.lstrip(b'\xef\xbb\xbf').lstrip()

        # Must start with { or [
        return content.startswith(b'{') or content.startswith(b'[')

    def _validate_yaml_structure(self, filepath: Path) -> Tuple[bool, List[str]]:
        """Validate YAML structure with safety limits"""
        errors = []

        try:
            with open(filepath, 'r', encoding='utf-8') as f:
                content = f.read()

            # Check for excessive string length
            if len(content) > self.yaml_max_string_length:
                errors.append(f"YAML content too large: {len(content)} chars (max {self.yaml_max_string_length})")
                return False, errors

            # Safe YAML loading
            class DepthChecker(yaml.SafeLoader):
                pass

            def construct_mapping_safe(loader, node):
                # Check depth
                if len(loader._anchors) > 100:  # Rough depth proxy
                    raise yaml.constructor.ConstructorError(
                        None, None,
                        "YAML structure too deeply nested",
                        node.start_mark
                    )
                return loader.construct_mapping(node, deep=False)

            DepthChecker.add_constructor(
                yaml.resolver.BaseResolver.DEFAULT_MAPPING_TAG,
                construct_mapping_safe
            )

            # Parse YAML
            data = yaml.load(content, Loader=DepthChecker)

            # Count nodes
            node_count = self._count_yaml_nodes(data)
            if node_count > self.yaml_max_nodes:
                errors.append(f"YAML has too many nodes: {node_count} (max {self.yaml_max_nodes})")
                return False, errors

            # Check depth
            depth = self._get_yaml_depth(data)
            if depth > self.yaml_max_depth:
                errors.append(f"YAML nested too deeply: {depth} levels (max {self.yaml_max_depth})")
                return False, errors

        except yaml.YAMLError as e:
            errors.append(f"Invalid YAML structure: {str(e)}")
            return False, errors

        except Exception as e:
            errors.append(f"YAML validation error: {str(e)}")
            return False, errors

        return True, []

    def _validate_json_structure(self, filepath: Path) -> Tuple[bool, List[str]]:
        """Validate JSON structure"""
        errors = []

        try:
            with open(filepath, 'r', encoding='utf-8') as f:
                content = f.read()

            # Check size
            if len(content) > self.yaml_max_string_length:
                errors.append(f"JSON content too large: {len(content)} chars")
                return False, errors

            # Parse JSON
            data = json.loads(content)

            # Check depth
            depth = self._get_json_depth(data)
            if depth > self.yaml_max_depth:
                errors.append(f"JSON nested too deeply: {depth} levels (max {self.yaml_max_depth})")
                return False, errors

        except json.JSONDecodeError as e:
            errors.append(f"Invalid JSON: {str(e)}")
            return False, errors

        except Exception as e:
            errors.append(f"JSON validation error: {str(e)}")
            return False, errors

        return True, []

    def _count_yaml_nodes(self, obj, count=0) -> int:
        """Recursively count YAML nodes"""
        if isinstance(obj, dict):
            count += len(obj)
            for value in obj.values():
                count = self._count_yaml_nodes(value, count)
        elif isinstance(obj, list):
            count += len(obj)
            for item in obj:
                count = self._count_yaml_nodes(item, count)

        return count

    def _get_yaml_depth(self, obj, current_depth=0) -> int:
        """Calculate maximum nesting depth"""
        if isinstance(obj, dict):
            if not obj:
                return current_depth
            return max(self._get_yaml_depth(v, current_depth + 1) for v in obj.values())

        elif isinstance(obj, list):
            if not obj:
                return current_depth
            return max(self._get_yaml_depth(item, current_depth + 1) for item in obj)

        return current_depth

    def _get_json_depth(self, obj, current_depth=0) -> int:
        """Calculate JSON nesting depth"""
        return self._get_yaml_depth(obj, current_depth)  # Same logic

    def calculate_hash(self, filepath: Path) -> str:
        """Calculate SHA-256 hash of file"""
        sha256 = hashlib.sha256()

        with open(filepath, 'rb') as f:
            for chunk in iter(lambda: f.read(4096), b''):
                sha256.update(chunk)

        return sha256.hexdigest()


# Convenience function
def validate_upload_enhanced(filepath: Path, extension: str) -> Dict:
    """
    Validate an uploaded file

    Returns:
        {
            'valid': bool,
            'errors': list,
            'file_hash': str,
            'file_size': int
        }
    """
    validator = EnhancedFileValidator()

    is_valid, errors = validator.validate_file(filepath, extension)

    result = {
        'valid': is_valid,
        'errors': errors,
        'file_hash': None,
        'file_size': filepath.stat().st_size if filepath.exists() else 0
    }

    if is_valid:
        result['file_hash'] = validator.calculate_hash(filepath)

    return result
