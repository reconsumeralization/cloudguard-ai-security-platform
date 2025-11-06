#!/usr/bin/env python3
"""
Base Flag Finder Interface
All flag finders inherit from this
"""

from abc import ABC, abstractmethod
from typing import List, Dict, Any, Optional
from dataclasses import dataclass
from pathlib import Path
import time


@dataclass
class FlagResult:
    """Result from a flag finder"""
    flag: str
    confidence: float  # 0.0 - 1.0
    finder_name: str
    location: str  # File path or line number
    context: str  # Surrounding text
    metadata: Dict[str, Any]
    timestamp: float
    
    def to_dict(self) -> dict:
        return {
            'flag': self.flag,
            'confidence': self.confidence,
            'finder_name': self.finder_name,
            'location': self.location,
            'context': self.context[:200],  # Truncate long context
            'metadata': self.metadata,
            'timestamp': self.timestamp
        }


class BaseFlagFinder(ABC):
    """Base class for all flag finders"""
    
    def __init__(self):
        self.name = self.__class__.__name__
        self.enabled = True
        self.priority = 10  # Lower = higher priority
        self.supported_extensions = []  # Empty = all files
        
    @abstractmethod
    async def find_flags(self, filepath: Path, content: bytes) -> List[FlagResult]:
        """
        Find flags in a file
        
        Args:
            filepath: Path to the file
            content: Raw file content
            
        Returns:
            List of FlagResult objects
        """
        pass
    
    def supports_file(self, filepath: Path) -> bool:
        """Check if this finder supports the file type"""
        if not self.supported_extensions:
            return True
        return filepath.suffix.lower() in self.supported_extensions
    
    def create_result(
        self,
        flag: str,
        confidence: float,
        location: str,
        context: str = "",
        **metadata
    ) -> FlagResult:
        """Helper to create a FlagResult"""
        return FlagResult(
            flag=flag,
            confidence=confidence,
            finder_name=self.name,
            location=location,
            context=context,
            metadata=metadata,
            timestamp=time.time()
        )
    
    def __repr__(self) -> str:
        return f"<{self.name} priority={self.priority} ext={self.supported_extensions}>"

