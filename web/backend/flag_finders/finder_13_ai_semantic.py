#!/usr/bin/env python3
"""
AI-Powered Semantic Flag Finder
Uses GPT/Claude to understand context and find flags semantically
"""

import re
import os
from pathlib import Path
from typing import List
from .base import BaseFlagFinder, FlagResult

# Optional AI imports
try:
    import openai
    OPENAI_AVAILABLE = True
except ImportError:
    OPENAI_AVAILABLE = False


class AISemanticFlagFinder(BaseFlagFinder):
    """Use AI to semantically understand and find flags"""
    
    def __init__(self):
        super().__init__()
        self.priority = 13
        self.api_key = os.getenv('OPENAI_API_KEY')
        self.enabled = OPENAI_AVAILABLE and bool(self.api_key)
        
        if not self.enabled:
            print("⚠️  AI Semantic finder disabled (no OpenAI API key)")
    
    async def find_flags(self, filepath: Path, content: bytes) -> List[FlagResult]:
        """Use AI to find flags semantically"""
        if not self.enabled:
            return []
        
        results = []
        
        try:
            text = content.decode('utf-8', errors='ignore')
            
            # Limit text size for API (first 4000 chars)
            if len(text) > 4000:
                text = text[:4000]
            
            # Create prompt for AI
            prompt = f"""Analyze this CTF submission and find ALL flags or secrets. 
Flags typically look like: flag{{xxx}}, CTF{{xxx}}, or might be hashes/secrets.

Content:
{text}

List each flag found with:
1. The exact flag value
2. Confidence (0.0-1.0)
3. Why you think it's a flag

Format as: FLAG:confidence:reason"""
            
            # Call OpenAI API (simplified - real impl would use async)
            try:
                client = openai.OpenAI(api_key=self.api_key)
                response = client.chat.completions.create(
                    model="gpt-3.5-turbo",
                    messages=[{"role": "user", "content": prompt}],
                    max_tokens=500,
                    temperature=0.1
                )
                
                ai_response = response.choices[0].message.content
                
                # Parse AI response
                for line in ai_response.split('\n'):
                    if line.strip().startswith('FLAG:') or ':' in line:
                        parts = line.split(':', 3)
                        if len(parts) >= 3:
                            try:
                                flag_value = parts[0].replace('FLAG:', '').strip()
                                confidence = float(parts[1].strip())
                                reason = parts[2].strip() if len(parts) > 2 else "AI detected"
                                
                                if flag_value and len(flag_value) >= 5:
                                    results.append(self.create_result(
                                        flag=flag_value,
                                        confidence=min(0.95, confidence),
                                        location=f"{filepath.name}",
                                        context=reason,
                                        ai_reasoning=reason,
                                        source='ai_semantic'
                                    ))
                            except ValueError:
                                continue
            
            except Exception as e:
                print(f"OpenAI API error: {e}")
        
        except Exception as e:
            print(f"AI semantic finder error: {e}")
        
        return results

