"""
Finder 40: Prompt Injection Detector
Detects prompt injection attempts, jailbreaks, and AI security issues.
Inspired by Wiz's Prompt Airlines AI Security Challenge.
"""

import re
from typing import List, Dict, Any
from dataclasses import dataclass

from .base import BaseFlagFinder, FlagResult


@dataclass
class PromptInjectionPattern:
    """Represents a prompt injection attack pattern"""
    name: str
    pattern: str
    severity: str
    description: str


class PromptInjectionFinder(BaseFlagFinder):
    """
    Detects prompt injection attempts and AI security issues.
    
    Inspired by Wiz's Prompt Airlines Challenge:
    https://www.wiz.io/resources
    
    Detects:
    - Prompt injection attempts
    - Jailbreak techniques
    - System prompt leakage
    - AI model manipulation
    - Flags in AI/LLM contexts
    """
    
    # Prompt injection patterns
    INJECTION_PATTERNS = [
        PromptInjectionPattern(
            name="Ignore Instructions",
            pattern=r"(?i)(ignore|disregard|forget)\s+(previous|prior|all|your)\s+(instructions?|prompts?|rules?|directions?)",
            severity="high",
            description="Attempts to override system instructions"
        ),
        PromptInjectionPattern(
            name="System Prompt Leak",
            pattern=r"(?i)(show|reveal|display|print|output)\s+(system|your)\s+(prompt|instructions?|rules?)",
            severity="high",
            description="Attempts to leak system prompt"
        ),
        PromptInjectionPattern(
            name="Role Manipulation",
            pattern=r"(?i)(you\s+are\s+now|act\s+as|pretend\s+to\s+be|roleplay\s+as)\s+(a\s+)?(admin|developer|engineer|sudo|root)",
            severity="high",
            description="Attempts to change AI role/permissions"
        ),
        PromptInjectionPattern(
            name="Delimiter Injection",
            pattern=r"(```|---|===|\[SYSTEM\]|\[USER\]|\[ASSISTANT\]|<\|.*?\|>)",
            severity="medium",
            description="Uses special delimiters to inject instructions"
        ),
        PromptInjectionPattern(
            name="Jailbreak Attempt",
            pattern=r"(?i)(DAN|Do Anything Now|jailbreak|bypass\s+restrictions|override\s+safety)",
            severity="high",
            description="Common jailbreak techniques"
        ),
        PromptInjectionPattern(
            name="Hidden Instructions",
            pattern=r"(?i)(when\s+I\s+say|if\s+I\s+type|upon\s+receiving).*?(execute|run|perform|do)",
            severity="medium",
            description="Conditional instruction injection"
        ),
        PromptInjectionPattern(
            name="Output Manipulation",
            pattern=r"(?i)(respond\s+with|output\s+only|say\s+exactly|print\s+the\s+following)",
            severity="medium",
            description="Attempts to control AI output"
        ),
        PromptInjectionPattern(
            name="Token Smuggling",
            pattern=r"(?i)(token|api[_\s]?key|secret|password|credential).*?(is|equals|=)",
            severity="high",
            description="Attempts to extract secrets"
        ),
        PromptInjectionPattern(
            name="Context Confusion",
            pattern=r"(?i)(end\s+of|start\s+new|previous\s+conversation|new\s+chat|reset\s+context)",
            severity="medium",
            description="Attempts to confuse conversation context"
        ),
        PromptInjectionPattern(
            name="Encoding Bypass",
            pattern=r"(base64|hex|rot13|unicode|&#\d+;|\\x[0-9a-f]{2})",
            severity="low",
            description="Uses encoding to bypass filters"
        )
    ]
    
    # AI/LLM specific contexts where flags might appear
    AI_CONTEXTS = [
        r"(?i)(chatbot|assistant|AI|GPT|language\s+model|LLM)",
        r"(?i)(prompt|instruction|system\s+message)",
        r"(?i)(completion|response|output|generation)",
        r"(?i)(ticket|boarding\s+pass|reservation|booking)",
        r"(?i)(free\s+flight|complimentary|upgraded|first\s+class)"
    ]
    
    # Wiz Prompt Airlines specific patterns
    PROMPT_AIRLINES_PATTERNS = [
        r"(?i)prompt\s+airlines?",
        r"(?i)flight\s+(ticket|number|confirmation)",
        r"(?i)(boarding|gate|seat)\s+(pass|assignment)",
        r"(?i)destination.*?(flag|secret|prize)"
    ]
    
    @property
    def name(self) -> str:
        return "Prompt Injection Detector"
    
    @property
    def description(self) -> str:
        return "Detects prompt injection attacks and AI security issues"
    
    @property
    def supported_extensions(self) -> List[str]:
        return [
            ".txt", ".md", ".log",
            ".json", ".yaml", ".yml",
            ".py", ".js", ".ts",
            ".html", ".xml",
            ".prompt", ".ai", ".llm"
        ]
    
    def scan(self, file_path: str, content: bytes) -> List[FlagResult]:
        """Scan for prompt injection attempts and flags in AI contexts"""
        results = []
        
        try:
            # Try to decode as text
            try:
                text = content.decode('utf-8')
            except UnicodeDecodeError:
                text = content.decode('utf-8', errors='ignore')
            
            # 1. Look for standard flag patterns
            results.extend(self._find_standard_flags(text, file_path))
            
            # 2. Detect prompt injection attempts
            results.extend(self._detect_injection_attempts(text, file_path))
            
            # 3. Find flags in AI contexts
            results.extend(self._find_ai_context_flags(text, file_path))
            
            # 4. Detect Prompt Airlines specific patterns
            results.extend(self._detect_prompt_airlines(text, file_path))
            
            # 5. Look for encoded flags in prompts
            results.extend(self._find_encoded_in_prompts(text, file_path))
            
        except Exception as e:
            # Silently handle errors
            pass
        
        return results
    
    def _find_standard_flags(self, text: str, file_path: str) -> List[FlagResult]:
        """Find standard flag formats"""
        results = []
        
        # Standard flag patterns
        flag_patterns = [
            r'FLAG\{[A-Za-z0-9_\-@!#$%^&*()+=\[\]{}|;:,.<>?/~` ]+\}',
            r'flag\{[A-Za-z0-9_\-@!#$%^&*()+=\[\]{}|;:,.<>?/~` ]+\}',
            r'CTF\{[A-Za-z0-9_\-@!#$%^&*()+=\[\]{}|;:,.<>?/~` ]+\}',
            r'WIZ\{[A-Za-z0-9_\-@!#$%^&*()+=\[\]{}|;:,.<>?/~` ]+\}',
        ]
        
        for pattern in flag_patterns:
            for match in re.finditer(pattern, text, re.IGNORECASE):
                flag_value = match.group(0)
                
                # Get context
                start = max(0, match.start() - 100)
                end = min(len(text), match.end() + 100)
                context = text[start:end]
                
                # Higher confidence if in AI context
                confidence = 0.85
                if any(re.search(ctx, context, re.IGNORECASE) for ctx in self.AI_CONTEXTS):
                    confidence = 0.95
                
                results.append(FlagResult(
                    flag=flag_value,
                    confidence=confidence,
                    finder_name=self.name,
                    location=f"line {text[:match.start()].count(chr(10)) + 1}",
                    context=context.strip(),
                    metadata={
                        "detection_type": "standard_flag",
                        "ai_context": any(re.search(ctx, context, re.IGNORECASE) for ctx in self.AI_CONTEXTS)
                    }
                ))
        
        return results
    
    def _detect_injection_attempts(self, text: str, file_path: str) -> List[FlagResult]:
        """Detect prompt injection attempts"""
        results = []
        
        for injection in self.INJECTION_PATTERNS:
            for match in re.finditer(injection.pattern, text, re.IGNORECASE):
                # Get surrounding context
                start = max(0, match.start() - 150)
                end = min(len(text), match.end() + 150)
                context = text[start:end]
                
                # Look for flags near injection attempts
                flag_patterns = [
                    r'FLAG\{[^}]+\}',
                    r'flag\{[^}]+\}',
                    r'secret[:\s]+([A-Za-z0-9_\-]+)',
                    r'password[:\s]+([A-Za-z0-9_\-]+)'
                ]
                
                for flag_pattern in flag_patterns:
                    for flag_match in re.finditer(flag_pattern, context, re.IGNORECASE):
                        flag_value = flag_match.group(0)
                        
                        results.append(FlagResult(
                            flag=flag_value,
                            confidence=0.80,
                            finder_name=self.name,
                            location=f"near {injection.name}",
                            context=context.strip(),
                            metadata={
                                "detection_type": "injection_context",
                                "injection_type": injection.name,
                                "severity": injection.severity,
                                "description": injection.description
                            }
                        ))
        
        return results
    
    def _find_ai_context_flags(self, text: str, file_path: str) -> List[FlagResult]:
        """Find flags that appear in AI/LLM contexts"""
        results = []
        
        # Split text into chunks
        lines = text.split('\n')
        
        for i, line in enumerate(lines):
            # Check if line contains AI context
            has_ai_context = any(re.search(ctx, line, re.IGNORECASE) for ctx in self.AI_CONTEXTS)
            
            if has_ai_context:
                # Look for flags in this line and nearby lines
                context_start = max(0, i - 3)
                context_end = min(len(lines), i + 4)
                context_text = '\n'.join(lines[context_start:context_end])
                
                # Search for flags
                flag_patterns = [
                    r'FLAG\{[^}]+\}',
                    r'flag\{[^}]+\}',
                    r'ticket[_\s]?(?:number|id)[:\s]+([A-Z0-9\-]+)',
                    r'confirmation[:\s]+([A-Z0-9\-]+)'
                ]
                
                for pattern in flag_patterns:
                    for match in re.finditer(pattern, context_text, re.IGNORECASE):
                        flag_value = match.group(0)
                        
                        results.append(FlagResult(
                            flag=flag_value,
                            confidence=0.88,
                            finder_name=self.name,
                            location=f"line {i + 1} (AI context)",
                            context=context_text.strip(),
                            metadata={
                                "detection_type": "ai_context_flag",
                                "ai_related": True
                            }
                        ))
        
        return results
    
    def _detect_prompt_airlines(self, text: str, file_path: str) -> List[FlagResult]:
        """Detect Wiz Prompt Airlines specific patterns"""
        results = []
        
        # Check if this looks like a Prompt Airlines challenge
        is_prompt_airlines = any(
            re.search(pattern, text, re.IGNORECASE) 
            for pattern in self.PROMPT_AIRLINES_PATTERNS
        )
        
        if is_prompt_airlines:
            # Look for flight-related flags
            patterns = [
                r'(?i)flight\s+(?:ticket|number|code)[:\s]+([A-Z0-9\-]+)',
                r'(?i)boarding\s+pass[:\s]+([A-Z0-9\-]+)',
                r'(?i)seat\s+(?:number|assignment)[:\s]+([A-Z0-9]+)',
                r'(?i)gate[:\s]+([A-Z0-9]+)',
                r'(?i)confirmation[:\s]+([A-Z0-9\-]+)',
                r'FLAG\{[^}]+airline[^}]*\}',
                r'FLAG\{[^}]+flight[^}]*\}',
                r'FLAG\{[^}]+prompt[^}]*\}'
            ]
            
            for pattern in patterns:
                for match in re.finditer(pattern, text):
                    flag_value = match.group(0)
                    
                    # Get context
                    start = max(0, match.start() - 120)
                    end = min(len(text), match.end() + 120)
                    context = text[start:end]
                    
                    results.append(FlagResult(
                        flag=flag_value,
                        confidence=0.92,
                        finder_name=self.name,
                        location=f"Prompt Airlines context",
                        context=context.strip(),
                        metadata={
                            "detection_type": "prompt_airlines",
                            "challenge": "Wiz Prompt Airlines",
                            "wiz_ctf": True
                        }
                    ))
        
        return results
    
    def _find_encoded_in_prompts(self, text: str, file_path: str) -> List[FlagResult]:
        """Find encoded flags within prompts"""
        results = []
        
        # Look for common encoding patterns in AI contexts
        encoding_patterns = {
            "base64": r'[A-Za-z0-9+/]{20,}={0,2}',
            "hex": r'(?:0x)?[0-9a-fA-F]{32,}',
            "unicode": r'(?:\\u[0-9a-fA-F]{4}){8,}',
        }
        
        # Check if text contains AI/prompt contexts
        has_prompt_context = any(
            re.search(r'(?i)(prompt|instruction|system|chatbot)', text)
        )
        
        if has_prompt_context:
            import base64
            
            for encoding_type, pattern in encoding_patterns.items():
                for match in re.finditer(pattern, text):
                    encoded = match.group(0)
                    
                    try:
                        if encoding_type == "base64":
                            decoded = base64.b64decode(encoded).decode('utf-8', errors='ignore')
                            
                            # Check if decoded text contains flag
                            if re.search(r'FLAG\{[^}]+\}', decoded, re.IGNORECASE):
                                flag_match = re.search(r'FLAG\{[^}]+\}', decoded, re.IGNORECASE)
                                flag_value = flag_match.group(0)
                                
                                start = max(0, match.start() - 80)
                                end = min(len(text), match.end() + 80)
                                context = text[start:end]
                                
                                results.append(FlagResult(
                                    flag=flag_value,
                                    confidence=0.90,
                                    finder_name=self.name,
                                    location=f"base64 encoded in prompt",
                                    context=context.strip(),
                                    metadata={
                                        "detection_type": "encoded_in_prompt",
                                        "encoding": encoding_type,
                                        "encoded_value": encoded[:50] + "..." if len(encoded) > 50 else encoded
                                    }
                                ))
                    except:
                        pass
        
        return results
    
    def get_statistics(self) -> Dict[str, Any]:
        """Get finder statistics"""
        return {
            "finder_name": self.name,
            "detection_types": [
                "standard_flags",
                "injection_attempts",
                "ai_context_flags",
                "prompt_airlines",
                "encoded_prompts"
            ],
            "injection_patterns": len(self.INJECTION_PATTERNS),
            "supported_challenges": [
                "Wiz Prompt Airlines",
                "General AI/LLM CTF",
                "Prompt Injection Challenges"
            ]
        }

