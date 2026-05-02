import tkinter as tk
from tkinter import ttk, messagebox
from typing import Dict, List, Optional, Callable, Any
from enum import Enum
import sys
import os

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from ui.widgets import DialogueButton, EmotionalIndicator, CluePanel, ScrollingText
from logic.interrogation_engine import InterrogationEngine, GameState
from utils.json_loader import JsonLoader


class GameScreen(Enum):
    MENU = "menu"
    SUSPECT_SELECT = "suspect_select"
    INTERROGATION = "interrogation"
    RESULT = "result"


class MainWindow(tk.Tk):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)

        self.title("心理博弈：审讯室")
        self.geometry("1400x900")
        self.minsize(1200, 800)
        self.configure(bg="#2C3E50")

        self.engine: Optional[InterrogationEngine] = None
        self.current_screen: GameScreen = GameScreen.MENU
        self.screens: Dict[GameScreen, tk.Frame] = {}

        self._setup_styles()
        self._create_menu_screen()
        self._create_suspect_select_screen()
        self._create_interrogation_screen()
        self._create_result_screen()

        self._show_screen(GameScreen.MENU)

        self.protocol("WM_DELETE_WINDOW", self._on_closing)

    def _setup_styles(self) -> None:
        style = ttk.Style()
        style.theme_use('clam')

        style.configure("Title.TLabel",
                        font=("Microsoft YaHei", 28, "bold"),
                        background="#2C3E50",
                        foreground="#ECF0F1")

        style.configure("Subtitle.TLabel",
                        font=("Microsoft YaHei", 14),
                        background="#2C3E50",
                        foreground="#95A5A6")

        style.configure("Menu.TButton",
                        font=("Microsoft YaHei", 14),
                        padding=(40, 15))

        style.configure("SuspectCard.TButton",
                        font=("Microsoft YaHei", 12),
                        padding=(20, 15))

        style.configure("Action.TButton",
                        font=("Microsoft YaHei", 11),
                        padding=(15, 8))

        style.configure("Status.TLabel",
                        font=("Microsoft YaHei", 10),
                        background="#34495E",
                        foreground="#ECF0F1")

        style.configure("Info.TLabel",
                        font=("Microsoft YaHei", 10),
                        background="#ECF0F1",
                        foreground="#2C3E50")

    def _create_menu_screen(self) -> None:
        frame = tk.Frame(self, bg="#2C3E50")
        frame.place(relx=0, rely=0, relwidth=1, relheight=1)
        self.screens[GameScreen.MENU] = frame

        title_frame = tk.Frame(frame, bg="#2C3E50")
        title_frame.pack(expand=True)

        ttk.Label(
            title_frame,
            text="心理博弈",
            style="Title.TLabel"
        ).pack(pady=(0, 10))

        ttk.Label(
            title_frame,
            text="审讯室",
            style="Subtitle.TLabel"
        ).pack(pady=(0, 40))

        ttk.Label(
            title_frame,
            text="你是一名经验丰富的审讯官。\n"
                 "通过不同的话术策略，攻破嫌疑人的心理防线。\n"
                 "注意：施压过度会导致拒不配合，过于温和则会被假口供欺骗。",
            font=("Microsoft YaHei", 12),
            background="#2C3E50",
            foreground="#BDC3C7",
            justify=tk.CENTER
        ).pack(pady=(0, 50))

        btn_frame = tk.Frame(title_frame, bg="#2C3E50")
        btn_frame.pack()

        ttk.Button(
            btn_frame,
            text="开始新游戏",
            style="Menu.TButton",
            command=self._start_new_game
        ).pack(pady=10)

        ttk.Button(
            btn_frame,
            text="加载存档",
            style="Menu.TButton",
            command=self._load_game
        ).pack(pady=10)

        ttk.Button(
            btn_frame,
            text="游戏说明",
            style="Menu.TButton",
            command=self._show_help
        ).pack(pady=10)

    def _create_suspect_select_screen(self) -> None:
        frame = tk.Frame(self, bg="#2C3E50")
        frame.place(relx=0, rely=0, relwidth=1, relheight=1)
        self.screens[GameScreen.SUSPECT_SELECT] = frame

        header_frame = tk.Frame(frame, bg="#34495E", padx=20, pady=15)
        header_frame.pack(fill=tk.X)

        ttk.Label(
            header_frame,
            text="选择审讯对象",
            font=("Microsoft YaHei", 18, "bold"),
            background="#34495E",
            foreground="#ECF0F1"
        ).pack(side=tk.LEFT)

        ttk.Button(
            header_frame,
            text="返回",
            style="Action.TButton",
            command=lambda: self._show_screen(GameScreen.MENU)
        ).pack(side=tk.RIGHT)

        self.suspect_container = tk.Frame(frame, bg="#2C3E50")
        self.suspect_container.pack(fill=tk.BOTH, expand=True, padx=40, pady=40)

    def _create_interrogation_screen(self) -> None:
        frame = tk.Frame(self, bg="#2C3E50")
        frame.place(relx=0, rely=0, relwidth=1, relheight=1)
        self.screens[GameScreen.INTERROGATION] = frame

        main_paned = tk.PanedWindow(frame, orient=tk.HORIZONTAL, bg="#2C3E50")
        main_paned.pack(fill=tk.BOTH, expand=True)

        left_frame = tk.Frame(main_paned, bg="#ECF0F1")
        main_paned.add(left_frame, minsize=800)

        right_frame = tk.Frame(main_paned, bg="#2C3E50")
        main_paned.add(right_frame, minsize=400)

        self._create_left_panel(left_frame)
        self._create_right_panel(right_frame)

    def _create_left_panel(self, parent: tk.Frame) -> None:
        header_frame = tk.Frame(parent, bg="#3498DB", padx=20, pady=12)
        header_frame.pack(fill=tk.X)

        self.suspect_name_label = ttk.Label(
            header_frame,
            text="审讯中: 未知嫌疑人",
            font=("Microsoft YaHei", 14, "bold"),
            background="#3498DB",
            foreground="#FFFFFF"
        )
        self.suspect_name_label.pack(side=tk.LEFT)

        btn_header_frame = tk.Frame(header_frame, bg="#3498DB")
        btn_header_frame.pack(side=tk.RIGHT)

        ttk.Button(
            btn_header_frame,
            text="快速保存",
            style="Action.TButton",
            command=self._quick_save
        ).pack(side=tk.LEFT, padx=5)

        ttk.Button(
            btn_header_frame,
            text="返回选择",
            style="Action.TButton",
            command=self._back_to_selection
        ).pack(side=tk.LEFT, padx=5)

        mid_frame = tk.Frame(parent, bg="#ECF0F1")
        mid_frame.pack(fill=tk.BOTH, expand=True)

        text_paned = tk.PanedWindow(mid_frame, orient=tk.VERTICAL, bg="#ECF0F1")
        text_paned.pack(fill=tk.BOTH, expand=True)

        upper_text_frame = tk.Frame(text_paned, bg="#ECF0F1")
        text_paned.add(upper_text_frame, minsize=300)

        self.dialogue_text = ScrollingText(upper_text_frame, bg="#ECF0F1")
        self.dialogue_text.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)

        lower_text_frame = tk.Frame(text_paned, bg="#ECF0F1")
        text_paned.add(lower_text_frame, minsize=150)

        hint_label = ttk.Label(
            lower_text_frame,
            text="策略建议",
            font=("Microsoft YaHei", 11, "bold"),
            background="#ECF0F1",
            foreground="#2C3E50"
        )
        hint_label.pack(anchor=tk.W, padx=10, pady=(10, 0))

        self.hint_text = tk.Text(
            lower_text_frame,
            font=("Microsoft YaHei", 10),
            bg="#F8F9FA",
            fg="#34495E",
            wrap=tk.WORD,
            height=5,
            padx=10,
            pady=5,
            relief=tk.FLAT
        )
        self.hint_text.pack(fill=tk.BOTH, expand=True, padx=10, pady=5)
        self.hint_text.insert(tk.END, "选择合适的话术策略与嫌疑人对话。观察其情绪反应，调整你的审讯方式。")
        self.hint_text.configure(state=tk.DISABLED)

        options_frame = tk.LabelFrame(
            parent,
            text="选择话术策略",
            font=("Microsoft YaHei", 12, "bold"),
            bg="#ECF0F1",
            fg="#2C3E50",
            padx=15,
            pady=10
        )
        options_frame.pack(fill=tk.X, padx=10, pady=10)

        self.options_container = tk.Frame(options_frame, bg="#ECF0F1")
        self.options_container.pack(fill=tk.X)

    def _create_right_panel(self, parent: tk.Frame) -> None:
        self.emotional_indicator = EmotionalIndicator(parent)
        self.emotional_indicator.pack(fill=tk.X, padx=10, pady=10)

        status_frame = tk.LabelFrame(
            parent,
            text="审讯状态",
            font=("Microsoft YaHei", 11, "bold"),
            bg="#34495E",
            fg="#ECF0F1",
            padx=10,
            pady=10
        )
        status_frame.pack(fill=tk.X, padx=10, pady=10)

        self.status_labels = {}
        status_items = [
            ("turn_count", "回合数: 0"),
            ("score", "得分: 0"),
            ("secrets", "发现秘密: 0"),
            ("contradictions", "暴露漏洞: 0")
        ]

        for key, text in status_items:
            label = ttk.Label(
                status_frame,
                text=text,
                style="Status.TLabel"
            )
            label.pack(anchor=tk.W, pady=2)
            self.status_labels[key] = label

        self.clue_panel = CluePanel(parent, title="案件信息")
        self.clue_panel.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)

        action_frame = tk.Frame(parent, bg="#34495E", padx=10, pady=10)
        action_frame.pack(fill=tk.X, padx=10, pady=10)

        ttk.Button(
            action_frame,
            text="使用漏洞对峙",
            style="Action.TButton",
            command=self._use_contradiction
        ).pack(fill=tk.X, pady=2)

        ttk.Button(
            action_frame,
            text="查看对话历史",
            style="Action.TButton",
            command=self._show_history
        ).pack(fill=tk.X, pady=2)

    def _create_result_screen(self) -> None:
        frame = tk.Frame(self, bg="#2C3E50")
        frame.place(relx=0, rely=0, relwidth=1, relheight=1)
        self.screens[GameScreen.RESULT] = frame

        result_container = tk.Frame(frame, bg="#2C3E50")
        result_container.pack(expand=True)

        self.result_title = ttk.Label(
            result_container,
            text="审讯结果",
            style="Title.TLabel"
        )
        self.result_title.pack(pady=(0, 20))

        self.result_message = tk.Text(
            result_container,
            font=("Microsoft YaHei", 12),
            bg="#34495E",
            fg="#ECF0F1",
            wrap=tk.WORD,
            width=60,
            height=8,
            padx=20,
            pady=20,
            relief=tk.FLAT
        )
        self.result_message.pack(pady=20)
        self.result_message.configure(state=tk.DISABLED)

        self.result_details = ttk.Label(
            result_container,
            text="",
            font=("Microsoft YaHei", 11),
            background="#2C3E50",
            foreground="#95A5A6",
            justify=tk.CENTER
        )
        self.result_details.pack(pady=20)

        btn_frame = tk.Frame(result_container, bg="#2C3E50")
        btn_frame.pack(pady=20)

        ttk.Button(
            btn_frame,
            text="重新开始",
            style="Menu.TButton",
            command=self._restart_game
        ).pack(side=tk.LEFT, padx=10)

        ttk.Button(
            btn_frame,
            text="返回主菜单",
            style="Menu.TButton",
            command=lambda: self._show_screen(GameScreen.MENU)
        ).pack(side=tk.LEFT, padx=10)

    def _show_screen(self, screen: GameScreen) -> None:
        self.current_screen = screen
        for s, frame in self.screens.items():
            if s == screen:
                frame.lift()
            else:
                frame.lower()

    def _start_new_game(self) -> None:
        try:
            config_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "config")
            loader = JsonLoader(base_path=config_path)

            suspects = loader.load_suspects_data()
            clues = loader.load_clues_data()
            dialogues = loader.load_dialogue_trees_data()

            self.engine = InterrogationEngine()
            self.engine.initialize_game(suspects, clues, dialogues)

            self._refresh_suspect_list()
            self._show_screen(GameScreen.SUSPECT_SELECT)

        except Exception as e:
            messagebox.showerror("错误", f"无法加载游戏数据: {str(e)}")

    def _refresh_suspect_list(self) -> None:
        for widget in self.suspect_container.winfo_children():
            widget.destroy()

        if not self.engine:
            return

        suspects = self.engine.get_suspects()

        canvas = tk.Canvas(self.suspect_container, bg="#2C3E50", highlightthickness=0)
        scrollbar = ttk.Scrollbar(self.suspect_container, orient="vertical", command=canvas.yview)
        scrollable_frame = tk.Frame(canvas, bg="#2C3E50")

        scrollable_frame.bind(
            "<Configure>",
            lambda e: canvas.configure(scrollregion=canvas.bbox("all"))
        )

        canvas.create_window((0, 0), window=scrollable_frame, anchor="nw")
        canvas.configure(yscrollcommand=scrollbar.set)

        canvas.pack(side="left", fill="both", expand=True)
        scrollbar.pack(side="right", fill="y")

        for i, suspect in enumerate(suspects):
            card_frame = tk.Frame(scrollable_frame, bg="#34495E", padx=20, pady=15)
            card_frame.pack(fill=tk.X, pady=10, padx=50)

            name_frame = tk.Frame(card_frame, bg="#34495E")
            name_frame.pack(fill=tk.X)

            tk.Label(
                name_frame,
                text=suspect.get("name", "未知"),
                font=("Microsoft YaHei", 16, "bold"),
                bg="#34495E",
                fg="#ECF0F1"
            ).pack(side=tk.LEFT)

            tk.Label(
                name_frame,
                text=f"{suspect.get('age', '?')}岁 | {suspect.get('occupation', '未知职业')}",
                font=("Microsoft YaHei", 10),
                bg="#34495E",
                fg="#95A5A6"
            ).pack(side=tk.RIGHT)

            info_frame = tk.Frame(card_frame, bg="#34495E")
            info_frame.pack(fill=tk.X, pady=10)

            info_text = f"与受害者关系: {suspect.get('profile', {}).get('relationship_to_victim', '未知')}"
            tk.Label(
                info_frame,
                text=info_text,
                font=("Microsoft YaHei", 10),
                bg="#34495E",
                fg="#BDC3C7"
            ).pack(anchor=tk.W)

            motive = suspect.get('profile', {}).get('motive', '暂不清楚')
            tk.Label(
                info_frame,
                text=f"动机分析: {motive}",
                font=("Microsoft YaHei", 10),
                bg="#34495E",
                fg="#E74C3C"
            ).pack(anchor=tk.W)

            btn_frame = tk.Frame(card_frame, bg="#34495E")
            btn_frame.pack(fill=tk.X, pady=(10, 0))

            suspect_id = suspect.get("name", str(i))
            ttk.Button(
                btn_frame,
                text="开始审讯",
                style="Action.TButton",
                command=lambda sid=suspect.get('id'): self._select_suspect(sid)
            ).pack(side=tk.RIGHT)

    def _select_suspect(self, suspect_id: str) -> None:
        if not self.engine:
            return

        result = self.engine.select_suspect(suspect_id)

        if not result.get("success"):
            messagebox.showerror("错误", result.get("error", "无法选择嫌疑人"))
            return

        suspect = result.get("suspect", {})
        self.suspect_name_label.configure(text=f"审讯中: {suspect.get('name', '未知')}")

        self.dialogue_text.clear()
        self.dialogue_text.add_system_message("审讯开始。请选择合适的话术策略与嫌疑人对话。")

        game_summary = self.engine.get_game_summary()
        self._update_emotional_display(game_summary.get("emotional_state"))
        self._update_status_display(game_summary)
        self._update_clue_display()
        self._update_options_display()

        self._show_screen(GameScreen.INTERROGATION)

    def _update_emotional_display(self, emotional_state: Optional[Dict]) -> None:
        if not emotional_state:
            return

        self.emotional_indicator.update_state(
            emotional_state=emotional_state.get("dominant_emotion", "calm"),
            pressure_level=emotional_state.get("pressure_level", 0),
            trust_level=emotional_state.get("trust_level", 50),
            current_level=emotional_state.get("current_level", 0)
        )

        hint = emotional_state.get("emotion_description", "")
        self.hint_text.configure(state=tk.NORMAL)
        self.hint_text.delete(1.0, tk.END)
        self.hint_text.insert(tk.END, hint)
        self.hint_text.configure(state=tk.DISABLED)

    def _update_status_display(self, game_summary: Dict) -> None:
        self.status_labels["turn_count"].configure(text=f"回合数: {game_summary.get('turn_count', 0)}")
        self.status_labels["score"].configure(text=f"得分: {game_summary.get('score', 0)}")
        self.status_labels["secrets"].configure(text=f"发现秘密: {game_summary.get('secrets_revealed', 0)}")
        self.status_labels["contradictions"].configure(
            text=f"暴露漏洞: {game_summary.get('contradictions_exposed', 0)}"
        )

    def _update_clue_display(self) -> None:
        if not self.engine:
            return

        clues = self.engine.get_clues()
        self.clue_panel.update_clues(clues)

        contradictions = self.engine.get_available_contradictions()
        self.clue_panel.update_contradictions(contradictions)

    def _update_options_display(self) -> None:
        for widget in self.options_container.winfo_children():
            widget.destroy()

        if not self.engine:
            return

        options = self.engine.get_available_options()

        if not options:
            ttk.Label(
                self.options_container,
                text="没有可用的选项",
                font=("Microsoft YaHei", 11),
                background="#ECF0F1",
                foreground="#7F8C8D"
            ).pack(pady=20)
            return

        for option in options:
            btn = DialogueButton(
                self.options_container,
                option_data=option,
                command=lambda oid=option.get("id"): self._select_option(oid)
            )
            btn.pack(fill=tk.X, pady=5)

    def _select_option(self, option_id: str) -> None:
        if not self.engine:
            return

        result = self.engine.select_option(option_id)

        if not result.get("success"):
            messagebox.showerror("错误", result.get("error", "操作失败"))
            return

        response = result.get("response", {})
        option_data = self._get_option_data(option_id)
        if option_data:
            self.dialogue_text.add_interrogator_message(option_data.get("text", ""))

        response_text = response.get("text", "")
        is_truthful = response.get("is_truthful")
        type_desc = response.get("type_description", "")

        if type_desc:
            display_text = f"{response_text} {type_desc}"
        else:
            display_text = response_text

        self.dialogue_text.add_suspect_message(display_text, is_truthful)

        reveals = response.get("reveals", [])
        if reveals:
            for secret in reveals:
                self.dialogue_text.add_system_message(f"【发现秘密】{secret}")

        game_state = result.get("game_state")
        if game_state == "confession":
            self._show_confession_result(result)
            return
        elif game_state == "failure":
            self._show_failure_result(result)
            return

        self._update_emotional_display(result.get("emotional_state"))
        self._update_status_display(self.engine.get_game_summary())
        self._update_clue_display()
        self._update_options_display()

    def _get_option_data(self, option_id: str) -> Optional[Dict]:
        if not self.engine:
            return None

        options = self.engine.get_available_options()
        for opt in options:
            if opt.get("id") == option_id:
                return opt
        return None

    def _use_contradiction(self) -> None:
        selected = self.clue_panel.get_selected_contradiction()
        if not selected:
            messagebox.showinfo("提示", "请先从证词漏洞列表中选择一个漏洞")
            return

        if not self.engine:
            return

        contradiction_id = selected.get("id", "")
        result = self.engine.expose_contradiction(contradiction_id)

        if not result.get("success"):
            messagebox.showerror("错误", result.get("error", "无法使用漏洞"))
            return

        self.dialogue_text.add_system_message(
            f"【对峙】你指出了证词中的漏洞：{selected.get('description', '')}"
        )

        messagebox.showinfo("成功", result.get("impact", "漏洞已被指出"))

        self._update_status_display(self.engine.get_game_summary())
        self._update_clue_display()

    def _show_confession_result(self, result: Dict) -> None:
        self.result_title.configure(text="审讯成功！", foreground="#27AE60")
        self.result_message.configure(state=tk.NORMAL)
        self.result_message.delete(1.0, tk.END)

        message = (
            "嫌疑人的心理防线已被攻破！\n\n"
            "在你的审讯策略下，嫌疑人终于坦白了罪行。\n"
            "正义得到了伸张。\n\n"
            f"最终得分: {self.engine.get_game_summary().get('score', 0)}"
        )
        self.result_message.insert(tk.END, message)
        self.result_message.configure(state=tk.DISABLED)

        details = f"用时回合: {self.engine.get_game_summary().get('turn_count', 0)} | " \
                  f"发现秘密: {self.engine.get_game_summary().get('secrets_revealed', 0)}"
        self.result_details.configure(text=details)

        self._show_screen(GameScreen.RESULT)

    def _show_failure_result(self, result: Dict) -> None:
        self.result_title.configure(text="审讯失败", foreground="#E74C3C")
        self.result_message.configure(state=tk.NORMAL)
        self.result_message.delete(1.0, tk.END)

        message = (
            "嫌疑人已完全关闭，不再回应任何问题。\n\n"
            "你的审讯策略过于激进，导致嫌疑人采取了对抗态度。\n"
            "下次审讯时请注意观察情绪反应，适时调整策略。\n\n"
            "记住：施压过度会导致拒不配合，过于温和则会被假口供欺骗。"
        )
        self.result_message.insert(tk.END, message)
        self.result_message.configure(state=tk.DISABLED)

        details = f"用时回合: {self.engine.get_game_summary().get('turn_count', 0)} | " \
                  f"得分: {self.engine.get_game_summary().get('score', 0)}"
        self.result_details.configure(text=details)

        self._show_screen(GameScreen.RESULT)

    def _quick_save(self) -> None:
        if not self.engine:
            messagebox.showinfo("提示", "没有可保存的游戏进度")
            return

        try:
            from utils.game_state_manager import GameStateManager, SaveSlot
            manager = GameStateManager()

            game_summary = self.engine.get_game_summary()
            save_data = {
                "game_state": game_summary.get("game_state", ""),
                "score": game_summary.get("score", 0),
                "turn_count": game_summary.get("turn_count", 0),
                "current_suspect_id": game_summary.get("current_suspect", {}).get("name"),
                "revealed_secrets": getattr(self.engine, 'revealed_secrets', []),
                "exposed_contradictions": getattr(self.engine, 'exposed_contradiction_ids', []),
                "dialogue_history": self.engine.get_dialogue_history(),
                "emotional_state": game_summary.get("emotional_state"),
                "suspect_status": game_summary.get("current_suspect")
            }

            if manager.quick_save(save_data):
                messagebox.showinfo("成功", "游戏已快速保存")
            else:
                messagebox.showerror("错误", "保存失败")

        except Exception as e:
            messagebox.showerror("错误", f"保存时出错: {str(e)}")

    def _load_game(self) -> None:
        try:
            from utils.game_state_manager import GameStateManager, SaveSlot
            manager = GameStateManager()

            save_info = manager.get_save_info(SaveSlot.AUTO)
            if not save_info:
                messagebox.showinfo("提示", "没有找到存档")
                return

            save = manager.load_game(SaveSlot.AUTO)
            if save:
                messagebox.showinfo(
                    "加载存档",
                    f"存档名称: {save.save_name}\n"
                    f"保存时间: {save.get_formatted_date()}\n"
                    f"游戏时间: {save.get_formatted_play_time()}\n"
                    f"得分: {save.score}"
                )

        except Exception as e:
            messagebox.showerror("错误", f"加载时出错: {str(e)}")

    def _back_to_selection(self) -> None:
        if messagebox.askyesno("确认", "返回嫌疑人选择界面？当前审讯进度将会丢失。"):
            self._show_screen(GameScreen.SUSPECT_SELECT)

    def _show_history(self) -> None:
        if not self.engine:
            return

        history = self.engine.get_dialogue_history()

        history_window = tk.Toplevel(self)
        history_window.title("对话历史")
        history_window.geometry("600x500")

        text_widget = tk.Text(
            history_window,
            font=("Microsoft YaHei", 10),
            bg="#FFFFFF",
            fg="#2C3E50",
            wrap=tk.WORD,
            padx=10,
            pady=10
        )
        text_widget.pack(fill=tk.BOTH, expand=True)

        for entry in history:
            speaker = entry.get("speaker", "未知")
            text = entry.get("text", "")
            turn = entry.get("turn", 0)

            text_widget.insert(tk.END, f"[回合{turn}] {speaker}:\n{text}\n\n")

        text_widget.configure(state=tk.DISABLED)

    def _show_help(self) -> None:
        help_text = """
【游戏说明】

你是一名经验丰富的审讯官，需要通过不同的话术策略攻破嫌疑人的心理防线。

【三种核心策略】

⚔️ 施压 (红色)
- 效果：快速提升压力，可能引发愤怒或恐惧
- 风险：施压过度会导致嫌疑人拒不配合
- 适用：嫌疑人开始焦虑、有恐惧迹象时

🧠 诱导 (蓝色)
- 效果：激发罪恶感，温和提升压力
- 风险：效果较慢，需要持续使用
- 适用：需要建立逻辑链条、引导嫌疑人思考时

💚 共情 (绿色)
- 效果：降低压力，建立信任
- 风险：过于温和可能被假口供欺骗
- 适用：嫌疑人愤怒、关闭时，需要缓和情绪

【情绪水槽机制】

观察右侧的情绪指示器：
- 左侧红色区域：对抗、关闭（危险）
- 右侧绿色区域：配合、坦白（目标）
- 中间区域：中性

【胜利条件】

1. 让嫌疑人心理防线崩溃，自动坦白
2. 或发现所有秘密并暴露关键证词漏洞

【失败条件】

- 嫌疑人完全关闭，不再回应任何问题

【技巧】

1. 观察情绪反应，适时调整策略
2. 发现证词漏洞后，在适当时机对峙
3. 平衡施压与共情，避免走向极端
        """

        help_window = tk.Toplevel(self)
        help_window.title("游戏说明")
        help_window.geometry("500x600")

        text_widget = tk.Text(
            help_window,
            font=("Microsoft YaHei", 10),
            bg="#2C3E50",
            fg="#ECF0F1",
            wrap=tk.WORD,
            padx=20,
            pady=20
        )
        text_widget.pack(fill=tk.BOTH, expand=True)
        text_widget.insert(tk.END, help_text)
        text_widget.configure(state=tk.DISABLED)

    def _restart_game(self) -> None:
        self._start_new_game()

    def _on_closing(self) -> None:
        if self.engine and self.current_screen == GameScreen.INTERROGATION:
            if messagebox.askyesno("确认退出", "是否保存当前进度？"):
                self._quick_save()
        self.destroy()


def run_game():
    app = MainWindow()
    app.mainloop()


if __name__ == "__main__":
    run_game()
