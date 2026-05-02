import tkinter as tk
from tkinter import ttk
from typing import Dict, List, Optional, Callable, Any
from enum import Enum


class StrategyType(Enum):
    PRESSURE = "pressure"
    INDUCTION = "induction"
    EMPATHY = "empathy"


class DialogueButton(ttk.Button):
    STRATEGY_COLORS = {
        "pressure": ("#C0392B", "#E74C3C"),
        "induction": ("#2980B9", "#3498DB"),
        "empathy": ("#27AE60", "#2ECC71")
    }

    STRATEGY_ICONS = {
        "pressure": "⚔️",
        "induction": "🧠",
        "empathy": "💚"
    }

    def __init__(self, parent, option_data: Dict, command: Optional[Callable] = None, **kwargs):
        self.option_data = option_data
        self.strategy = option_data.get("strategy", "induction")
        self.option_id = option_data.get("id", "")

        self._original_colors = self.STRATEGY_COLORS.get(self.strategy, ("#555555", "#777777"))
        self._is_hovering = False

        style_name = f"Dialogue_{self.strategy}.TButton"
        self._create_style(style_name)

        button_text = self._format_button_text(option_data)

        super().__init__(
            parent,
            text=button_text,
            style=style_name,
            command=command,
            **kwargs
        )

        self.bind("<Enter>", self._on_enter)
        self.bind("<Leave>", self._on_leave)

    def _create_style(self, style_name: str) -> None:
        style = ttk.Style()

        bg_color, hover_color = self._original_colors

        style.configure(
            style_name,
            font=("Microsoft YaHei", 11, "bold"),
            padding=(15, 12),
            background=bg_color,
            foreground="white"
        )

        style.map(
            style_name,
            background=[
                ("active", hover_color),
                ("pressed", bg_color),
                ("disabled", "#999999")
            ],
            foreground=[
                ("disabled", "#CCCCCC")
            ]
        )

    def _format_button_text(self, option_data: Dict) -> str:
        strategy_icon = self.STRATEGY_ICONS.get(self.strategy, "💬")
        strategy_name = option_data.get("strategy_name", self.strategy)
        text = option_data.get("text", "")

        intensity = option_data.get("intensity", 0.5)
        intensity_indicator = self._get_intensity_indicator(intensity)

        return f"{strategy_icon} [{strategy_name}{intensity_indicator}]\n{text}"

    def _get_intensity_indicator(self, intensity: float) -> str:
        if intensity >= 0.8:
            return "++"
        elif intensity >= 0.6:
            return "+"
        elif intensity <= 0.3:
            return "-"
        return ""

    def _on_enter(self, event):
        self._is_hovering = True

    def _on_leave(self, event):
        self._is_hovering = False


class EmotionalIndicator(tk.Frame):
    EMOTION_COLORS = {
        "calm": "#3498DB",
        "nervous": "#F39C12",
        "anxious": "#E67E22",
        "angry": "#E74C3C",
        "fearful": "#9B59B6",
        "defiant": "#C0392B",
        "cooperative": "#27AE60",
        "shutdown": "#7F8C8D",
        "confessing": "#2ECC71"
    }

    EMOTION_NAMES = {
        "calm": "冷静",
        "nervous": "紧张",
        "anxious": "焦虑",
        "angry": "愤怒",
        "fearful": "恐惧",
        "defiant": "对抗",
        "cooperative": "配合",
        "shutdown": "关闭",
        "confessing": "坦白"
    }

    def __init__(self, parent, **kwargs):
        super().__init__(parent, **kwargs)

        self._emotional_state: str = "calm"
        self._pressure_level: float = 0.0
        self._trust_level: float = 50.0
        self._current_level: float = 0.0

        self._setup_ui()

    def _setup_ui(self) -> None:
        self.configure(bg="#2C3E50", padx=10, pady=10)

        state_frame = tk.Frame(self, bg="#34495E")
        state_frame.pack(fill=tk.X, pady=(0, 10))

        tk.Label(
            state_frame,
            text="情绪状态",
            font=("Microsoft YaHei", 10, "bold"),
            fg="#ECF0F1",
            bg="#34495E"
        ).pack(side=tk.LEFT)

        self._state_label = tk.Label(
            state_frame,
            text=self.EMOTION_NAMES.get(self._emotional_state, "未知"),
            font=("Microsoft YaHei", 12, "bold"),
            fg=self.EMOTION_COLORS.get(self._emotional_state, "#FFFFFF"),
            bg="#34495E"
        )
        self._state_label.pack(side=tk.RIGHT)

        bar_frame = tk.Frame(self, bg="#34495E", padx=5, pady=5)
        bar_frame.pack(fill=tk.X, pady=5)

        self._progress_canvas = tk.Canvas(
            bar_frame,
            height=40,
            bg="#2C3E50",
            highlightthickness=0
        )
        self._progress_canvas.pack(fill=tk.X)

        label_frame = tk.Frame(self, bg="#2C3E50")
        label_frame.pack(fill=tk.X, pady=(10, 0))

        for i, label_text in enumerate(["崩溃", "对抗", "中性", "配合", "坦白"]):
            label = tk.Label(
                label_frame,
                text=label_text,
                font=("Microsoft YaHei", 8),
                fg="#95A5A6",
                bg="#2C3E50"
            )
            label.pack(side=tk.LEFT, expand=True, fill=tk.X)

        metrics_frame = tk.Frame(self, bg="#34495E", padx=5, pady=5)
        metrics_frame.pack(fill=tk.X, pady=(10, 0))

        self._pressure_label = tk.Label(
            metrics_frame,
            text=f"压力: 0%",
            font=("Microsoft YaHei", 9),
            fg="#E74C3C",
            bg="#34495E"
        )
        self._pressure_label.pack(side=tk.LEFT, padx=5)

        self._trust_label = tk.Label(
            metrics_frame,
            text=f"信任: 50%",
            font=("Microsoft YaHei", 9),
            fg="#3498DB",
            bg="#34495E"
        )
        self._trust_label.pack(side=tk.RIGHT, padx=5)

    def update_state(self, emotional_state: str, pressure_level: float,
                     trust_level: float, current_level: float) -> None:
        self._emotional_state = emotional_state
        self._pressure_level = pressure_level
        self._trust_level = trust_level
        self._current_level = current_level

        self._update_display()

    def _update_display(self) -> None:
        emotion_name = self.EMOTION_NAMES.get(self._emotional_state, "未知")
        emotion_color = self.EMOTION_COLORS.get(self._emotional_state, "#FFFFFF")

        self._state_label.configure(
            text=emotion_name,
            fg=emotion_color
        )

        self._pressure_label.configure(text=f"压力: {int(self._pressure_level)}%")
        self._trust_label.configure(text=f"信任: {int(self._trust_level)}%")

        self._update_progress_bar()

    def _update_progress_bar(self) -> None:
        canvas = self._progress_canvas
        canvas.update_idletasks()
        width = canvas.winfo_width()
        height = canvas.winfo_height()

        if width <= 1:
            width = 300

        canvas.delete("all")

        canvas.create_rectangle(0, 0, width, height, fill="#2C3E50", outline="")

        for i in range(5):
            segment_x = (i / 5) * width
            colors = ["#E74C3C", "#E67E22", "#95A5A6", "#3498DB", "#27AE60"]
            canvas.create_rectangle(
                segment_x, 5,
                segment_x + width / 5, height - 5,
                fill=colors[i],
                outline="#2C3E50",
                width=2
            )

        normalized_level = (self._current_level + 100) / 200
        indicator_x = normalized_level * width

        canvas.create_polygon(
            indicator_x, height - 5,
            indicator_x - 8, height - 15,
            indicator_x + 8, height - 15,
            fill="#FFFFFF",
            outline=""
        )

        canvas.create_oval(
            indicator_x - 6, 2,
            indicator_x + 6, 14,
            fill="#FFFFFF",
            outline="#2C3E50",
            width=2
        )


class CluePanel(tk.LabelFrame):
    def __init__(self, parent, title: str = "案件线索", **kwargs):
        super().__init__(parent, text=title, font=("Microsoft YaHei", 11, "bold"), **kwargs)

        self._clues: List[Dict] = []
        self._exposed_contradictions: List[Dict] = []

        self._setup_ui()

    def _setup_ui(self) -> None:
        self.configure(padx=10, pady=10, bg="#ECF0F1")

        notebook = ttk.Notebook(self)
        notebook.pack(fill=tk.BOTH, expand=True)

        clues_frame = tk.Frame(notebook, bg="#FFFFFF")
        notebook.add(clues_frame, text="已掌握线索")

        self._clues_listbox = tk.Listbox(
            clues_frame,
            font=("Microsoft YaHei", 10),
            bg="#FFFFFF",
            fg="#2C3E50",
            selectbackground="#3498DB",
            selectforeground="#FFFFFF",
            activestyle="none"
        )
        self._clues_listbox.pack(fill=tk.BOTH, expand=True, padx=5, pady=5)

        scrollbar = ttk.Scrollbar(clues_frame, orient=tk.VERTICAL, command=self._clues_listbox.yview)
        scrollbar.pack(side=tk.RIGHT, fill=tk.Y)
        self._clues_listbox.configure(yscrollcommand=scrollbar.set)

        self._clues_listbox.bind('<<ListboxSelect>>', self._on_clue_select)

        contradiction_frame = tk.Frame(notebook, bg="#FFFFFF")
        notebook.add(contradiction_frame, text="证词漏洞")

        self._contradiction_listbox = tk.Listbox(
            contradiction_frame,
            font=("Microsoft YaHei", 10),
            bg="#FFFFFF",
            fg="#2C3E50",
            selectbackground="#E74C3C",
            selectforeground="#FFFFFF",
            activestyle="none"
        )
        self._contradiction_listbox.pack(fill=tk.BOTH, expand=True, padx=5, pady=5)

        scrollbar2 = ttk.Scrollbar(contradiction_frame, orient=tk.VERTICAL, command=self._contradiction_listbox.yview)
        scrollbar2.pack(side=tk.RIGHT, fill=tk.Y)
        self._contradiction_listbox.configure(yscrollcommand=scrollbar2.set)

        self._contradiction_listbox.bind('<<ListboxSelect>>', self._on_contradiction_select)

        detail_frame = tk.Frame(self, bg="#ECF0F1")
        detail_frame.pack(fill=tk.X, pady=(10, 0))

        self._detail_label = tk.Label(
            detail_frame,
            text="选择一个项目查看详情",
            font=("Microsoft YaHei", 9),
            fg="#7F8C8D",
            bg="#ECF0F1",
            wraplength=300,
            justify=tk.LEFT
        )
        self._detail_label.pack(anchor=tk.W)

    def update_clues(self, clues: List[Dict]) -> None:
        self._clues = clues
        self._refresh_clues_list()

    def update_contradictions(self, contradictions: List[Dict]) -> None:
        self._exposed_contradictions = contradictions
        self._refresh_contradictions_list()

    def _refresh_clues_list(self) -> None:
        self._clues_listbox.delete(0, tk.END)

        for clue in self._clues:
            reliability = clue.get("reliability", "一般可靠")
            title = clue.get("title", "未知线索")
            display_text = f"📎 {title} ({reliability})"
            self._clues_listbox.insert(tk.END, display_text)

    def _refresh_contradictions_list(self) -> None:
        self._contradiction_listbox.delete(0, tk.END)

        for contradiction in self._exposed_contradictions:
            severity = contradiction.get("severity_name", "未知")
            type_name = contradiction.get("type_name", "未知类型")
            desc = contradiction.get("description", "")[:30] + "..."
            display_text = f"⚠️ [{type_name}-{severity}] {desc}"
            self._contradiction_listbox.insert(tk.END, display_text)

    def _on_clue_select(self, event) -> None:
        selection = self._clues_listbox.curselection()
        if selection:
            index = selection[0]
            if 0 <= index < len(self._clues):
                clue = self._clues[index]
                detail = (
                    f"【{clue.get('title', '未知')}】\n"
                    f"类型: {clue.get('type', '未知')}\n"
                    f"可靠度: {clue.get('reliability', '未知')}\n"
                    f"发现地点: {clue.get('location', '未知')}\n"
                    f"发现者: {clue.get('discovered_by', '未知')}\n"
                    f"状态: {'已确认' if clue.get('is_confirmed') else '待确认'}"
                )
                self._detail_label.configure(text=detail, fg="#2C3E50")

    def _on_contradiction_select(self, event) -> None:
        selection = self._contradiction_listbox.curselection()
        if selection:
            index = selection[0]
            if 0 <= index < len(self._exposed_contradictions):
                contradiction = self._exposed_contradictions[index]
                evidence = "\n  - ".join(contradiction.get("evidence", []))
                detail = (
                    f"【{contradiction.get('type_name', '未知')}矛盾】\n"
                    f"严重程度: {contradiction.get('severity_name', '未知')}\n"
                    f"描述: {contradiction.get('description', '')}\n\n"
                    f"证据:\n  - {evidence if evidence else '暂无'}"
                )
                self._detail_label.configure(text=detail, fg="#E74C3C")

    def get_selected_contradiction(self) -> Optional[Dict]:
        selection = self._contradiction_listbox.curselection()
        if selection:
            index = selection[0]
            if 0 <= index < len(self._exposed_contradictions):
                return self._exposed_contradictions[index]
        return None


class ScrollingText(tk.Frame):
    def __init__(self, parent, **kwargs):
        super().__init__(parent, **kwargs)

        self._setup_ui()

    def _setup_ui(self) -> None:
        self.text_widget = tk.Text(
            self,
            font=("Microsoft YaHei", 11),
            bg="#F8F9FA",
            fg="#2C3E50",
            wrap=tk.WORD,
            state=tk.DISABLED,
            padx=10,
            pady=10,
            relief=tk.FLAT
        )
        self.text_widget.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)

        scrollbar = ttk.Scrollbar(self, orient=tk.VERTICAL, command=self.text_widget.yview)
        scrollbar.pack(side=tk.RIGHT, fill=tk.Y)

        self.text_widget.configure(yscrollcommand=scrollbar.set)

        self.text_widget.tag_configure("interrogator", foreground="#2980B9", font=("Microsoft YaHei", 11, "bold"))
        self.text_widget.tag_configure("suspect", foreground="#C0392B", font=("Microsoft YaHei", 11, "bold"))
        self.text_widget.tag_configure("system", foreground="#7F8C8D", font=("Microsoft YaHei", 10, "italic"))
        self.text_widget.tag_configure("highlight", background="#FFF9C4")
        self.text_widget.tag_configure("truth", foreground="#27AE60")
        self.text_widget.tag_configure("lie", foreground="#E74C3C")

    def add_message(self, speaker: str, text: str, tag: str = "system") -> None:
        self.text_widget.configure(state=tk.NORMAL)

        timestamp = self._get_timestamp()
        prefix = f"[{timestamp}] {speaker}:\n"

        self.text_widget.insert(tk.END, prefix, tag)
        self.text_widget.insert(tk.END, f"{text}\n\n")

        self.text_widget.see(tk.END)
        self.text_widget.configure(state=tk.DISABLED)

    def add_interrogator_message(self, text: str) -> None:
        self.add_message("审讯官", text, "interrogator")

    def add_suspect_message(self, text: str, is_truthful: bool = None) -> None:
        self.text_widget.configure(state=tk.NORMAL)

        timestamp = self._get_timestamp()
        prefix = f"[{timestamp}] 嫌疑人:\n"

        self.text_widget.insert(tk.END, prefix, "suspect")

        if is_truthful is True:
            self.text_widget.insert(tk.END, f"{text}\n\n", "truth")
        elif is_truthful is False:
            self.text_widget.insert(tk.END, f"{text}\n\n", "lie")
        else:
            self.text_widget.insert(tk.END, f"{text}\n\n")

        self.text_widget.see(tk.END)
        self.text_widget.configure(state=tk.DISABLED)

    def add_system_message(self, text: str) -> None:
        self.add_message("系统", text, "system")

    def clear(self) -> None:
        self.text_widget.configure(state=tk.NORMAL)
        self.text_widget.delete(1.0, tk.END)
        self.text_widget.configure(state=tk.DISABLED)

    def _get_timestamp(self) -> str:
        from datetime import datetime
        return datetime.now().strftime("%H:%M")
