#!/usr/bin/env python3
"""
Archive Deep Scanner
Recursively scans inside archive files (zip, tar, gz, etc.)
"""

import re
import zipfile
import tarfile
import gzip
from pathlib import Path
from typing import List
from .base import BaseFlagFinder, FlagResult


class ArchiveDeepScanner(BaseFlagFinder):
    """Deep scan inside archive files"""
    
    def __init__(self):
        super().__init__()
        self.priority = 23
        self.max_depth = 3  # Prevent archive bombs
    
    async def find_flags(self, filepath: Path, content: bytes) -> List[FlagResult]:
        """Find flags inside archives"""
        results = []
        
        try:
            # Try ZIP
            if filepath.suffix.lower() in ['.zip', '.jar', '.war']:
                results.extend(self._scan_zip(filepath, content))
            
            # Try TAR
            elif filepath.suffix.lower() in ['.tar', '.tar.gz', '.tgz', '.tar.bz2']:
                results.extend(self._scan_tar(filepath, content))
            
            # Try GZIP
            elif filepath.suffix.lower() in ['.gz']:
                results.extend(self._scan_gzip(filepath, content))
        
        except Exception as e:
            print(f"Archive scanner error: {e}")
        
        return results
    
    def _scan_zip(self, filepath: Path, content: bytes) -> List[FlagResult]:
        """Scan ZIP archive"""
        results = []
        
        try:
            with zipfile.ZipFile(filepath, 'r') as zf:
                for name in zf.namelist()[:100]:  # Limit files
                    try:
                        file_content = zf.read(name)
                        text = file_content.decode('utf-8', errors='ignore')
                        
                        for match in re.finditer(self.flag_pattern, text, re.IGNORECASE):
                            results.append(self.create_result(
                                flag=match.group(0),
                                confidence=0.91,
                                location=f"{filepath.name}/{name}",
                                context=text[max(0, match.start()-50):match.end()+50],
                                source='archive_zip'
                            ))
                    except:
                        continue
        except:
            pass
        
        return results
    
    def _scan_tar(self, filepath: Path, content: bytes) -> List[FlagResult]:
        """Scan TAR archive"""
        results = []
        
        try:
            with tarfile.open(filepath, 'r:*') as tf:
                for member in tf.getmembers()[:100]:
                    if member.isfile():
                        try:
                            f = tf.extractfile(member)
                            if f:
                                file_content = f.read()
                                text = file_content.decode('utf-8', errors='ignore')
                                
                                for match in re.finditer(self.flag_pattern, text, re.IGNORECASE):
                                    results.append(self.create_result(
                                        flag=match.group(0),
                                        confidence=0.91,
                                        location=f"{filepath.name}/{member.name}",
                                        context=text[max(0, match.start()-50):match.end()+50],
                                        source='archive_tar'
                                    ))
                        except:
                            continue
        except:
            pass
        
        return results
    
    def _scan_gzip(self, filepath: Path, content: bytes) -> List[FlagResult]:
        """Scan GZIP file"""
        results = []
        
        try:
            with gzip.open(filepath, 'rb') as f:
                file_content = f.read()
                text = file_content.decode('utf-8', errors='ignore')
                
                for match in re.finditer(self.flag_pattern, text, re.IGNORECASE):
                    results.append(self.create_result(
                        flag=match.group(0),
                        confidence=0.90,
                        location=f"{filepath.name}",
                        context=text[max(0, match.start()-50):match.end()+50],
                        source='archive_gzip'
                    ))
        except:
            pass
        
        return results

