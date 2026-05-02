from dataclasses import dataclass, field
from enum import Enum
from typing import Dict, List, Optional, Callable
import uuid


class StrategyType(Enum):
    PRESSURE = "pressure"
    INDUCTION = "induction"
    EMPATHY = "empathy"


class ResponseType(Enum):
    TRUTH = "truth"
    LIE = "lie"
    EVASION = "evasion"
    ANGER = "anger"
    FEAR = "fear"
    COOPERATION = "cooperation"
    SILENCE = "silence"


@dataclass
class DialogueOption:
    id: str
    text: str
    strategy: StrategyType
    intensity: float
    required_clues: List[str] = field(default_factory=list)
    required_secrets: List[str] = field(default_factory=list)
    required_contradictions: List[str] = field(default_factory=list)
    next_node_id: Optional[str] = None
    emotional_impact: Dict[str, float] = field(default_factory=dict)
    cooperation_change: float = 0.0
    pressure_change: float = 0.0
    reveals_truth: bool = False
    possible_responses: List['DialogueResponse'] = field(default_factory=list)

    def __post_init__(self):
        if not self.id:
            self.id = str(uuid.uuid4())
        if not isinstance(self.strategy, StrategyType):
            self.strategy = StrategyType(self.strategy)

    def is_available(self, available_clues: List[str], available_secrets: List[str],
                     exposed_contradictions: List[str]) -> bool:
        for clue in self.required_clues:
            if clue not in available_clues:
                return False
        for secret in self.required_secrets:
            if secret not in available_secrets:
                return False
        for contradiction in self.required_contradictions:
            if contradiction not in exposed_contradictions:
                return False
        return True

    def get_strategy_name(self) -> str:
        strategy_names = {
            StrategyType.PRESSURE: "施压",
            StrategyType.INDUCTION: "诱导",
            StrategyType.EMPATHY: "共情"
        }
        return strategy_names.get(self.strategy, self.strategy.value)


@dataclass
class DialogueResponse:
    id: str
    text: str
    response_type: ResponseType
    required_emotional_state: Dict[str, float] = field(default_factory=dict)
    required_cooperation_range: Optional[Dict[str, float]] = None
    required_pressure_range: Optional[Dict[str, float]] = None
    reveals_information: List[str] = field(default_factory=list)
    hides_information: List[str] = field(default_factory=list)
    contains_contradiction: Optional[str] = None
    cooperation_change: float = 0.0
    pressure_change: float = 0.0
    is_truthful: bool = False
    next_node_override: Optional[str] = None

    def __post_init__(self):
        if not self.id:
            self.id = str(uuid.uuid4())
        if not isinstance(self.response_type, ResponseType):
            self.response_type = ResponseType(self.response_type)

    def is_applicable(self, emotional_state: Dict[str, float],
                       cooperation_level: float,
                       pressure_level: float) -> bool:
        for emotion, threshold in self.required_emotional_state.items():
            if emotional_state.get(emotion, 0) < threshold:
                return False

        if self.required_cooperation_range:
            min_coop = self.required_cooperation_range.get("min", -100)
            max_coop = self.required_cooperation_range.get("max", 100)
            if not (min_coop <= cooperation_level <= max_coop):
                return False

        if self.required_pressure_range:
            min_press = self.required_pressure_range.get("min", 0)
            max_press = self.required_pressure_range.get("max", 100)
            if not (min_press <= pressure_level <= max_press):
                return False

        return True

    def get_response_description(self) -> str:
        descriptions = {
            ResponseType.TRUTH: "（如实回答）",
            ResponseType.LIE: "（撒谎）",
            ResponseType.EVASION: "（回避问题）",
            ResponseType.ANGER: "（愤怒）",
            ResponseType.FEAR: "（恐惧）",
            ResponseType.COOPERATION: "（配合）",
            ResponseType.SILENCE: "（沉默）"
        }
        return descriptions.get(self.response_type, "")


@dataclass
class DialogueNode:
    id: str
    text: str
    speaker: str = "suspect"
    options: List[DialogueOption] = field(default_factory=list)
    is_start_node: bool = False
    is_end_node: bool = False
    required_previous_responses: List[str] = field(default_factory=list)
    revealed_info_on_entry: List[str] = field(default_factory=list)
    node_tags: List[str] = field(default_factory=list)

    def __post_init__(self):
        if not self.id:
            self.id = str(uuid.uuid4())

    def get_available_options(self, available_clues: List[str],
                              available_secrets: List[str],
                              exposed_contradictions: List[str]) -> List[DialogueOption]:
        return [
            option for option in self.options
            if option.is_available(available_clues, available_secrets, exposed_contradictions)
        ]

    def find_option_by_id(self, option_id: str) -> Optional[DialogueOption]:
        for option in self.options:
            if option.id == option_id:
                return option
        return None


@dataclass
class DialogueTree:
    id: str
    nodes: Dict[str, DialogueNode] = field(default_factory=dict)
    start_node_id: Optional[str] = None
    suspect_id: Optional[str] = None
    case_id: Optional[str] = None

    def __post_init__(self):
        if not self.id:
            self.id = str(uuid.uuid4())

    def add_node(self, node: DialogueNode) -> None:
        self.nodes[node.id] = node
        if node.is_start_node and not self.start_node_id:
            self.start_node_id = node.id

    def get_node(self, node_id: str) -> Optional[DialogueNode]:
        return self.nodes.get(node_id)

    def get_start_node(self) -> Optional[DialogueNode]:
        if self.start_node_id:
            return self.nodes.get(self.start_node_id)
        for node in self.nodes.values():
            if node.is_start_node:
                return node
        return None

    def get_all_related_options(self) -> List[DialogueOption]:
        all_options = []
        for node in self.nodes.values():
            all_options.extend(node.options)
        return all_options

    def validate_tree(self) -> List[str]:
        errors = []
        if not self.start_node_id:
            errors.append("缺少起始节点")
        if self.start_node_id and self.start_node_id not in self.nodes:
            errors.append(f"起始节点 {self.start_node_id} 不存在")

        for node_id, node in self.nodes.items():
            for option in node.options:
                if option.next_node_id and option.next_node_id not in self.nodes:
                    errors.append(f"节点 {node_id} 的选项引用了不存在的节点 {option.next_node_id}")

        return errors
