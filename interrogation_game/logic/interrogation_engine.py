from dataclasses import dataclass, field
from enum import Enum
from typing import Dict, List, Optional, Callable, Any
from datetime import datetime
import uuid
import random

from models.suspect import Suspect, SuspectProfile
from models.clue import Clue
from models.dialogue import DialogueNode, DialogueOption, DialogueResponse, DialogueTree
from logic.emotional_sink import EmotionalSink, EmotionalState, StrategyType
from logic.clue_verification import ClueVerifier, Contradiction, VerificationResult


class GameState(Enum):
    INTRO = "intro"
    SELECTING_SUSPECT = "selecting_suspect"
    INTERROGATION = "interrogation"
    REVIEWING_CLUES = "reviewing_clues"
    CONFRONTING = "confronting"
    CONFESSION = "confession"
    FAILURE = "failure"
    VICTORY = "victory"
    GAME_OVER = "game_over"


class InterrogationResult(Enum):
    CONTINUE = "continue"
    CONFESS = "confess"
    SHUTDOWN = "shutdown"
    BREAKTHROUGH = "breakthrough"
    NEW_CLUE = "new_clue"
    CONTRADICTION_EXPOSED = "contradiction_exposed"


@dataclass
class GameProgress:
    current_state: GameState = GameState.INTRO
    interrogation_count: int = 0
    total_clues_discovered: int = 0
    contradictions_exposed: int = 0
    secrets_revealed: int = 0
    score: int = 0
    start_time: datetime = field(default_factory=datetime.now)
    play_time_seconds: int = 0
    current_suspect_id: Optional[str] = None

    def add_score(self, points: int, reason: str = "") -> int:
        self.score += points
        return self.score

    def get_play_time_minutes(self) -> float:
        return self.play_time_seconds / 60


@dataclass
class DialogueHistoryEntry:
    turn_number: int
    speaker: str
    text: str
    strategy: Optional[str] = None
    emotional_impact: Optional[Dict] = None
    response_type: Optional[str] = None
    reveals: List[str] = field(default_factory=list)
    timestamp: datetime = field(default_factory=datetime.now)


class InterrogationEngine:
    def __init__(self):
        self.game_progress: GameProgress = GameProgress()
        self.suspects: Dict[str, Suspect] = {}
        self.clues: Dict[str, Clue] = {}
        self.dialogue_trees: Dict[str, DialogueTree] = {}
        self.current_dialogue_tree: Optional[DialogueTree] = None
        self.current_node: Optional[DialogueNode] = None
        self.current_suspect: Optional[Suspect] = None
        self.emotional_sink: Optional[EmotionalSink] = None
        self.clue_verifier: ClueVerifier = ClueVerifier()
        self.dialogue_history: List[DialogueHistoryEntry] = []
        self.turn_counter: int = 0
        self.available_clues_for_use: List[str] = []
        self.revealed_secrets: List[str] = []
        self.exposed_contradiction_ids: List[str] = []

        self.state_change_callback: Optional[Callable] = None
        self.message_callback: Optional[Callable] = None

    def initialize_game(self, suspects_data: List[Dict],
                        clues_data: List[Dict],
                        dialogue_trees_data: List[Dict]) -> GameProgress:
        self._load_suspects(suspects_data)
        self._load_clues(clues_data)
        self._load_dialogue_trees(dialogue_trees_data)

        self.game_progress = GameProgress()
        self.dialogue_history.clear()
        self.turn_counter = 0
        self.available_clues_for_use.clear()
        self.revealed_secrets.clear()
        self.exposed_contradiction_ids.clear()

        self._change_state(GameState.SELECTING_SUSPECT)

        return self.game_progress

    def _load_suspects(self, suspects_data: List[Dict]) -> None:
        for data in suspects_data:
            profile_data = data.get("profile", {})
            profile = SuspectProfile(
                name=profile_data.get("name", "未知"),
                age=profile_data.get("age", 30),
                occupation=profile_data.get("occupation", "无业"),
                background=profile_data.get("background", ""),
                relationship_to_victim=profile_data.get("relationship_to_victim", "无"),
                motive=profile_data.get("motive", ""),
                personality_traits=profile_data.get("personality_traits", []),
                emotional_sensitivity=profile_data.get("emotional_sensitivity", {"pressure": 1.0, "induction": 1.0, "empathy": 1.0}),
                breaking_point_threshold=profile_data.get("breaking_point_threshold", 60.0),
                lying_tendency=profile_data.get("lying_tendency", 0.5),
                alibi=profile_data.get("alibi", ""),
                alibi_weaknesses=profile_data.get("alibi_weaknesses", []),
                secret_details=profile_data.get("secret_details", []),
                truthful_responses=profile_data.get("truthful_responses", {}),
                false_responses=profile_data.get("false_responses", {})
            )

            suspect = Suspect(
                id=data.get("id", str(uuid.uuid4())),
                profile=profile,
                is_guilty=data.get("is_guilty", False)
            )
            self.suspects[suspect.id] = suspect

    def _load_clues(self, clues_data: List[Dict]) -> None:
        for data in clues_data:
            clue = Clue(
                id=data.get("id", str(uuid.uuid4())),
                title=data.get("title", ""),
                description=data.get("description", ""),
                clue_type=data.get("clue_type", "physical"),
                reliability_score=data.get("reliability_score", 0.5),
                discovered_by=data.get("discovered_by", "调查人员"),
                discovery_time=datetime.now(),
                location=data.get("location", ""),
                related_suspects=data.get("related_suspects", []),
                is_confirmed=data.get("is_confirmed", True),
                supports_guilt=data.get("supports_guilt", False),
                supports_innocence=data.get("supports_innocence", False)
            )
            self.clues[clue.id] = clue

    def _load_dialogue_trees(self, trees_data: List[Dict]) -> None:
        for tree_data in trees_data:
            tree = DialogueTree(
                id=tree_data.get("id", str(uuid.uuid4())),
                suspect_id=tree_data.get("suspect_id"),
                case_id=tree_data.get("case_id")
            )

            nodes_data = tree_data.get("nodes", [])
            for node_data in nodes_data:
                options_data = node_data.get("options", [])
                options = []

                for opt_data in options_data:
                    responses_data = opt_data.get("possible_responses", [])
                    responses = []

                    for resp_data in responses_data:
                        response = DialogueResponse(
                            id=resp_data.get("id", str(uuid.uuid4())),
                            text=resp_data.get("text", ""),
                            response_type=resp_data.get("response_type", "truth"),
                            required_emotional_state=resp_data.get("required_emotional_state", {}),
                            required_cooperation_range=resp_data.get("required_cooperation_range"),
                            required_pressure_range=resp_data.get("required_pressure_range"),
                            reveals_information=resp_data.get("reveals_information", []),
                            hides_information=resp_data.get("hides_information", []),
                            contains_contradiction=resp_data.get("contains_contradiction"),
                            cooperation_change=resp_data.get("cooperation_change", 0.0),
                            pressure_change=resp_data.get("pressure_change", 0.0),
                            is_truthful=resp_data.get("is_truthful", False),
                            next_node_override=resp_data.get("next_node_override")
                        )
                        responses.append(response)

                    option = DialogueOption(
                        id=opt_data.get("id", str(uuid.uuid4())),
                        text=opt_data.get("text", ""),
                        strategy=opt_data.get("strategy", "induction"),
                        intensity=opt_data.get("intensity", 0.5),
                        required_clues=opt_data.get("required_clues", []),
                        required_secrets=opt_data.get("required_secrets", []),
                        required_contradictions=opt_data.get("required_contradictions", []),
                        next_node_id=opt_data.get("next_node_id"),
                        emotional_impact=opt_data.get("emotional_impact", {}),
                        cooperation_change=opt_data.get("cooperation_change", 0.0),
                        pressure_change=opt_data.get("pressure_change", 0.0),
                        reveals_truth=opt_data.get("reveals_truth", False),
                        possible_responses=responses
                    )
                    options.append(option)

                node = DialogueNode(
                    id=node_data.get("id", str(uuid.uuid4())),
                    text=node_data.get("text", ""),
                    speaker=node_data.get("speaker", "suspect"),
                    options=options,
                    is_start_node=node_data.get("is_start_node", False),
                    is_end_node=node_data.get("is_end_node", False),
                    required_previous_responses=node_data.get("required_previous_responses", []),
                    revealed_info_on_entry=node_data.get("revealed_info_on_entry", []),
                    node_tags=node_data.get("node_tags", [])
                )
                tree.add_node(node)

            self.dialogue_trees[tree.id] = tree

    def select_suspect(self, suspect_id: str) -> Dict:
        if suspect_id not in self.suspects:
            return {
                "success": False,
                "error": f"嫌疑人 {suspect_id} 不存在"
            }

        self.current_suspect = self.suspects[suspect_id]
        self.game_progress.current_suspect_id = suspect_id

        self.emotional_sink = EmotionalSink()
        self.emotional_sink.personality_modifiers = self.current_suspect.profile.personality_modifiers if hasattr(
            self.current_suspect.profile, 'personality_modifiers') else {}

        for tree in self.dialogue_trees.values():
            if tree.suspect_id == suspect_id:
                self.current_dialogue_tree = tree
                self.current_node = tree.get_start_node()
                break

        if not self.current_dialogue_tree:
            if self.dialogue_trees:
                self.current_dialogue_tree = next(iter(self.dialogue_trees.values()))
                self.current_node = self.current_dialogue_tree.get_start_node()

        self._change_state(GameState.INTERROGATION)
        self.game_progress.interrogation_count += 1

        return {
            "success": True,
            "suspect": self.current_suspect.get_status_summary(),
            "emotional_state": self.emotional_sink.get_current_summary() if self.emotional_sink else None,
            "current_node": self._get_node_summary(self.current_node)
        }

    def get_available_options(self) -> List[Dict]:
        if not self.current_node:
            return []

        available_options = self.current_node.get_available_options(
            available_clues=self.available_clues_for_use,
            available_secrets=self.revealed_secrets,
            exposed_contradictions=self.exposed_contradiction_ids
        )

        return [self._get_option_summary(opt) for opt in available_options]

    def select_option(self, option_id: str) -> Dict:
        if not self.current_node or not self.current_suspect or not self.emotional_sink:
            return {
                "success": False,
                "error": "游戏未正确初始化"
            }

        option = self.current_node.find_option_by_id(option_id)
        if not option:
            return {
                "success": False,
                "error": f"选项 {option_id} 不存在"
            }

        self.turn_counter += 1

        personality_sensitivity = self.current_suspect.profile.emotional_sensitivity
        strategy_effects = self.emotional_sink.apply_strategy(
            strategy=option.strategy,
            intensity=option.intensity,
            personality_sensitivity=personality_sensitivity
        )

        self._add_dialogue_entry(
            speaker="审讯官",
            text=option.text,
            strategy=option.strategy.value,
            emotional_impact=strategy_effects
        )

        result = self._process_response(option, strategy_effects)
        return result

    def _process_response(self, option: DialogueOption, strategy_effects: Dict) -> Dict:
        emotional_state = self.emotional_sink.get_current_summary()
        cooperation_level = self.current_suspect.current_cooperation_level
        pressure_level = emotional_state["pressure_level"]

        applicable_responses = [
            resp for resp in option.possible_responses
            if resp.is_applicable(
                emotional_state=self.emotional_sink.emotional_dimensions,
                cooperation_level=cooperation_level,
                pressure_level=pressure_level
            )
        ]

        if not applicable_responses:
            applicable_responses = option.possible_responses

        response = self._select_response(applicable_responses)

        if response.contains_contradiction:
            self.clue_verifier.record_statement(
                statement_id=f"stmt_{self.turn_counter}",
                content=response.text,
                speaker_id=self.current_suspect.id,
                claimed_time=None,
                claimed_location=None
            )

        if response.reveals_information:
            for info in response.reveals_information:
                if info not in self.revealed_secrets:
                    self.revealed_secrets.append(info)
                    self.current_suspect.reveal_secret(info)
                    self.game_progress.secrets_revealed += 1
                    self.game_progress.add_score(50, f"发现秘密: {info}")

        self.current_suspect.current_cooperation_level = max(
            -100,
            min(100, self.current_suspect.current_cooperation_level + response.cooperation_change)
        )

        interrogation_result = self._check_game_state()

        self._add_dialogue_entry(
            speaker=self.current_suspect.profile.name,
            text=response.text,
            response_type=response.response_type.value,
            reveals=response.reveals_information.copy()
        )

        next_node_id = response.next_node_override or option.next_node_id
        if next_node_id and self.current_dialogue_tree:
            self.current_node = self.current_dialogue_tree.get_node(next_node_id)

        result = {
            "success": True,
            "response": {
                "text": response.text,
                "type": response.response_type.value,
                "type_description": response.get_response_description(),
                "is_truthful": response.is_truthful,
                "reveals": response.reveals_information,
                "contains_contradiction": response.contains_contradiction
            },
            "emotional_state": self.emotional_sink.get_current_summary(),
            "suspect_status": self.current_suspect.get_status_summary(),
            "interrogation_result": interrogation_result.value,
            "turn_number": self.turn_counter,
            "available_options": self.get_available_options()
        }

        if interrogation_result == InterrogationResult.CONFESS:
            self._change_state(GameState.CONFESSION)
            result["game_state"] = GameState.CONFESSION.value
        elif interrogation_result == InterrogationResult.SHUTDOWN:
            self._change_state(GameState.FAILURE)
            result["game_state"] = GameState.FAILURE.value

        return result

    def _select_response(self, responses: List[DialogueResponse]) -> DialogueResponse:
        if not self.current_suspect:
            return responses[0] if responses else None

        emotional_state = self.emotional_sink.get_dominant_emotion() if self.emotional_sink else EmotionalState.CALM

        scored_responses = []
        for response in responses:
            score = 1.0

            if emotional_state == EmotionalState.ANGRY:
                if response.response_type.value == "anger":
                    score *= 3.0
                elif response.response_type.value == "cooperation":
                    score *= 0.3

            if emotional_state == EmotionalState.FEARFUL:
                if response.response_type.value == "fear":
                    score *= 2.5
                elif response.response_type.value == "truth":
                    score *= 1.5

            if emotional_state == EmotionalState.COOPERATIVE:
                if response.response_type.value == "cooperation" or response.response_type.value == "truth":
                    score *= 2.0

            if self.current_suspect.is_likely_to_lie(
                self.emotional_sink.pressure_level if self.emotional_sink else 50
            ):
                if response.is_truthful:
                    score *= 0.5
                else:
                    score *= 1.5

            scored_responses.append((response, score))

        total_score = sum(score for _, score in scored_responses)
        if total_score == 0:
            return responses[0]

        random_value = random.uniform(0, total_score)
        current = 0
        for response, score in scored_responses:
            current += score
            if current >= random_value:
                return response

        return responses[0]

    def _check_game_state(self) -> InterrogationResult:
        if not self.emotional_sink or not self.current_suspect:
            return InterrogationResult.CONTINUE

        if self.emotional_sink.is_at_breaking_point():
            if self.current_suspect.is_guilty:
                return InterrogationResult.CONFESS
            return InterrogationResult.BREAKTHROUGH

        if self.emotional_sink.is_shutdown():
            self.current_suspect.has_shutdown = True
            return InterrogationResult.SHUTDOWN

        if len(self.current_suspect.revealed_secrets) >= len(self.current_suspect.profile.secret_details):
            return InterrogationResult.BREAKTHROUGH

        return InterrogationResult.CONTINUE

    def expose_contradiction(self, contradiction_id: str) -> Dict:
        if not self.clue_verifier.expose_contradiction(contradiction_id):
            return {
                "success": False,
                "error": f"矛盾 {contradiction_id} 不存在或已暴露"
            }

        if contradiction_id not in self.exposed_contradiction_ids:
            self.exposed_contradiction_ids.append(contradiction_id)

        if self.current_suspect:
            contradiction = self.clue_verifier.known_contradictions.get(contradiction_id)
            if contradiction:
                self.current_suspect.expose_contradiction(contradiction.description)
                self.game_progress.contradictions_exposed += 1
                self.game_progress.add_score(75, f"揭穿矛盾: {contradiction.description[:30]}...")

                if self.emotional_sink:
                    self.emotional_sink.current_level = min(100, self.emotional_sink.current_level + 10)

        return {
            "success": True,
            "contradiction_id": contradiction_id,
            "impact": "嫌疑人的证词漏洞已被暴露，心理防线受到冲击"
        }

    def get_available_contradictions(self) -> List[Dict]:
        contradictions = self.clue_verifier.get_available_contradictions()
        return [c.get_summary() for c in contradictions]

    def get_clues(self) -> List[Dict]:
        return [clue.get_summary() for clue in self.clues.values()]

    def get_suspects(self) -> List[Dict]:
        return [suspect.get_status_summary() for suspect in self.suspects.values()]

    def get_dialogue_history(self) -> List[Dict]:
        return [
            {
                "turn": entry.turn_number,
                "speaker": entry.speaker,
                "text": entry.text,
                "strategy": entry.strategy,
                "response_type": entry.response_type,
                "reveals": entry.reveals
            }
            for entry in self.dialogue_history
        ]

    def _add_dialogue_entry(self, speaker: str, text: str,
                             strategy: Optional[str] = None,
                             emotional_impact: Optional[Dict] = None,
                             response_type: Optional[str] = None,
                             reveals: Optional[List[str]] = None) -> None:
        entry = DialogueHistoryEntry(
            turn_number=self.turn_counter,
            speaker=speaker,
            text=text,
            strategy=strategy,
            emotional_impact=emotional_impact,
            response_type=response_type,
            reveals=reveals or []
        )
        self.dialogue_history.append(entry)

    def _change_state(self, new_state: GameState) -> None:
        old_state = self.game_progress.current_state
        self.game_progress.current_state = new_state

        if self.state_change_callback:
            self.state_change_callback(old_state, new_state)

    def _get_node_summary(self, node: Optional[DialogueNode]) -> Optional[Dict]:
        if not node:
            return None
        return {
            "id": node.id,
            "text": node.text,
            "speaker": node.speaker,
            "is_start": node.is_start_node,
            "is_end": node.is_end_node,
            "options_count": len(node.options)
        }

    def _get_option_summary(self, option: DialogueOption) -> Dict:
        return {
            "id": option.id,
            "text": option.text,
            "strategy": option.strategy.value,
            "strategy_name": option.get_strategy_name(),
            "intensity": option.intensity,
            "requires_clues": option.required_clues,
            "requires_secrets": option.required_secrets,
            "requires_contradictions": option.required_contradictions
        }

    def get_game_summary(self) -> Dict:
        return {
            "game_state": self.game_progress.current_state.value,
            "score": self.game_progress.score,
            "turn_count": self.turn_counter,
            "interrogations": self.game_progress.interrogation_count,
            "clues_found": self.game_progress.total_clues_discovered,
            "contradictions_exposed": self.game_progress.contradictions_exposed,
            "secrets_revealed": self.game_progress.secrets_revealed,
            "current_suspect": (
                self.current_suspect.get_status_summary()
                if self.current_suspect else None
            ),
            "emotional_state": (
                self.emotional_sink.get_current_summary()
                if self.emotional_sink else None
            )
        }

    def check_victory_condition(self) -> bool:
        if not self.current_suspect:
            return False

        if not self.current_suspect.is_guilty:
            return False

        if self.game_progress.current_state == GameState.CONFESSION:
            return True

        if self.current_suspect.has_confessed:
            return True

        all_secrets_revealed = len(self.current_suspect.revealed_secrets) >= len(
            self.current_suspect.profile.secret_details
        )
        major_contradictions_exposed = len(self.exposed_contradiction_ids) >= 2

        return all_secrets_revealed and major_contradictions_exposed

    def reset(self) -> None:
        self.game_progress = GameProgress()
        self.suspects.clear()
        self.clues.clear()
        self.dialogue_trees.clear()
        self.current_dialogue_tree = None
        self.current_node = None
        self.current_suspect = None
        self.emotional_sink = None
        self.clue_verifier.reset()
        self.dialogue_history.clear()
        self.turn_counter = 0
        self.available_clues_for_use.clear()
        self.revealed_secrets.clear()
        self.exposed_contradiction_ids.clear()
