from dataclasses import dataclass, field
from enum import Enum
from typing import Dict, List, Optional
import uuid


class PersonalityType(Enum):
    AGGRESSIVE = "aggressive"
    DEFENSIVE = "defensive"
    MANIPULATIVE = "manipulative"
    COOPERATIVE = "cooperative"
    ANXIOUS = "anxious"


@dataclass
class SuspectProfile:
    name: str
    age: int
    occupation: str
    background: str
    relationship_to_victim: str
    motive: str
    personality_traits: List[str]
    emotional_sensitivity: Dict[str, float]
    breaking_point_threshold: float
    lying_tendency: float
    alibi: str
    alibi_weaknesses: List[str]
    secret_details: List[str]
    truthful_responses: Dict[str, str] = field(default_factory=dict)
    false_responses: Dict[str, str] = field(default_factory=dict)

    def get_effective_break_point(self, current_strategy: str) -> float:
        modifier = self.emotional_sensitivity.get(current_strategy, 1.0)
        return self.breaking_point_threshold * modifier


@dataclass
class Suspect:
    id: str
    profile: SuspectProfile
    current_cooperation_level: float = 0.0
    is_guilty: bool = False
    has_confessed: bool = False
    has_shutdown: bool = False
    is_lying: bool = False
    revealed_secrets: List[str] = field(default_factory=list)
    contradictions_exposed: List[str] = field(default_factory=list)

    def __post_init__(self):
        if not self.id:
            self.id = str(uuid.uuid4())

    def can_cooperate(self) -> bool:
        return not self.has_shutdown and self.current_cooperation_level > -50

    def is_likely_to_lie(self, pressure_level: float) -> bool:
        if self.has_confessed:
            return False
        base_chance = self.profile.lying_tendency
        if pressure_level > 70:
            base_chance *= 1.5
        elif pressure_level < 30:
            base_chance *= 1.3
        return base_chance > 0.5

    def reveal_secret(self, secret: str) -> bool:
        if secret in self.profile.secret_details and secret not in self.revealed_secrets:
            self.revealed_secrets.append(secret)
            return True
        return False

    def expose_contradiction(self, contradiction: str) -> bool:
        if contradiction not in self.contradictions_exposed:
            self.contradictions_exposed.append(contradiction)
            self.current_cooperation_level = min(100, self.current_cooperation_level + 15)
            return True
        return False

    def get_available_secrets(self) -> List[str]:
        return [s for s in self.profile.secret_details if s not in self.revealed_secrets]

    def get_status_summary(self) -> Dict:
        return {
            "name": self.profile.name,
            "cooperation": round(self.current_cooperation_level, 2),
            "has_confessed": self.has_confessed,
            "has_shutdown": self.has_shutdown,
            "is_guilty": self.is_guilty,
            "revealed_secrets_count": len(self.revealed_secrets),
            "contradictions_exposed": len(self.contradictions_exposed)
        }
