#!/usr/bin/env python3
"""
ML-Based Pattern Classifier - Uses machine learning to identify flag patterns
Trains on successful finds and adapts to new flag formats
"""

from typing import List, Dict, Optional, Tuple
from pathlib import Path
import re
import json
import pickle
from dataclasses import dataclass, asdict
import hashlib

from .base import BaseFlagFinder, FlagResult


@dataclass
class FlagFeatures:
    """Feature vector for ML classification"""
    length: int
    alpha_ratio: float
    digit_ratio: float
    special_ratio: float
    entropy: float
    has_braces: bool
    has_prefix: bool
    unique_char_ratio: float
    uppercase_ratio: float
    consecutive_chars: int
    
    def to_vector(self) -> List[float]:
        """Convert to feature vector"""
        return [
            self.length / 100.0,  # Normalize
            self.alpha_ratio,
            self.digit_ratio,
            self.special_ratio,
            self.entropy,
            float(self.has_braces),
            float(self.has_prefix),
            self.unique_char_ratio,
            self.uppercase_ratio,
            self.consecutive_chars / 10.0,
        ]


class MLFlagClassifier(BaseFlagFinder):
    """
    Machine learning-based flag detection
    Learns from successful detections and adapts
    """
    
    def __init__(self, model_path: Optional[Path] = None):
        super().__init__()
        self.priority = 33
        
        self.model_path = model_path or Path("ml_flag_model.pkl")
        self.training_data: List[Tuple[List[float], bool]] = []
        self.patterns_db: Dict[str, int] = {}  # Pattern -> success count
        
        self.load_model()
    
    def load_model(self):
        """Load trained model and patterns"""
        if self.model_path.exists():
            try:
                # SECURITY: Try JSON first (safer), fall back to pickle for compatibility
                import json
                try:
                    with open(self.model_path, 'r') as f:
                        data = json.load(f)
                        self.training_data = data.get('training_data', [])
                        self.patterns_db = data.get('patterns_db', {})
                except (json.JSONDecodeError, UnicodeDecodeError):
                    # Fallback to pickle for backwards compatibility
                    print("[ML Classifier] Loading pickle file (WARNING: insecure)")
                    with open(self.model_path, 'rb') as f:
                        data = pickle.load(f)
                        self.training_data = data.get('training_data', [])
                        self.patterns_db = data.get('patterns_db', {})
            except Exception as e:
                print(f"[ML Classifier] Could not load model: {e}")
    
    def save_model(self):
        """Persist model"""
        try:
            with open(self.model_path, 'wb') as f:
                pickle.dump({
                    'training_data': self.training_data,
                    'patterns_db': self.patterns_db
                }, f)
        except Exception as e:
            print(f"[ML Classifier] Could not save model: {e}")
    
    async def find_flags(self, filepath: Path, content: bytes) -> List[FlagResult]:
        results = []
        
        # Decode content
        texts = []
        for encoding in ['utf-8', 'latin-1', 'ascii']:
            try:
                texts.append(content.decode(encoding, errors='ignore'))
            except:
                continue
        
        if not texts:
            return results
        
        text = max(texts, key=len)
        
        # Extract potential flag candidates using relaxed patterns
        candidates = self._extract_candidates(text)
        
        # Classify each candidate
        for candidate, offset in candidates:
            features = self._extract_features(candidate)
            confidence = self._classify(features)
            
            if confidence > 0.55:
                # Normalize the candidate
                normalized = self._normalize_candidate(candidate)
                
                results.append(FlagResult(
                    flag=normalized,
                    confidence=confidence,
                    finder=self.__class__.__name__,
                    location=f"offset {offset}",
                    context=f"ML classification score: {confidence:.3f}"
                ))
        
        return results
    
    def _extract_candidates(self, text: str) -> List[Tuple[str, int]]:
        """Extract potential flag candidates"""
        candidates = []
        
        # Relaxed patterns
        patterns = [
            r'\b[a-zA-Z]{2,8}[\{\[\(][A-Za-z0-9_\-!@#$%^&*()+=]{6,80}[\}\]\)]',
            r'\b[A-Z]{2,5}[_\-][A-Za-z0-9_\-]{8,}',
            r'\b[0-9a-fA-F]{32,64}\b',  # Hash-like
            r'\b[A-Za-z0-9+/]{20,}={0,2}\b',  # Base64-like
        ]
        
        for pattern in patterns:
            for match in re.finditer(pattern, text):
                candidates.append((match.group(0), match.start()))
        
        return candidates
    
    def _extract_features(self, text: str) -> FlagFeatures:
        """Extract features from candidate"""
        length = len(text)
        
        alpha_count = sum(c.isalpha() for c in text)
        digit_count = sum(c.isdigit() for c in text)
        special_count = sum(not c.isalnum() for c in text)
        
        alpha_ratio = alpha_count / length if length > 0 else 0
        digit_ratio = digit_count / length if length > 0 else 0
        special_ratio = special_count / length if length > 0 else 0
        
        # Calculate entropy
        entropy = self._calculate_entropy(text)
        
        # Structural features
        has_braces = any(c in text for c in '{}[]()') 
        has_prefix = bool(re.match(r'^(flag|ctf|key|pass)', text, re.IGNORECASE))
        
        unique_chars = len(set(text))
        unique_char_ratio = unique_chars / length if length > 0 else 0
        
        uppercase_count = sum(c.isupper() for c in text)
        uppercase_ratio = uppercase_count / alpha_count if alpha_count > 0 else 0
        
        # Find longest consecutive character run
        consecutive = 1
        max_consecutive = 1
        for i in range(1, len(text)):
            if text[i] == text[i-1]:
                consecutive += 1
                max_consecutive = max(max_consecutive, consecutive)
            else:
                consecutive = 1
        
        return FlagFeatures(
            length=length,
            alpha_ratio=alpha_ratio,
            digit_ratio=digit_ratio,
            special_ratio=special_ratio,
            entropy=entropy,
            has_braces=has_braces,
            has_prefix=has_prefix,
            unique_char_ratio=unique_char_ratio,
            uppercase_ratio=uppercase_ratio,
            consecutive_chars=max_consecutive
        )
    
    def _calculate_entropy(self, text: str) -> float:
        """Calculate Shannon entropy"""
        if not text:
            return 0.0
        
        from collections import Counter
        import math
        
        counts = Counter(text)
        length = len(text)
        
        entropy = 0.0
        for count in counts.values():
            p = count / length
            entropy -= p * math.log2(p)
        
        # Normalize to [0, 1]
        max_entropy = math.log2(len(counts)) if len(counts) > 1 else 1
        return entropy / max_entropy if max_entropy > 0 else 0
    
    def _classify(self, features: FlagFeatures) -> float:
        """Classify candidate as flag or not"""
        feature_vector = features.to_vector()
        
        # If we have training data, use simple distance-based classification
        if self.training_data:
            positive_scores = []
            
            for train_vec, is_flag in self.training_data:
                if is_flag:
                    # Calculate Euclidean distance
                    dist = sum((a - b) ** 2 for a, b in zip(feature_vector, train_vec)) ** 0.5
                    # Convert distance to similarity score
                    similarity = max(0, 1.0 - dist)
                    positive_scores.append(similarity)
            
            if positive_scores:
                # Average of top-k similar examples
                k = min(5, len(positive_scores))
                top_k = sorted(positive_scores, reverse=True)[:k]
                ml_score = sum(top_k) / k
            else:
                ml_score = 0.5
        else:
            ml_score = 0.5  # Neutral if no training data
        
        # Rule-based scoring
        rule_score = 0.5
        
        # Positive indicators
        if features.has_prefix:
            rule_score += 0.2
        if features.has_braces:
            rule_score += 0.15
        if 0.3 < features.entropy < 0.9:  # Good entropy
            rule_score += 0.1
        if 20 < features.length < 60:  # Typical flag length
            rule_score += 0.05
        if features.unique_char_ratio > 0.5:  # Good diversity
            rule_score += 0.05
        
        # Negative indicators
        if features.consecutive_chars > 5:  # Too repetitive
            rule_score -= 0.1
        if features.length < 10:  # Too short
            rule_score -= 0.15
        if features.special_ratio > 0.4:  # Too many special chars
            rule_score -= 0.1
        
        # Combine scores
        final_score = (ml_score * 0.6 + rule_score * 0.4)
        return max(0.0, min(1.0, final_score))
    
    def _normalize_candidate(self, candidate: str) -> str:
        """Normalize candidate to standard flag format"""
        # If already in good format, return as-is
        if re.match(r'flag\{.+\}', candidate, re.IGNORECASE):
            return candidate
        
        if re.match(r'CTF\{.+\}', candidate, re.IGNORECASE):
            return candidate
        
        # Try to extract content from brackets
        bracket_match = re.search(r'[\{\[\(]([^\}\]\)]+)[\}\]\)]', candidate)
        if bracket_match:
            content = bracket_match.group(1)
            return f"flag{{{content}}}"
        
        return candidate
    
    def train_positive(self, flag: str):
        """Add positive training example"""
        features = self._extract_features(flag)
        self.training_data.append((features.to_vector(), True))
        
        # Extract pattern
        pattern = self._extract_pattern(flag)
        self.patterns_db[pattern] = self.patterns_db.get(pattern, 0) + 1
        
        # Keep training data manageable
        if len(self.training_data) > 1000:
            self.training_data = self.training_data[-1000:]
        
        self.save_model()
    
    def train_negative(self, text: str):
        """Add negative training example"""
        features = self._extract_features(text)
        self.training_data.append((features.to_vector(), False))
        
        if len(self.training_data) > 1000:
            self.training_data = self.training_data[-1000:]
        
        self.save_model()
    
    def _extract_pattern(self, flag: str) -> str:
        """Extract abstract pattern from flag"""
        pattern = []
        for c in flag:
            if c.isalpha():
                pattern.append('A')
            elif c.isdigit():
                pattern.append('9')
            else:
                pattern.append(c)
        return ''.join(pattern)
    
    def get_learned_patterns(self) -> Dict[str, int]:
        """Get most common learned patterns"""
        return dict(sorted(
            self.patterns_db.items(),
            key=lambda x: x[1],
            reverse=True
        )[:20])


if __name__ == '__main__':
    import asyncio
    
    async def test():
        classifier = MLFlagClassifier()
        
        # Train with examples
        classifier.train_positive("flag{test_flag_123}")
        classifier.train_positive("CTF{another_example}")
        classifier.train_positive("flag{ML_learns_this}")
        
        classifier.train_negative("hello world")
        classifier.train_negative("random text here")
        
        # Test
        test_content = b"""
        Some random text here
        flag{ml_should_find_this}
        More content
        not_a_flag_but_similar{test}
        REAL{actual_flag_content_here}
        """
        
        results = await classifier.find_flags(Path("test.txt"), test_content)
        
        print("ML Classifier Results:")
        for r in results:
            print(f"  ✓ {r.flag} (confidence: {r.confidence:.2f})")
            print(f"    {r.context}")
        
        print("\nLearned patterns:")
        for pattern, count in classifier.get_learned_patterns().items():
            print(f"  {pattern}: {count} times")
    
    asyncio.run(test())

