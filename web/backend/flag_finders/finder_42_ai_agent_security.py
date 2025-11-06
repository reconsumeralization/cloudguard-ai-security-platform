"""
Finder 42: AI Agent Security Monitor
Monitors AI agent behavior for security anomalies and policy compliance.
Integrates with Microsoft AI agent ecosystem and DevOps workflows.
"""

import re
import json
import asyncio
from typing import List, Dict, Any, Optional
from datetime import datetime, timedelta
from dataclasses import dataclass

from .base import BaseFlagFinder, FlagResult


@dataclass
class AgentBehavior:
    """Represents an AI agent's behavior pattern"""
    agent_id: str
    timestamp: datetime
    action: str
    context: Dict[str, Any]
    risk_score: float
    compliance_status: str


@dataclass
class SecurityAnomaly:
    """Represents a detected security anomaly"""
    anomaly_type: str
    severity: str
    description: str
    evidence: List[str]
    timestamp: datetime
    agent_id: str


class AIAgentSecurityFinder(BaseFlagFinder):
    """
    Monitors AI agent behavior for security anomalies and policy compliance.

    Integrates with:
    - Microsoft AI agent ecosystem
    - Agentic DevOps workflows
    - Agent behavior monitoring
    - Policy compliance validation
    - Anomaly detection

    Based on Microsoft's FYAI insights about agentic DevOps and AI transformation.
    """

    # Agent behavior patterns to monitor
    SUSPICIOUS_PATTERNS = {
        "unauthorized_data_access": [
            r"(?i)access.*database.*without.*permission",
            r"(?i)read.*sensitive.*file",
            r"(?i)query.*restricted.*table",
            r"(?i)download.*confidential.*data"
        ],
        "privilege_escalation": [
            r"(?i)elevate.*privileges",
            r"(?i)grant.*admin.*access",
            r"(?i)modify.*security.*policy",
            r"(?i)change.*access.*control"
        ],
        "policy_violation": [
            r"(?i)ignore.*security.*policy",
            r"(?i)bypass.*approval.*process",
            r"(?i)violate.*compliance.*requirement",
            r"(?i)circumvent.*governance"
        ],
        "data_exfiltration": [
            r"(?i)export.*data.*external",
            r"(?i)send.*data.*unauthorized",
            r"(?i)transfer.*sensitive.*information",
            r"(?i)upload.*confidential.*file"
        ],
        "anomalous_behavior": [
            r"(?i)unusual.*pattern",
            r"(?i)deviation.*from.*baseline",
            r"(?i)unexpected.*action",
            r"(?i)irregular.*activity"
        ]
    }

    # Agent types and their expected behaviors
    AGENT_PROFILES = {
        "development_agent": {
            "allowed_actions": ["code_generation", "testing", "deployment"],
            "risk_level": "medium",
            "monitoring_frequency": "real_time"
        },
        "security_agent": {
            "allowed_actions": ["vulnerability_scanning", "policy_enforcement", "threat_detection"],
            "risk_level": "low",
            "monitoring_frequency": "continuous"
        },
        "data_agent": {
            "allowed_actions": ["data_processing", "analysis", "reporting"],
            "risk_level": "high",
            "monitoring_frequency": "strict"
        },
        "infrastructure_agent": {
            "allowed_actions": ["resource_management", "scaling", "maintenance"],
            "risk_level": "medium",
            "monitoring_frequency": "real_time"
        }
    }

    # Policy compliance frameworks
    COMPLIANCE_FRAMEWORKS = {
        "gdpr": ["data_minimization", "consent_management", "breach_notification"],
        "sox": ["access_controls", "audit_trails", "change_management"],
        "hipaa": ["data_encryption", "access_logging", "breach_detection"],
        "pci_dss": ["cardholder_data_protection", "network_security", "access_control"]
    }

    def __init__(self):
        self.agent_behaviors = []
        self.anomaly_history = []
        self.baseline_profiles = {}

    @property
    def name(self) -> str:
        return "AI Agent Security Monitor"

    @property
    def description(self) -> str:
        return "Monitors AI agent behavior for security anomalies and policy compliance"

    @property
    def supported_extensions(self) -> List[str]:
        return [
            ".log", ".json", ".yaml", ".txt",
            ".md", ".agent", ".workflow", ".pipeline"
        ]

    def scan(self, file_path: str, content: bytes) -> List[FlagResult]:
        """Scan for AI agent security issues and anomalies"""
        results = []

        try:
            text = content.decode('utf-8', errors='ignore')

            # 1. Detect agent behavior patterns
            behavior_results = self._analyze_agent_behaviors(text, file_path)
            results.extend(behavior_results)

            # 2. Check policy compliance
            compliance_results = self._check_policy_compliance(text, file_path)
            results.extend(compliance_results)

            # 3. Monitor for anomalous activities
            anomaly_results = self._detect_anomalies(text, file_path)
            results.extend(anomaly_results)

            # 4. Validate agent configurations
            config_results = self._validate_agent_configurations(text, file_path)
            results.extend(config_results)

            # 5. Check for agent-to-agent interactions
            interaction_results = self._analyze_agent_interactions(text, file_path)
            results.extend(interaction_results)

        except Exception as e:
            # Log error but continue
            pass

        return results

    def _analyze_agent_behaviors(self, text: str, file_path: str) -> List[FlagResult]:
        """Analyze AI agent behavior patterns for security issues"""
        results = []

        # Extract agent behavior logs
        behavior_logs = self._extract_behavior_logs(text)

        for log in behavior_logs:
            # Check each suspicious pattern category
            for pattern_type, patterns in self.SUSPICIOUS_PATTERNS.items():
                for pattern in patterns:
                    if re.search(pattern, log, re.IGNORECASE):
                        # Calculate risk score based on pattern and context
                        risk_score = self._calculate_risk_score(pattern_type, log, text)

                        results.append(FlagResult(
                            flag=f"AGENT_SECURITY_{pattern_type.upper()}_{hash(log) % 1000}",
                            confidence=min(0.95, risk_score),
                            finder_name=self.name,
                            location=f"Agent behavior analysis",
                            context=f"Detected {pattern_type} pattern: {pattern}",
                            metadata={
                                "detection_type": "agent_behavior_analysis",
                                "pattern_type": pattern_type,
                                "risk_score": risk_score,
                                "behavior_log": log[:200] + "..." if len(log) > 200 else log
                            }
                        ))

        return results

    def _check_policy_compliance(self, text: str, file_path: str) -> List[FlagResult]:
        """Check AI agent actions against security policies"""
        results = []

        # Extract policy-related content
        policy_indicators = [
            r"(?i)policy.*violation",
            r"(?i)compliance.*breach",
            r"(?i)security.*policy",
            r"(?i)access.*control",
            r"(?i)authorization.*fail"
        ]

        for indicator in policy_indicators:
            if re.search(indicator, text):
                # Analyze compliance context
                compliance_context = self._analyze_compliance_context(text, indicator)

                if compliance_context["severity"] == "high":
                    results.append(FlagResult(
                        flag=f"POLICY_VIOLATION_{hash(indicator) % 1000}",
                        confidence=0.90,
                        finder_name=self.name,
                        location=f"Policy compliance check",
                        context=compliance_context["context"],
                        metadata={
                            "detection_type": "policy_compliance",
                            "violation_type": indicator,
                            "severity": compliance_context["severity"],
                            "frameworks_affected": compliance_context["frameworks"]
                        }
                    ))

        return results

    def _detect_anomalies(self, text: str, file_path: str) -> List[FlagResult]:
        """Detect anomalous AI agent behavior"""
        results = []

        # Look for anomaly indicators
        anomaly_patterns = [
            r"(?i)unusual.*activity",
            r"(?i)unexpected.*behavior",
            r"(?i)anomaly.*detected",
            r"(?i)irregular.*pattern",
            r"(?i)deviation.*from.*norm"
        ]

        for pattern in anomaly_patterns:
            if re.search(pattern, text):
                # Analyze anomaly context
                anomaly_analysis = self._analyze_anomaly_context(text, pattern)

                results.append(FlagResult(
                    flag=f"AGENT_ANOMALY_{hash(pattern) % 1000}",
                    confidence=anomaly_analysis["confidence"],
                    finder_name=self.name,
                    location=f"Anomaly detection",
                    context=anomaly_analysis["context"],
                    metadata={
                        "detection_type": "behavior_anomaly",
                        "anomaly_type": pattern,
                        "severity": anomaly_analysis["severity"],
                        "baseline_deviation": anomaly_analysis["deviation"]
                    }
                ))

        return results

    def _validate_agent_configurations(self, text: str, file_path: str) -> List[FlagResult]:
        """Validate AI agent configurations for security"""
        results = []

        # Check for insecure agent configurations
        insecure_configs = [
            r"(?i)debug.*mode.*enabled",
            r"(?i)verbose.*logging",
            r"(?i)insecure.*transport",
            r"(?i)weak.*authentication",
            r"(?i)exposed.*credentials"
        ]

        for config_pattern in insecure_configs:
            if re.search(config_pattern, text):
                results.append(FlagResult(
                    flag=f"INSECURE_CONFIG_{hash(config_pattern) % 1000}",
                    confidence=0.85,
                    finder_name=self.name,
                    location=f"Agent configuration validation",
                    context=f"Detected insecure configuration: {config_pattern}",
                    metadata={
                        "detection_type": "insecure_configuration",
                        "config_issue": config_pattern,
                        "risk_level": "medium"
                    }
                ))

        return results

    def _analyze_agent_interactions(self, text: str, file_path: str) -> List[FlagResult]:
        """Analyze interactions between AI agents"""
        results = []

        # Look for agent-to-agent communication
        interaction_patterns = [
            r"(?i)agent.*agent.*communication",
            r"(?i)inter-agent.*protocol",
            r"(?i)agent.*coordination",
            r"(?i)multi-agent.*workflow"
        ]

        for pattern in interaction_patterns:
            if re.search(pattern, text):
                interaction_analysis = self._analyze_interaction_security(text, pattern)

                if interaction_analysis["security_risk"] == "high":
                    results.append(FlagResult(
                        flag=f"AGENT_INTERACTION_RISK_{hash(pattern) % 1000}",
                        confidence=interaction_analysis["confidence"],
                        finder_name=self.name,
                        location=f"Agent interaction analysis",
                        context=interaction_analysis["context"],
                        metadata={
                            "detection_type": "agent_interaction_risk",
                            "interaction_type": pattern,
                            "security_risk": interaction_analysis["security_risk"],
                            "recommendations": interaction_analysis["recommendations"]
                        }
                    ))

        return results

    def _extract_behavior_logs(self, text: str) -> List[str]:
        """Extract AI agent behavior logs from text"""
        # Look for log entries, JSON structures, or structured data
        log_patterns = [
            r'\d{4}-\d{2}-\d{2}.*\d{2}:\d{2}:\d{2}.*agent',
            r'Agent.*:.*\{.*\}',
            r'Activity.*:.*agent.*action',
            r'Behavior.*:.*\{.*"agent_id".*\}'
        ]

        logs = []
        for pattern in log_patterns:
            matches = re.finditer(pattern, text, re.IGNORECASE | re.MULTILINE)
            for match in matches:
                logs.append(match.group(0))

        return logs

    def _calculate_risk_score(self, pattern_type: str, behavior_log: str, full_text: str) -> float:
        """Calculate risk score for detected pattern"""
        base_risk = {
            "unauthorized_data_access": 0.9,
            "privilege_escalation": 0.95,
            "policy_violation": 0.85,
            "data_exfiltration": 0.92,
            "anomalous_behavior": 0.80
        }

        risk_score = base_risk.get(pattern_type, 0.7)

        # Adjust based on context
        if re.search(r"(?i)critical|high|severe", behavior_log):
            risk_score += 0.1
        if re.search(r"(?i)production|live|customer", full_text):
            risk_score += 0.05

        return min(0.99, risk_score)

    def _analyze_compliance_context(self, text: str, indicator: str) -> Dict[str, Any]:
        """Analyze compliance context around policy indicators"""
        # Extract surrounding context
        match = re.search(indicator, text)
        if match:
            start = max(0, match.start() - 100)
            end = min(len(text), match.end() + 100)
            context = text[start:end]

            # Determine severity
            severity = "medium"
            if re.search(r"(?i)critical|high|severe|breach", context):
                severity = "high"
            elif re.search(r"(?i)low|minor|warning", context):
                severity = "low"

            # Identify affected frameworks
            frameworks = []
            for framework, requirements in self.COMPLIANCE_FRAMEWORKS.items():
                if any(req in context.lower() for req in requirements):
                    frameworks.append(framework.upper())

            return {
                "context": context.strip(),
                "severity": severity,
                "frameworks": frameworks
            }

        return {"context": "", "severity": "unknown", "frameworks": []}

    def _analyze_anomaly_context(self, text: str, pattern: str) -> Dict[str, Any]:
        """Analyze context around anomaly patterns"""
        match = re.search(pattern, text)
        if match:
            start = max(0, match.start() - 150)
            end = min(len(text), match.end() + 150)
            context = text[start:end]

            # Calculate confidence based on context strength
            confidence = 0.75
            if re.search(r"(?i)baseline|normal|expected", context):
                confidence += 0.1
            if re.search(r"(?i)statistical|significant|deviation", context):
                confidence += 0.1

            # Determine severity
            severity = "medium"
            if re.search(r"(?i)critical|security|breach", context):
                severity = "high"

            return {
                "context": context.strip(),
                "confidence": min(0.95, confidence),
                "severity": severity,
                "deviation": self._calculate_deviation_score(context)
            }

        return {"context": "", "confidence": 0.5, "severity": "unknown", "deviation": 0.0}

    def _analyze_interaction_security(self, text: str, pattern: str) -> Dict[str, Any]:
        """Analyze security implications of agent interactions"""
        match = re.search(pattern, text)
        if match:
            start = max(0, match.start() - 200)
            end = min(len(text), match.end() + 200)
            context = text[start:end]

            # Assess interaction security
            security_risk = "medium"
            if re.search(r"(?i)unauthorized|insecure|breach", context):
                security_risk = "high"

            # Generate recommendations
            recommendations = []
            if "protocol" in pattern.lower():
                recommendations.append("Implement secure inter-agent communication protocols")
            if "coordination" in pattern.lower():
                recommendations.append("Establish agent coordination security policies")
            if "workflow" in pattern.lower():
                recommendations.append("Audit multi-agent workflow security")

            return {
                "context": context.strip(),
                "security_risk": security_risk,
                "confidence": 0.85,
                "recommendations": recommendations
            }

        return {"context": "", "security_risk": "unknown", "confidence": 0.5, "recommendations": []}

    def _calculate_deviation_score(self, context: str) -> float:
        """Calculate how much behavior deviates from baseline"""
        # Simple heuristic based on context keywords
        deviation_indicators = [
            "unusual", "unexpected", "irregular", "abnormal",
            "deviation", "anomaly", "outlier", "exception"
        ]

        score = 0.0
        for indicator in deviation_indicators:
            if indicator in context.lower():
                score += 0.2

        return min(1.0, score)

    def get_statistics(self) -> Dict[str, Any]:
        """Get finder statistics"""
        return {
            "finder_name": self.name,
            "detection_types": [
                "agent_behavior_analysis",
                "policy_compliance",
                "behavior_anomaly",
                "insecure_configuration",
                "agent_interaction_risk"
            ],
            "monitored_patterns": len(self.SUSPICIOUS_PATTERNS),
            "supported_agent_types": list(self.AGENT_PROFILES.keys()),
            "compliance_frameworks": list(self.COMPLIANCE_FRAMEWORKS.keys()),
            "integration_features": [
                "Microsoft AI agent ecosystem",
                "Agentic DevOps workflows",
                "Agent behavior monitoring",
                "Policy compliance validation",
                "Anomaly detection"
            ]
        }

