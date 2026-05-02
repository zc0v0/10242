from dataclasses import dataclass, field
from enum import Enum
from typing import Dict, List, Optional, Tuple, Set
from datetime import datetime, timedelta
import re


class ContradictionType(Enum):
    TIME = "time"
    LOCATION = "location"
    FACT = "fact"
    TIMELINE = "timeline"
    WITNESS = "witness"
    PHYSICAL = "physical"
    MOTIVE = "motive"


class VerificationSeverity(Enum):
    MINOR = "minor"
    MODERATE = "moderate"
    MAJOR = "major"
    FATAL = "fatal"


@dataclass
class Contradiction:
    id: str
    type: ContradictionType
    severity: VerificationSeverity
    description: str
    source_statement_id: str
    conflicting_item_id: str
    conflicting_item_type: str
    evidence: List[str] = field(default_factory=list)
    resolution_hint: str = ""
    exposed: bool = False
    impact_score: float = 0.0

    def __post_init__(self):
        if not isinstance(self.type, ContradictionType):
            self.type = ContradictionType(self.type)
        if not isinstance(self.severity, VerificationSeverity):
            self.severity = VerificationSeverity(self.severity)

    def get_type_description(self) -> str:
        descriptions = {
            ContradictionType.TIME: "时间矛盾",
            ContradictionType.LOCATION: "地点矛盾",
            ContradictionType.FACT: "事实矛盾",
            ContradictionType.TIMELINE: "时间线矛盾",
            ContradictionType.WITNESS: "证人证词矛盾",
            ContradictionType.PHYSICAL: "与物证矛盾",
            ContradictionType.MOTIVE: "动机矛盾"
        }
        return descriptions.get(self.type, "未知类型矛盾")

    def get_severity_description(self) -> str:
        descriptions = {
            VerificationSeverity.MINOR: "轻微",
            VerificationSeverity.MODERATE: "中等",
            VerificationSeverity.MAJOR: "严重",
            VerificationSeverity.FATAL: "致命"
        }
        return descriptions.get(self.severity, "未知")

    def get_summary(self) -> Dict:
        return {
            "id": self.id,
            "type": self.type.value,
            "type_name": self.get_type_description(),
            "severity": self.severity.value,
            "severity_name": self.get_severity_description(),
            "description": self.description,
            "evidence": self.evidence,
            "exposed": self.exposed,
            "impact_score": self.impact_score
        }


@dataclass
class VerificationResult:
    statement_id: str
    is_consistent: bool
    contradictions: List[Contradiction] = field(default_factory=list)
    supporting_evidence: List[str] = field(default_factory=list)
    uncertainty_points: List[str] = field(default_factory=list)
    credibility_score: float = 1.0

    def get_contradictions_by_severity(self) -> Dict[str, List[Contradiction]]:
        result = {
            "fatal": [],
            "major": [],
            "moderate": [],
            "minor": []
        }
        for contradiction in self.contradictions:
            result[contradiction.severity.value].append(contradiction)
        return result

    def get_most_severe_contradiction(self) -> Optional[Contradiction]:
        if not self.contradictions:
            return None
        severity_order = [
            VerificationSeverity.FATAL,
            VerificationSeverity.MAJOR,
            VerificationSeverity.MODERATE,
            VerificationSeverity.MINOR
        ]
        for severity in severity_order:
            for contradiction in self.contradictions:
                if contradiction.severity == severity:
                    return contradiction
        return None

    def get_summary(self) -> Dict:
        severe_contradictions = self.get_contradictions_by_severity()
        return {
            "statement_id": self.statement_id,
            "is_consistent": self.is_consistent,
            "total_contradictions": len(self.contradictions),
            "fatal_contradictions": len(severe_contradictions["fatal"]),
            "major_contradictions": len(severe_contradictions["major"]),
            "moderate_contradictions": len(severe_contradictions["moderate"]),
            "minor_contradictions": len(severe_contradictions["minor"]),
            "credibility_score": round(self.credibility_score, 2),
            "supporting_evidence_count": len(self.supporting_evidence)
        }


@dataclass
class TimelineEvent:
    id: str
    time: datetime
    duration_minutes: int = 0
    location: str = ""
    description: str = ""
    source_id: str = ""
    is_confirmed: bool = False
    confidence: float = 0.5

    def overlaps_with(self, other: 'TimelineEvent') -> bool:
        self_start = self.time
        self_end = self.time + timedelta(minutes=self.duration_minutes)
        other_start = other.time
        other_end = other.time + timedelta(minutes=other.duration_minutes)
        return self_start <= other_end and other_start <= self_end

    def time_diff_minutes(self, other: 'TimelineEvent') -> int:
        diff = self.time - other.time
        return abs(int(diff.total_seconds() / 60))


class ClueVerifier:
    def __init__(self):
        self.recorded_statements: Dict[str, Dict] = {}
        self.timeline_events: Dict[str, TimelineEvent] = {}
        self.known_contradictions: Dict[str, Contradiction] = {}
        self.exposed_contradictions: Set[str] = set()

    def record_statement(self, statement_id: str, content: str,
                          speaker_id: str, timestamp: Optional[datetime] = None,
                          claimed_time: Optional[str] = None,
                          claimed_location: Optional[str] = None) -> Dict:
        if timestamp is None:
            timestamp = datetime.now()

        extracted_facts = self._extract_facts(content)
        extracted_times = self._extract_times(content, claimed_time)
        extracted_locations = self._extract_locations(content, claimed_location)

        statement_data = {
            "id": statement_id,
            "content": content,
            "speaker_id": speaker_id,
            "timestamp": timestamp.isoformat(),
            "claimed_time": claimed_time,
            "claimed_location": claimed_location,
            "extracted_facts": extracted_facts,
            "extracted_times": extracted_times,
            "extracted_locations": extracted_locations,
            "verified": False
        }

        self.recorded_statements[statement_id] = statement_data

        if extracted_times:
            for time_info in extracted_times:
                event_id = f"event_{statement_id}_{len(self.timeline_events)}"
                event = TimelineEvent(
                    id=event_id,
                    time=time_info.get("parsed_time", timestamp),
                    duration_minutes=time_info.get("duration", 0),
                    location=claimed_location or "",
                    description=content[:100],
                    source_id=statement_id,
                    confidence=0.3
                )
                self.timeline_events[event_id] = event

        return statement_data

    def _extract_facts(self, content: str) -> List[Dict]:
        facts = []
        factual_patterns = [
            (r"我(当时|一直在|在)(\S+)做(\S+)", "activity"),
            (r"我(没有|没|不曾)(做|看见|知道)(\S+)", "denial"),
            (r"我(确实|的确|真的)(\S+)", "affirmation"),
            (r"他|她|他们(当时|一直在|在)(\S+)做(\S+)", "third_party_activity"),
        ]

        for pattern, fact_type in factual_patterns:
            matches = re.finditer(pattern, content)
            for match in matches:
                facts.append({
                    "type": fact_type,
                    "text": match.group(0),
                    "confidence": 0.5
                })

        return facts

    def _extract_times(self, content: str, explicit_time: Optional[str]) -> List[Dict]:
        times = []

        if explicit_time:
            times.append({
                "text": explicit_time,
                "parsed_time": self._parse_time_string(explicit_time),
                "duration": 0,
                "source": "explicit"
            })

        time_patterns = [
            (r"(\d{1,2})[点:：](\d{2})", "exact_time"),
            (r"(上午|下午|晚上|凌晨)(\d{1,2})点", "approximate_time"),
            (r"(昨天|前天|今天)(上午|下午|晚上|凌晨)?", "day_reference"),
        ]

        for pattern, time_type in time_patterns:
            matches = re.finditer(pattern, content)
            for match in matches:
                times.append({
                    "text": match.group(0),
                    "type": time_type,
                    "parsed_time": self._parse_time_string(match.group(0)),
                    "source": "extracted"
                })

        return times

    def _extract_locations(self, content: str, explicit_location: Optional[str]) -> List[Dict]:
        locations = []

        if explicit_location:
            locations.append({
                "text": explicit_location,
                "source": "explicit",
                "confidence": 0.8
            })

        location_indicators = ["在", "去", "到", "住", "工作", "位于"]
        for indicator in location_indicators:
            pattern = f"{indicator}([^，。？！,\\.\\?\\!\\s]+)"
            matches = re.finditer(pattern, content)
            for match in matches:
                loc_text = match.group(1)
                if len(loc_text) > 1:
                    locations.append({
                        "text": loc_text,
                        "context": match.group(0),
                        "source": "extracted",
                        "confidence": 0.5
                    })

        return locations

    def _parse_time_string(self, time_str: str) -> datetime:
        now = datetime.now()
        try:
            if "昨天" in time_str:
                base_date = now - timedelta(days=1)
            elif "前天" in time_str:
                base_date = now - timedelta(days=2)
            else:
                base_date = now

            time_match = re.search(r"(\d{1,2})[点:：](\d{2})", time_str)
            if time_match:
                hour = int(time_match.group(1))
                minute = int(time_match.group(2))
                return datetime(base_date.year, base_date.month, base_date.day, hour, minute)

            hour_match = re.search(r"(\d{1,2})点", time_str)
            if hour_match:
                hour = int(hour_match.group(1))
                if "下午" in time_str or "晚上" in time_str:
                    if hour < 12:
                        hour += 12
                return datetime(base_date.year, base_date.month, base_date.day, hour, 0)

        except Exception:
            pass

        return now

    def verify_statement(self, statement_id: str,
                          physical_evidence: List[Dict] = None,
                          witness_statements: List[Dict] = None,
                          timeline_events: List[Dict] = None) -> VerificationResult:
        if statement_id not in self.recorded_statements:
            return VerificationResult(
                statement_id=statement_id,
                is_consistent=True,
                credibility_score=1.0
            )

        statement = self.recorded_statements[statement_id]
        contradictions = []
        supporting_evidence = []
        uncertainty_points = []
        credibility_modifiers = []

        if physical_evidence:
            phys_contradictions = self._check_physical_contradictions(statement, physical_evidence)
            contradictions.extend(phys_contradictions)
            if phys_contradictions:
                credibility_modifiers.append(-0.3 * len(phys_contradictions))

        if witness_statements:
            witness_contradictions = self._check_witness_contradictions(statement, witness_statements)
            contradictions.extend(witness_contradictions)
            if witness_contradictions:
                credibility_modifiers.append(-0.2 * len(witness_contradictions))

        if timeline_events:
            timeline_contradictions = self._check_timeline_contradictions(statement, timeline_events)
            contradictions.extend(timeline_contradictions)
            if timeline_contradictions:
                credibility_modifiers.append(-0.25 * len(timeline_contradictions))

        for contradiction in contradictions:
            if contradiction.id not in self.known_contradictions:
                self.known_contradictions[contradiction.id] = contradiction

        base_credibility = 1.0
        for modifier in credibility_modifiers:
            base_credibility += modifier

        final_credibility = max(0.0, min(1.0, base_credibility))

        return VerificationResult(
            statement_id=statement_id,
            is_consistent=len(contradictions) == 0,
            contradictions=contradictions,
            supporting_evidence=supporting_evidence,
            uncertainty_points=uncertainty_points,
            credibility_score=final_credibility
        )

    def _check_physical_contradictions(self, statement: Dict,
                                         physical_evidence: List[Dict]) -> List[Contradiction]:
        contradictions = []
        content = statement["content"].lower()

        for evidence in physical_evidence:
            evidence_text = evidence.get("description", "").lower()
            evidence_title = evidence.get("title", "").lower()

            if "不在场证明" in content or "我当时不在" in content:
                if "指纹" in evidence_title or "dna" in evidence_title:
                    if evidence.get("location") and evidence.get("location") in content:
                        contradictions.append(Contradiction(
                            id=f"phys_{statement['id']}_{evidence.get('id', 'unk')}",
                            type=ContradictionType.PHYSICAL,
                            severity=VerificationSeverity.MAJOR,
                            description=f"嫌疑人声称不在场，但在{evidence.get('location')}发现了其{evidence_title}",
                            source_statement_id=statement["id"],
                            conflicting_item_id=evidence.get("id", ""),
                            conflicting_item_type="physical_evidence",
                            evidence=[f"物证：{evidence.get('title')}", f"发现地点：{evidence.get('location')}"],
                            impact_score=0.7
                        ))

        return contradictions

    def _check_witness_contradictions(self, statement: Dict,
                                        witness_statements: List[Dict]) -> List[Contradiction]:
        contradictions = []
        content = statement["content"]
        speaker_id = statement["speaker_id"]

        for witness in witness_statements:
            if witness.get("speaker_id") == speaker_id:
                continue

            witness_content = witness.get("content", "")

            time_contradiction = self._detect_time_contradiction(content, witness_content)
            if time_contradiction:
                contradictions.append(Contradiction(
                    id=f"wit_time_{statement['id']}_{witness.get('id', 'unk')}",
                    type=ContradictionType.TIME,
                    severity=VerificationSeverity.MODERATE,
                    description=f"时间描述矛盾：嫌疑人说「{time_contradiction[0]}」，证人说「{time_contradiction[1]}」",
                    source_statement_id=statement["id"],
                    conflicting_item_id=witness.get("id", ""),
                    conflicting_item_type="witness_statement",
                    evidence=[
                        f"嫌疑人陈述：{content[:50]}...",
                        f"证人陈述：{witness_content[:50]}..."
                    ],
                    impact_score=0.5
                ))

            location_contradiction = self._detect_location_contradiction(content, witness_content)
            if location_contradiction:
                contradictions.append(Contradiction(
                    id=f"wit_loc_{statement['id']}_{witness.get('id', 'unk')}",
                    type=ContradictionType.LOCATION,
                    severity=VerificationSeverity.MAJOR,
                    description=f"地点描述矛盾：嫌疑人说「{location_contradiction[0]}」，证人说「{location_contradiction[1]}」",
                    source_statement_id=statement["id"],
                    conflicting_item_id=witness.get("id", ""),
                    conflicting_item_type="witness_statement",
                    evidence=[
                        f"嫌疑人陈述：{content[:50]}...",
                        f"证人陈述：{witness_content[:50]}..."
                    ],
                    impact_score=0.6
                ))

        return contradictions

    def _check_timeline_contradictions(self, statement: Dict,
                                         timeline_events: List[Dict]) -> List[Contradiction]:
        contradictions = []

        statement_times = statement.get("extracted_times", [])
        if not statement_times:
            return contradictions

        for time_info in statement_times:
            parsed_time = time_info.get("parsed_time")
            if not parsed_time:
                continue

            for event in timeline_events:
                event_time = event.get("time")
                if not event_time:
                    continue

                if isinstance(event_time, str):
                    try:
                        event_time = datetime.fromisoformat(event_time)
                    except Exception:
                        continue

                time_diff = abs((parsed_time - event_time).total_seconds() / 60)

                if time_diff < 30:
                    event_loc = event.get("location", "")
                    statement_loc = statement.get("claimed_location", "")

                    if event_loc and statement_loc and event_loc != statement_loc:
                        contradictions.append(Contradiction(
                            id=f"tl_{statement['id']}_{event.get('id', 'unk')}",
                            type=ContradictionType.TIMELINE,
                            severity=VerificationSeverity.MAJOR,
                            description=f"时间线矛盾：在{parsed_time.strftime('%H:%M')}时，"
                                        f"嫌疑人声称在{statement_loc}，但有记录显示在{event_loc}",
                            source_statement_id=statement["id"],
                            conflicting_item_id=event.get("id", ""),
                            conflicting_item_type="timeline_event",
                            evidence=[
                                f"声称时间地点：{parsed_time.strftime('%Y-%m-%d %H:%M')} {statement_loc}",
                                f"记录事件：{event.get('description', '未知事件')}"
                            ],
                            impact_score=0.7
                        ))

        return contradictions

    def _detect_time_contradiction(self, text1: str, text2: str) -> Optional[Tuple[str, str]]:
        time_pattern = r"(\d{1,2})[点:：](\d{2})|(\d{1,2})点"

        times1 = re.findall(time_pattern, text1)
        times2 = re.findall(time_pattern, text2)

        if times1 and times2:
            t1_full = times1[0][0] if times1[0][0] else f"{times1[0][2]}点"
            t2_full = times2[0][0] if times2[0][0] else f"{times2[0][2]}点"

            if "上午" in text1 and "下午" in text2:
                return (t1_full + "上午", t2_full + "下午")
            if "下午" in text1 and "上午" in text2:
                return (t1_full + "下午", t2_full + "上午")

        return None

    def _detect_location_contradiction(self, text1: str, text2: str) -> Optional[Tuple[str, str]]:
        location_indicators = ["在", "去", "到"]

        locations1 = []
        locations2 = []

        for indicator in location_indicators:
            pattern = f"{indicator}([^，。？！,\\.\\?\\!\\s、]+)"
            locs1 = re.findall(pattern, text1)
            locs2 = re.findall(pattern, text2)
            locations1.extend([l for l in locs1 if len(l) > 1])
            locations2.extend([l for l in locs2 if len(l) > 1])

        if locations1 and locations2:
            for loc1 in locations1:
                for loc2 in locations2:
                    if loc1 != loc2 and loc1 not in loc2 and loc2 not in loc1:
                        if len(loc1) > 1 and len(loc2) > 1:
                            return (loc1, loc2)

        return None

    def expose_contradiction(self, contradiction_id: str) -> bool:
        if contradiction_id in self.known_contradictions:
            self.exposed_contradictions.add(contradiction_id)
            self.known_contradictions[contradiction_id].exposed = True
            return True
        return False

    def get_exposed_contradictions(self) -> List[Contradiction]:
        return [
            self.known_contradictions[cid]
            for cid in self.exposed_contradictions
            if cid in self.known_contradictions
        ]

    def get_available_contradictions(self) -> List[Contradiction]:
        return [
            c for c in self.known_contradictions.values()
            if not c.exposed
        ]

    def get_statement_summary(self, statement_id: str) -> Optional[Dict]:
        if statement_id not in self.recorded_statements:
            return None

        statement = self.recorded_statements[statement_id]
        related_contradictions = [
            c for c in self.known_contradictions.values()
            if c.source_statement_id == statement_id
        ]

        return {
            "statement": statement,
            "contradictions_count": len(related_contradictions),
            "contradictions": [c.get_summary() for c in related_contradictions]
        }

    def reset(self) -> None:
        self.recorded_statements.clear()
        self.timeline_events.clear()
        self.known_contradictions.clear()
        self.exposed_contradictions.clear()
