from dataclasses import dataclass, field
from enum import Enum
from typing import Dict, List, Optional, Callable
import math


class StrategyType(Enum):
    PRESSURE = "pressure"
    INDUCTION = "induction"
    EMPATHY = "empathy"


class EmotionalState(Enum):
    CALM = "calm"
    NERVOUS = "nervous"
    ANXIOUS = "anxious"
    ANGRY = "angry"
    FEARFUL = "fearful"
    DEFIANT = "defiant"
    COOPERATIVE = "cooperative"
    SHUTDOWN = "shutdown"
    CONFESSING = "confessing"


class EmotionalDimension(Enum):
    TENSION = "tension"
    GUILT = "guilt"
    FEAR = "fear"
    ANGER = "anger"
    TRUST = "trust"
    RESISTANCE = "resistance"


@dataclass
class EmotionalSink:
    max_capacity: float = 100.0
    min_capacity: float = -100.0
    current_level: float = 0.0
    pressure_level: float = 0.0
    trust_level: float = 50.0

    emotional_dimensions: Dict[str, float] = field(default_factory=lambda: {
        "tension": 30.0,
        "guilt": 0.0,
        "fear": 0.0,
        "anger": 0.0,
        "trust": 50.0,
        "resistance": 50.0
    })

    personality_modifiers: Dict[str, float] = field(default_factory=dict)
    strategy_history: List[Dict] = field(default_factory=list)
    emotional_thresholds: Dict[str, Dict] = field(default_factory=dict)

    def __post_init__(self):
        if not self.emotional_thresholds:
            self.emotional_thresholds = {
                "shutdown": {"min": -80.0, "direction": "lower"},
                "defiance": {"min": -40.0, "max": -10.0, "direction": "lower"},
                "confession": {"min": 60.0, "direction": "upper"},
                "cooperation": {"min": 30.0, "max": 60.0, "direction": "upper"}
            }

    def apply_strategy(self, strategy: StrategyType, intensity: float,
                       personality_sensitivity: Dict[str, float]) -> Dict:
        strategy_effects = self._calculate_strategy_effects(strategy, intensity, personality_sensitivity)
        self._update_emotional_state(strategy_effects)
        self._apply_decay()

        self.strategy_history.append({
            "strategy": strategy.value,
            "intensity": intensity,
            "effects": strategy_effects,
            "resulting_state": self.get_current_summary()
        })

        return strategy_effects

    def _calculate_strategy_effects(self, strategy: StrategyType, intensity: float,
                                     personality_sensitivity: Dict[str, float]) -> Dict:
        base_effects = {
            StrategyType.PRESSURE: {
                "tension_change": intensity * 1.5,
                "fear_change": intensity * 0.8,
                "anger_change": intensity * 1.2,
                "trust_change": -intensity * 0.5,
                "resistance_change": intensity * 0.6,
                "guilt_change": intensity * 0.3,
                "level_change": intensity * 0.4,
                "pressure_change": intensity * 1.0
            },
            StrategyType.INDUCTION: {
                "tension_change": intensity * 0.3,
                "fear_change": -intensity * 0.2,
                "anger_change": -intensity * 0.1,
                "trust_change": intensity * 0.5,
                "resistance_change": -intensity * 0.3,
                "guilt_change": intensity * 0.7,
                "level_change": intensity * 0.6,
                "pressure_change": intensity * 0.3
            },
            StrategyType.EMPATHY: {
                "tension_change": -intensity * 0.8,
                "fear_change": -intensity * 0.5,
                "anger_change": -intensity * 0.6,
                "trust_change": intensity * 1.0,
                "resistance_change": -intensity * 0.8,
                "guilt_change": intensity * 0.4,
                "level_change": intensity * 0.3,
                "pressure_change": -intensity * 0.2
            }
        }

        effects = base_effects.get(strategy, {}).copy()

        sensitivity = personality_sensitivity.get(strategy.value, 1.0)
        for key in effects:
            effects[key] *= sensitivity

        for dim_name, modifier in self.personality_modifiers.items():
            if key in effects:
                effects[key] *= modifier

        return effects

    def _update_emotional_state(self, effects: Dict) -> None:
        self.emotional_dimensions["tension"] = self._clamp_value(
            self.emotional_dimensions["tension"] + effects.get("tension_change", 0)
        )
        self.emotional_dimensions["fear"] = self._clamp_value(
            self.emotional_dimensions["fear"] + effects.get("fear_change", 0)
        )
        self.emotional_dimensions["anger"] = self._clamp_value(
            self.emotional_dimensions["anger"] + effects.get("anger_change", 0)
        )
        self.emotional_dimensions["trust"] = self._clamp_value(
            self.emotional_dimensions["trust"] + effects.get("trust_change", 0)
        )
        self.emotional_dimensions["resistance"] = self._clamp_value(
            self.emotional_dimensions["resistance"] + effects.get("resistance_change", 0)
        )
        self.emotional_dimensions["guilt"] = self._clamp_value(
            self.emotional_dimensions["guilt"] + effects.get("guilt_change", 0)
        )

        self.current_level = self._clamp_value(
            self.current_level + effects.get("level_change", 0)
        )
        self.pressure_level = self._clamp_value(
            self.pressure_level + effects.get("pressure_change", 0), 0, 100
        )
        self.trust_level = self.emotional_dimensions["trust"]

    def _apply_decay(self) -> None:
        decay_rate = 0.1
        for dim in self.emotional_dimensions:
            current = self.emotional_dimensions[dim]
            target = 50.0 if dim in ["trust", "resistance"] else 0.0
            self.emotional_dimensions[dim] = current + (target - current) * decay_rate

        self.pressure_level = self.pressure_level * (1 - decay_rate * 0.5)

    def _clamp_value(self, value: float, min_val: float = None, max_val: float = None) -> float:
        if min_val is None:
            min_val = self.min_capacity
        if max_val is None:
            max_val = self.max_capacity
        return max(min_val, min(max_val, value))

    def get_dominant_emotion(self) -> EmotionalState:
        if self.current_level <= self.emotional_thresholds["shutdown"]["min"]:
            return EmotionalState.SHUTDOWN

        if self.current_level >= self.emotional_thresholds["confession"]["min"]:
            return EmotionalState.CONFESSING

        if (self.current_level >= self.emotional_thresholds["cooperation"]["min"] and
                self.current_level < self.emotional_thresholds["cooperation"]["max"]):
            return EmotionalState.COOPERATIVE

        if (self.current_level >= self.emotional_thresholds["defiance"]["min"] and
                self.current_level < self.emotional_thresholds["defiance"]["max"]):
            return EmotionalState.DEFIANT

        tension = self.emotional_dimensions["tension"]
        anger = self.emotional_dimensions["anger"]
        fear = self.emotional_dimensions["fear"]

        if anger > 60 and anger > fear:
            return EmotionalState.ANGRY
        if fear > 60 and fear > anger:
            return EmotionalState.FEARFUL
        if tension > 50:
            return EmotionalState.ANXIOUS
        if tension > 25:
            return EmotionalState.NERVOUS

        return EmotionalState.CALM

    def get_emotion_description(self) -> str:
        state = self.get_dominant_emotion()
        descriptions = {
            EmotionalState.CALM: "嫌疑人看起来很冷静，似乎能够控制自己的情绪。",
            EmotionalState.NERVOUS: "嫌疑人开始显得有些紧张，可能在隐瞒什么。",
            EmotionalState.ANXIOUS: "嫌疑人非常焦虑，不断表现出不安的迹象。",
            EmotionalState.ANGRY: "嫌疑人变得愤怒，对审讯表现出敌意。",
            EmotionalState.FEARFUL: "嫌疑人似乎很害怕，可能在担心某些事情暴露。",
            EmotionalState.DEFIANT: "嫌疑人采取了对抗态度，拒绝配合。",
            EmotionalState.COOPERATIVE: "嫌疑人开始表现出合作意愿。",
            EmotionalState.SHUTDOWN: "嫌疑人完全关闭了，不再回应任何问题。",
            EmotionalState.CONFESSING: "嫌疑人的心理防线即将崩溃，可能会坦白。"
        }
        return descriptions.get(state, "嫌疑人的情绪状态不明。")

    def is_at_breaking_point(self) -> bool:
        return self.get_dominant_emotion() == EmotionalState.CONFESSING

    def is_shutdown(self) -> bool:
        return self.get_dominant_emotion() == EmotionalState.SHUTDOWN

    def get_strategy_recommendation(self) -> str:
        state = self.get_dominant_emotion()
        recommendations = {
            EmotionalState.CALM: "可以开始尝试使用诱导策略，慢慢建立信任。",
            EmotionalState.NERVOUS: "嫌疑人已经有些紧张，继续使用温和的策略可能会有收获。",
            EmotionalState.ANXIOUS: "嫌疑人非常焦虑，这可能是施加适当压力的好时机。",
            EmotionalState.ANGRY: "嫌疑人很愤怒，应该改用共情策略来缓和情绪。",
            EmotionalState.FEARFUL: "嫌疑人很害怕，共情和诱导可能会让他坦白。",
            EmotionalState.DEFIANT: "嫌疑人采取了对抗态度，暂时不要使用施压策略。",
            EmotionalState.COOPERATIVE: "嫌疑人正在合作，继续使用共情和诱导策略。",
            EmotionalState.SHUTDOWN: "嫌疑人已经关闭，需要改变策略或结束审讯。",
            EmotionalState.CONFESSING: "嫌疑人即将坦白，使用共情策略给予最后一击。"
        }
        return recommendations.get(state, "继续观察嫌疑人的反应。")

    def get_current_summary(self) -> Dict:
        return {
            "current_level": round(self.current_level, 2),
            "pressure_level": round(self.pressure_level, 2),
            "trust_level": round(self.trust_level, 2),
            "dominant_emotion": self.get_dominant_emotion().value,
            "emotion_description": self.get_emotion_description(),
            "emotional_dimensions": {k: round(v, 2) for k, v in self.emotional_dimensions.items()},
            "is_at_breaking_point": self.is_at_breaking_point(),
            "is_shutdown": self.is_shutdown()
        }

    def reset(self) -> None:
        self.current_level = 0.0
        self.pressure_level = 0.0
        self.trust_level = 50.0
        self.emotional_dimensions = {
            "tension": 30.0,
            "guilt": 0.0,
            "fear": 0.0,
            "anger": 0.0,
            "trust": 50.0,
            "resistance": 50.0
        }
        self.strategy_history.clear()
