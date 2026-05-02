import json
import os
from dataclasses import dataclass, asdict, field
from datetime import datetime
from typing import Dict, List, Any, Optional
from enum import Enum


class SaveSlot(Enum):
    SLOT_1 = "slot_1"
    SLOT_2 = "slot_2"
    SLOT_3 = "slot_3"
    AUTO = "auto"


@dataclass
class SaveGame:
    save_id: str
    save_name: str
    slot: str
    created_at: datetime
    modified_at: datetime
    play_time_seconds: int = 0
    game_state: str = ""
    score: int = 0
    turn_count: int = 0
    current_suspect_id: Optional[str] = None
    revealed_secrets: List[str] = field(default_factory=list)
    exposed_contradictions: List[str] = field(default_factory=list)
    dialogue_history: List[Dict] = field(default_factory=list)
    emotional_state: Optional[Dict] = None
    suspect_status: Optional[Dict] = None
    progress_data: Dict = field(default_factory=dict)

    def to_dict(self) -> Dict:
        data = asdict(self)
        data["created_at"] = self.created_at.isoformat()
        data["modified_at"] = self.modified_at.isoformat()
        return data

    @classmethod
    def from_dict(cls, data: Dict) -> 'SaveGame':
        created_at = datetime.fromisoformat(data["created_at"]) if "created_at" in data else datetime.now()
        modified_at = datetime.fromisoformat(data["modified_at"]) if "modified_at" in data else datetime.now()

        return cls(
            save_id=data.get("save_id", ""),
            save_name=data.get("save_name", "未命名存档"),
            slot=data.get("slot", SaveSlot.SLOT_1.value),
            created_at=created_at,
            modified_at=modified_at,
            play_time_seconds=data.get("play_time_seconds", 0),
            game_state=data.get("game_state", ""),
            score=data.get("score", 0),
            turn_count=data.get("turn_count", 0),
            current_suspect_id=data.get("current_suspect_id"),
            revealed_secrets=data.get("revealed_secrets", []),
            exposed_contradictions=data.get("exposed_contradictions", []),
            dialogue_history=data.get("dialogue_history", []),
            emotional_state=data.get("emotional_state"),
            suspect_status=data.get("suspect_status"),
            progress_data=data.get("progress_data", {})
        )

    def get_formatted_play_time(self) -> str:
        hours = self.play_time_seconds // 3600
        minutes = (self.play_time_seconds % 3600) // 60
        seconds = self.play_time_seconds % 60

        if hours > 0:
            return f"{hours}小时{minutes}分{seconds}秒"
        elif minutes > 0:
            return f"{minutes}分{seconds}秒"
        else:
            return f"{seconds}秒"

    def get_formatted_date(self) -> str:
        return self.modified_at.strftime("%Y-%m-%d %H:%M")


class GameStateManager:
    def __init__(self, save_directory: str = "saves"):
        self.save_directory = save_directory
        self._ensure_save_directory()
        self.current_save: Optional[SaveGame] = None

    def _ensure_save_directory(self) -> None:
        if not os.path.exists(self.save_directory):
            os.makedirs(self.save_directory, exist_ok=True)

    def _get_slot_filepath(self, slot: SaveSlot) -> str:
        return os.path.join(self.save_directory, f"{slot.value}.json")

    def create_new_save(self, slot: SaveSlot, save_name: str = "") -> SaveGame:
        now = datetime.now()
        save_id = f"save_{now.strftime('%Y%m%d_%H%M%S')}"

        if not save_name:
            save_name = f"存档 {now.strftime('%Y-%m-%d %H:%M')}"

        save_game = SaveGame(
            save_id=save_id,
            save_name=save_name,
            slot=slot.value,
            created_at=now,
            modified_at=now
        )

        return save_game

    def save_game(self, save_game: SaveGame) -> bool:
        try:
            save_game.modified_at = datetime.now()
            filepath = self._get_slot_filepath(SaveSlot(save_game.slot))

            with open(filepath, 'w', encoding='utf-8') as f:
                json.dump(save_game.to_dict(), f, ensure_ascii=False, indent=2)

            self.current_save = save_game
            return True

        except Exception as e:
            print(f"保存游戏错误: {e}")
            return False

    def load_game(self, slot: SaveSlot) -> Optional[SaveGame]:
        try:
            filepath = self._get_slot_filepath(slot)

            if not os.path.exists(filepath):
                return None

            with open(filepath, 'r', encoding='utf-8') as f:
                data = json.load(f)

            save_game = SaveGame.from_dict(data)
            self.current_save = save_game
            return save_game

        except Exception as e:
            print(f"加载游戏错误: {e}")
            return None

    def save_exists(self, slot: SaveSlot) -> bool:
        filepath = self._get_slot_filepath(slot)
        return os.path.exists(filepath)

    def get_save_info(self, slot: SaveSlot) -> Optional[Dict]:
        if not self.save_exists(slot):
            return None

        try:
            filepath = self._get_slot_filepath(slot)
            with open(filepath, 'r', encoding='utf-8') as f:
                data = json.load(f)

            save_game = SaveGame.from_dict(data)
            return {
                "slot": slot.value,
                "save_id": save_game.save_id,
                "save_name": save_game.save_name,
                "created_at": save_game.created_at.isoformat(),
                "modified_at": save_game.modified_at.isoformat(),
                "formatted_date": save_game.get_formatted_date(),
                "play_time": save_game.get_formatted_play_time(),
                "play_time_seconds": save_game.play_time_seconds,
                "score": save_game.score,
                "turn_count": save_game.turn_count,
                "game_state": save_game.game_state
            }

        except Exception:
            return None

    def get_all_save_infos(self) -> Dict[str, Optional[Dict]]:
        return {
            slot.value: self.get_save_info(slot)
            for slot in SaveSlot
        }

    def delete_save(self, slot: SaveSlot) -> bool:
        try:
            filepath = self._get_slot_filepath(slot)
            if os.path.exists(filepath):
                os.remove(filepath)
            if self.current_save and self.current_save.slot == slot.value:
                self.current_save = None
            return True
        except Exception as e:
            print(f"删除存档错误: {e}")
            return False

    def quick_save(self, game_data: Dict) -> bool:
        if self.current_save:
            save_game = self.current_save
        else:
            save_game = self.create_new_save(SaveSlot.AUTO, "自动存档")

        save_game.game_state = game_data.get("game_state", "")
        save_game.score = game_data.get("score", 0)
        save_game.turn_count = game_data.get("turn_count", 0)
        save_game.current_suspect_id = game_data.get("current_suspect_id")
        save_game.revealed_secrets = game_data.get("revealed_secrets", [])
        save_game.exposed_contradictions = game_data.get("exposed_contradictions", [])
        save_game.dialogue_history = game_data.get("dialogue_history", [])
        save_game.emotional_state = game_data.get("emotional_state")
        save_game.suspect_status = game_data.get("suspect_status")
        save_game.progress_data = game_data.get("progress_data", {})

        if "play_time_seconds" in game_data:
            save_game.play_time_seconds = game_data["play_time_seconds"]

        return self.save_game(save_game)

    def quick_load(self) -> Optional[SaveGame]:
        return self.load_game(SaveSlot.AUTO)

    def export_save_data(self, save_game: SaveGame) -> str:
        return json.dumps(save_game.to_dict(), ensure_ascii=False, indent=2)

    def import_save_data(self, json_str: str, slot: SaveSlot) -> Optional[SaveGame]:
        try:
            data = json.loads(json_str)
            save_game = SaveGame.from_dict(data)
            save_game.slot = slot.value

            if self.save_game(save_game):
                return save_game
            return None

        except Exception as e:
            print(f"导入存档错误: {e}")
            return None
