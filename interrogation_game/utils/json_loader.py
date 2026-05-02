import json
import os
from typing import Dict, List, Any, Optional
from dataclasses import dataclass, asdict
from datetime import datetime


class DataValidationError(Exception):
    def __init__(self, message: str, field: str = "", value: Any = None):
        super().__init__(message)
        self.field = field
        self.value = value
        self.message = message


class JsonLoader:
    def __init__(self, base_path: str = ""):
        self.base_path = base_path

    def load_file(self, filename: str) -> Dict[str, Any]:
        filepath = os.path.join(self.base_path, filename) if self.base_path else filename

        if not os.path.exists(filepath):
            raise FileNotFoundError(f"文件不存在: {filepath}")

        try:
            with open(filepath, 'r', encoding='utf-8') as f:
                data = json.load(f)
            return data
        except json.JSONDecodeError as e:
            raise DataValidationError(f"JSON解析错误: {e}")
        except Exception as e:
            raise DataValidationError(f"文件读取错误: {e}")

    def load_suspects_data(self, filename: str = "suspects.json") -> List[Dict]:
        data = self.load_file(filename)
        suspects = data.get("suspects", [])

        for i, suspect in enumerate(suspects):
            self._validate_suspect(suspect, f"suspects[{i}]")

        return suspects

    def load_clues_data(self, filename: str = "clues.json") -> List[Dict]:
        data = self.load_file(filename)
        clues = data.get("clues", [])

        for i, clue in enumerate(clues):
            self._validate_clue(clue, f"clues[{i}]")

        return clues

    def load_dialogue_trees_data(self, filename: str = "dialogues.json") -> List[Dict]:
        data = self.load_file(filename)
        trees = data.get("dialogue_trees", [])

        for i, tree in enumerate(trees):
            self._validate_dialogue_tree(tree, f"dialogue_trees[{i}]")

        return trees

    def _validate_suspect(self, suspect: Dict, path: str) -> None:
        required_fields = ["id", "profile", "is_guilty"]
        for field in required_fields:
            if field not in suspect:
                raise DataValidationError(
                    f"缺少必需字段: {field}",
                    field=field,
                    value=suspect.get(field)
                )

        profile = suspect.get("profile", {})
        profile_required = ["name", "age", "occupation", "emotional_sensitivity"]
        for field in profile_required:
            if field not in profile:
                raise DataValidationError(
                    f"profile缺少必需字段: {field}",
                    field=f"{path}.profile.{field}",
                    value=profile.get(field)
                )

        emotional_sensitivity = profile.get("emotional_sensitivity", {})
        for strategy in ["pressure", "induction", "empathy"]:
            if strategy not in emotional_sensitivity:
                raise DataValidationError(
                    f"emotional_sensitivity缺少必需键: {strategy}",
                    field=f"{path}.profile.emotional_sensitivity.{strategy}",
                    value=emotional_sensitivity.get(strategy)
                )

    def _validate_clue(self, clue: Dict, path: str) -> None:
        required_fields = ["id", "title", "description", "clue_type", "reliability_score"]
        for field in required_fields:
            if field not in clue:
                raise DataValidationError(
                    f"缺少必需字段: {field}",
                    field=f"{path}.{field}",
                    value=clue.get(field)
                )

        reliability = clue.get("reliability_score", 0.5)
        if not (0 <= reliability <= 1):
            raise DataValidationError(
                f"reliability_score必须在0-1之间，当前值: {reliability}",
                field=f"{path}.reliability_score",
                value=reliability
            )

    def _validate_dialogue_tree(self, tree: Dict, path: str) -> None:
        required_fields = ["id", "nodes"]
        for field in required_fields:
            if field not in tree:
                raise DataValidationError(
                    f"缺少必需字段: {field}",
                    field=f"{path}.{field}",
                    value=tree.get(field)
                )

        nodes = tree.get("nodes", [])
        if not nodes:
            raise DataValidationError(
                "对话树必须至少包含一个节点",
                field=f"{path}.nodes",
                value=nodes
            )

        has_start_node = any(node.get("is_start_node", False) for node in nodes)
        if not has_start_node:
            raise DataValidationError(
                "对话树必须包含一个起始节点 (is_start_node: true)",
                field=f"{path}.nodes",
                value="缺少起始节点"
            )

        node_ids = set()
        for i, node in enumerate(nodes):
            node_id = node.get("id")
            if not node_id:
                raise DataValidationError(
                    f"节点[{i}]缺少id",
                    field=f"{path}.nodes[{i}].id",
                    value=node_id
                )
            if node_id in node_ids:
                raise DataValidationError(
                    f"重复的节点id: {node_id}",
                    field=f"{path}.nodes[{i}].id",
                    value=node_id
                )
            node_ids.add(node_id)

        for i, node in enumerate(nodes):
            if "options" in node:
                for j, option in enumerate(node["options"]):
                    next_node = option.get("next_node_id")
                    if next_node and next_node not in node_ids:
                        raise DataValidationError(
                            f"选项[{j}]引用了不存在的节点: {next_node}",
                            field=f"{path}.nodes[{i}].options[{j}].next_node_id",
                            value=next_node
                        )

    def save_game_data(self, data: Dict, filename: str) -> bool:
        filepath = os.path.join(self.base_path, filename) if self.base_path else filename

        try:
            with open(filepath, 'w', encoding='utf-8') as f:
                json.dump(data, f, ensure_ascii=False, indent=2, default=self._json_default)
            return True
        except Exception as e:
            print(f"保存文件错误: {e}")
            return False

    def _json_default(self, obj: Any) -> Any:
        if isinstance(obj, datetime):
            return obj.isoformat()
        if hasattr(obj, "__dict__"):
            return obj.__dict__
        return str(obj)

    def validate_all_data(self, suspects_file: str = "suspects.json",
                           clues_file: str = "clues.json",
                           dialogues_file: str = "dialogues.json") -> Dict[str, Any]:
        results = {
            "valid": True,
            "errors": [],
            "suspects_count": 0,
            "clues_count": 0,
            "dialogue_trees_count": 0
        }

        try:
            suspects = self.load_suspects_data(suspects_file)
            results["suspects_count"] = len(suspects)
        except DataValidationError as e:
            results["valid"] = False
            results["errors"].append({
                "file": suspects_file,
                "error": str(e),
                "field": e.field
            })
        except Exception as e:
            results["valid"] = False
            results["errors"].append({
                "file": suspects_file,
                "error": str(e)
            })

        try:
            clues = self.load_clues_data(clues_file)
            results["clues_count"] = len(clues)
        except DataValidationError as e:
            results["valid"] = False
            results["errors"].append({
                "file": clues_file,
                "error": str(e),
                "field": e.field
            })
        except Exception as e:
            results["valid"] = False
            results["errors"].append({
                "file": clues_file,
                "error": str(e)
            })

        try:
            dialogues = self.load_dialogue_trees_data(dialogues_file)
            results["dialogue_trees_count"] = len(dialogues)
        except DataValidationError as e:
            results["valid"] = False
            results["errors"].append({
                "file": dialogues_file,
                "error": str(e),
                "field": e.field
            })
        except Exception as e:
            results["valid"] = False
            results["errors"].append({
                "file": dialogues_file,
                "error": str(e)
            })

        return results
