#!/usr/bin/env python3
"""
Data Models for OT-DefRec CTF
Clean SQLAlchemy models (ready for SQLite → PostgreSQL migration)
"""

from dataclasses import dataclass
from datetime import datetime
from typing import Optional, List, Dict
import json


@dataclass
class Team:
    """Team model"""
    id: int
    name: str
    email: Optional[str]
    password_hash: str
    role: str = 'player'  # 'admin', 'judge', 'player'
    created_at: datetime = None
    
    def to_dict(self) -> dict:
        return {
            'id': self.id,
            'name': self.name,
            'email': self.email,
            'role': self.role,
            'created_at': self.created_at.isoformat() if self.created_at else None
        }


@dataclass
class Submission:
    """Submission model"""
    id: int
    team_id: int
    challenge: str
    filename: str
    file_hash: str
    score: int
    max_score: int
    details: dict
    submitted_at: datetime
    graded: bool = True
    manual_score: Optional[int] = None
    judge_notes: Optional[str] = None
    needs_review: bool = False
    grading_job_id: Optional[str] = None  # For async grading
    
    def to_dict(self) -> dict:
        return {
            'id': self.id,
            'team_id': self.team_id,
            'challenge': self.challenge,
            'filename': self.filename,
            'file_hash': self.file_hash,
            'score': self.score,
            'max_score': self.max_score,
            'details': self.details,
            'submitted_at': self.submitted_at.isoformat() if self.submitted_at else None,
            'graded': self.graded,
            'manual_score': self.manual_score,
            'judge_notes': self.judge_notes,
            'needs_review': self.needs_review,
            'grading_job_id': self.grading_job_id
        }


@dataclass
class Score:
    """Team score aggregate"""
    team_id: int
    p1_score: int = 0
    p2_score: int = 0
    p3_score: int = 0
    p4_score: int = 0
    p5_score: int = 0
    bonus_score: int = 0
    total_score: int = 0
    last_submission: Optional[datetime] = None
    
    def calculate_total(self) -> int:
        """Recalculate total from components"""
        self.total_score = (
            self.p1_score + self.p2_score + self.p3_score +
            self.p4_score + self.p5_score + self.bonus_score
        )
        return self.total_score
    
    def to_dict(self) -> dict:
        return {
            'team_id': self.team_id,
            'p1': self.p1_score,
            'p2': self.p2_score,
            'p3': self.p3_score,
            'p4': self.p4_score,
            'p5': self.p5_score,
            'bonus': self.bonus_score,
            'total': self.total_score,
            'last_submission': self.last_submission.isoformat() if self.last_submission else None
        }


@dataclass
class Event:
    """Audit event"""
    id: int
    event_type: str
    team_id: Optional[int]
    challenge: Optional[str]
    message: str
    timestamp: datetime
    metadata: Optional[dict] = None
    
    def to_dict(self) -> dict:
        return {
            'id': self.id,
            'event_type': self.event_type,
            'team_id': self.team_id,
            'challenge': self.challenge,
            'message': self.message,
            'timestamp': self.timestamp.isoformat() if self.timestamp else None,
            'metadata': self.metadata
        }


@dataclass
class Asset:
    """OT Asset for ERA calculations"""
    id: str
    name: str
    asset_type: str  # 'plc', 'hmi', 'scada', 'historian', etc.
    zone: str  # 'dmz', 'control', 'safety', 'corporate'
    criticality: int  # 1-5 scale
    exposure: int  # 1-5 scale (external connectivity)
    availability_requirement: str  # 'high', 'medium', 'low'
    
    # ERA components
    @property
    def era_score(self) -> float:
        """
        Exposure Risk Assessment Score
        ERA = (Criticality × Exposure) × Availability_Multiplier
        Range: 1-125 (normalized to 0-100)
        """
        availability_multipliers = {
            'high': 2.5,
            'medium': 1.5,
            'low': 1.0
        }
        
        multiplier = availability_multipliers.get(self.availability_requirement, 1.0)
        raw_score = (self.criticality * self.exposure) * multiplier
        
        # Normalize to 0-100 scale
        return min(100, (raw_score / 125) * 100)
    
    @property
    def risk_level(self) -> str:
        """Risk classification based on ERA score"""
        score = self.era_score
        if score >= 80:
            return 'critical'
        elif score >= 60:
            return 'high'
        elif score >= 40:
            return 'medium'
        else:
            return 'low'
    
    def to_dict(self) -> dict:
        return {
            'id': self.id,
            'name': self.name,
            'asset_type': self.asset_type,
            'zone': self.zone,
            'criticality': self.criticality,
            'exposure': self.exposure,
            'availability_requirement': self.availability_requirement,
            'era_score': round(self.era_score, 2),
            'risk_level': self.risk_level
        }


# Grader plugin contract
class GraderResult:
    """Standard grader output"""
    def __init__(self, score: int, max_score: int, details: dict):
        self.score = score
        self.max_score = max_score
        self.details = details
        
        # Ensure required fields in details
        if 'breakdown' not in self.details:
            self.details['breakdown'] = {}
        if 'errors' not in self.details:
            self.details['errors'] = []
        if 'warnings' not in self.details:
            self.details['warnings'] = []
    
    def to_dict(self) -> dict:
        return {
            'score': self.score,
            'max_score': self.max_score,
            'details': self.details
        }


class GraderContext:
    """Context provided to graders"""
    def __init__(self, team_id: int, challenge: str, contest_id: int = 1):
        self.team_id = team_id
        self.challenge = challenge
        self.contest_id = contest_id
        self.metadata = {}
    
    def to_dict(self) -> dict:
        return {
            'team_id': self.team_id,
            'challenge': self.challenge,
            'contest_id': self.contest_id,
            'metadata': self.metadata
        }

