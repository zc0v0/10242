from dataclasses import dataclass, field
from enum import Enum
from typing import Dict, List, Optional
from datetime import datetime
import uuid


class ClueType(Enum):
    PHYSICAL = "physical"
    TESTIMONIAL = "testimonial"
    DOCUMENTARY = "documentary"
    CIRCUMSTANTIAL = "circumstantial"
    DIGITAL = "digital"


@dataclass
class Clue:
    id: str
    title: str
    description: str
    clue_type: ClueType
    reliability_score: float
    discovered_by: str
    discovery_time: datetime
    location: str = ""
    notes: List[str] = field(default_factory=list)
    related_suspects: List[str] = field(default_factory=list)
    is_confirmed: bool = False
    contradiction_points: List[str] = field(default_factory=list)
    supports_guilt: bool = False
    supports_innocence: bool = False

    def __post_init__(self):
        if not self.id:
            self.id = str(uuid.uuid4())
        if not isinstance(self.clue_type, ClueType):
            self.clue_type = ClueType(self.clue_type)

    def get_reliability_description(self) -> str:
        if self.reliability_score >= 0.9:
            return "极其可靠"
        elif self.reliability_score >= 0.7:
            return "相当可靠"
        elif self.reliability_score >= 0.5:
            return "一般可靠"
        elif self.reliability_score >= 0.3:
            return "不太可靠"
        else:
            return "极不可靠"

    def can_be_used_for_contradiction(self) -> bool:
        return self.is_confirmed and self.reliability_score >= 0.5

    def add_note(self, note: str) -> None:
        if note not in self.notes:
            self.notes.append(note)

    def get_summary(self) -> Dict:
        return {
            "id": self.id,
            "title": self.title,
            "type": self.clue_type.value,
            "reliability": self.get_reliability_description(),
            "reliability_score": round(self.reliability_score, 2),
            "location": self.location,
            "discovered_by": self.discovered_by,
            "is_confirmed": self.is_confirmed
        }


@dataclass
class Evidence(Clue):
    physical_properties: Dict[str, str] = field(default_factory=dict)
    chain_of_custody: List[Dict] = field(default_factory=list)
    forensic_analysis: Optional[str] = None

    def add_custody_entry(self, person: str, action: str, timestamp: Optional[datetime] = None) -> None:
        if timestamp is None:
            timestamp = datetime.now()
        self.chain_of_custody.append({
            "person": person,
            "action": action,
            "timestamp": timestamp.isoformat()
        })

    def is_chain_intact(self) -> bool:
        return len(self.chain_of_custody) >= 2


@dataclass
class WitnessTestimony(Clue):
    witness_name: str = ""
    witness_relationship: str = ""
    witness_credibility: float = 0.5
    statement_transcript: str = ""
    inconsistencies: List[str] = field(default_factory=list)
    witness_alibi: Optional[str] = None

    def get_credibility_score(self) -> float:
        base_score = self.witness_credibility
        if len(self.inconsistencies) > 0:
            base_score *= (1 - (0.1 * len(self.inconsistencies)))
        return max(0.0, min(1.0, base_score))

    def add_inconsistency(self, inconsistency: str) -> bool:
        if inconsistency not in self.inconsistencies:
            self.inconsistencies.append(inconsistency)
            self.witness_credibility = max(0.0, self.witness_credibility - 0.1)
            return True
        return False

    def get_credibility_description(self) -> str:
        score = self.get_credibility_score()
        if score >= 0.8:
            return "可信度极高"
        elif score >= 0.6:
            return "可信度较高"
        elif score >= 0.4:
            return "可信度一般"
        elif score >= 0.2:
            return "可信度较低"
        else:
            return "可信度极低"
