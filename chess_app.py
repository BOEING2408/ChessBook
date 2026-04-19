#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
中国象棋棋谱应用 - 主窗口（完整对弈版）
"""
import os, sys, json
from datetime import date

from PyQt6.QtWidgets import (
    QMainWindow, QWidget, QHBoxLayout, QVBoxLayout,
    QListWidget, QListWidgetItem, QLabel, QPushButton,
    QTextEdit, QSplitter, QGroupBox, QSlider,
    QMessageBox, QFileDialog, QDialog, QDialogButtonBox,
    QLineEdit, QFormLayout, QStatusBar, QSizePolicy,
    QTabWidget, QFrame
)
from PyQt6.QtCore import Qt, QTimer, QUrl
from PyQt6.QtGui import QFont, QColor, QAction, QKeySequence
from PyQt6.QtMultimedia import QSoundEffect

from board_view import BoardView
from model import Game, GameLibrary
from builtin_games import BUILTIN_GAMES


# ═══════════════════════════════════════════════════════════════
# 样式表
# ═══════════════════════════════════════════════════════════════
STYLESHEET = """
QMainWindow, QWidget#centralWidget { background-color: #2B2B2B; }
QTabWidget::pane { border: 1px solid #555; background: #2B2B2B; }
QTabBar::tab {
    background: #3C3C3C; color: #CCCCCC;
    padding: 6px 16px; border: 1px solid #555;
    border-bottom: none; border-radius: 4px 4px 0 0;
}
QTabBar::tab:selected { background: #2B2B2B; color: #FFFFFF; border-bottom: 1px solid #2B2B2B; }
QTabBar::tab:hover { background: #4A4A4A; }
QGroupBox {
    color: #CCCCCC; border: 1px solid #555; border-radius: 6px;
    margin-top: 8px; padding-top: 8px; font-weight: bold;
}
QGroupBox::title { subcontrol-origin: margin; left: 10px; padding: 0 4px; }
QListWidget {
    background: #1E1E1E; color: #DDDDDD; border: 1px solid #444;
    border-radius: 4px; font-size: 13px; outline: none;
}
QListWidget::item { padding: 6px 8px; border-bottom: 1px solid #333; }
QListWidget::item:selected { background: #3A6EA5; color: #FFF; }
QListWidget::item:hover { background: #383838; }
QTextEdit {
    background: #1E1E1E; color: #CCCCCC; border: 1px solid #444;
    border-radius: 4px; font-size: 13px; padding: 4px;
}
QPushButton {
    background: #3C3C3C; color: #DDDDDD; border: 1px solid #555;
    border-radius: 5px; padding: 6px 14px; font-size: 13px;
}
QPushButton:hover { background: #4A4A4A; border-color: #777; }
QPushButton:pressed { background: #2A2A2A; }
QPushButton:disabled { color: #666; border-color: #444; }
QPushButton#btnNew  { background: #1A5C2A; color: #FFF; font-weight: bold; }
QPushButton#btnNew:hover  { background: #2A7A3A; }
QPushButton#btnPlay { background: #2E6E3E; color: #FFF; font-weight: bold; }
QPushButton#btnPlay:hover { background: #3A8A50; }
QPushButton#btnSave { background: #1A3A6A; color: #FFF; font-weight: bold; }
QPushButton#btnSave:hover { background: #2A5A9A; }
QPushButton#btnUndo { background: #5A3A1A; color: #FFF; }
QPushButton#btnUndo:hover { background: #7A5A2A; }
QLabel#labelTitle { color: #F0C060; font-size: 16px; font-weight: bold; padding: 4px 0; }
QLabel#labelInfo  { color: #AAAAAA; font-size: 12px; }
QLabel#labelStep  { color: #88CCFF; font-size: 13px; font-weight: bold; }
QLabel#labelTurn  { color: #FFDD44; font-size: 14px; font-weight: bold; padding: 2px 0; }
QStatusBar { background: #1E1E1E; color: #AAAAAA; font-size: 12px; }
QSlider::groove:horizontal { height: 4px; background: #444; border-radius: 2px; }
QSlider::handle:horizontal {
    background: #5588CC; width: 14px; height: 14px;
    margin: -5px 0; border-radius: 7px;
}
QSlider::sub-page:horizontal { background: #5588CC; border-radius: 2px; }
QSplitter::handle { background: #444; width: 3px; }
QScrollBar:vertical { background: #2B2B2B; width: 8px; }
QScrollBar::handle:vertical { background: #555; border-radius: 4px; min-height: 20px; }
QMenuBar { background: #1E1E1E; color: #CCCCCC; }
QMenuBar::item:selected { background: #3A6EA5; }
QMenu { background: #2B2B2B; color: #CCCCCC; border: 1px solid #555; }
QMenu::item:selected { background: #3A6EA5; }
QLineEdit {
    background: #1E1E1E; color: #CCCCCC; border: 1px solid #555;
    border-radius: 4px; padding: 4px 8px; font-size: 13px;
}
"""


# ═══════════════════════════════════════════════════════════════
# 棋步列表组件
# ═══════════════════════════════════════════════════════════════
class MoveListWidget(QListWidget):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setFont(QFont("Microsoft YaHei", 12))

    def populate(self, move_records, current_index: int):
        self.clear()
        for i, rec in enumerate(move_records):
            num = i + 1
            text = f"{num:>3}.  {rec.move_text}"
            item = QListWidgetItem(text)
            if num % 2 == 1:
                item.setForeground(QColor(0xFF, 0x99, 0x66))
            else:
                item.setForeground(QColor(0xAA, 0xDD, 0xFF))
            if i < current_index:
                item.setBackground(QColor(0x2A, 0x2A, 0x2A))
            self.addItem(item)
        if 0 < current_index <= self.count():
            self.setCurrentRow(current_index - 1)
            self.scrollToItem(self.currentItem())


# ═══════════════════════════════════════════════════════════════
# 新建棋谱对话框
# ═══════════════════════════════════════════════════════════════
class NewGameDialog(QDialog):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle("新建棋谱")
        self.setFixedSize(360, 220)
        self.setStyleSheet(STYLESHEET)

        layout = QVBoxLayout(self)
        form = QFormLayout()

        self.edit_title  = QLineEdit("新建棋谱")
        self.edit_event  = QLineEdit("")
        self.edit_date   = QLineEdit(str(date.today()))
        self.edit_opening= QLineEdit("")

        form.addRow("棋谱名称：", self.edit_title)
        form.addRow("赛事：",     self.edit_event)
        form.addRow("日期：",     self.edit_date)
        form.addRow("开局：",     self.edit_opening)
        layout.addLayout(form)

        buttons = QDialogButtonBox(
            QDialogButtonBox.StandardButton.Ok |
            QDialogButtonBox.StandardButton.Cancel
        )
        buttons.accepted.connect(self.accept)
        buttons.rejected.connect(self.reject)
        layout.addWidget(buttons)

    def get_data(self) -> dict:
        return {
            "title":   self.edit_title.text() or "新建棋谱",
            "event":   self.edit_event.text(),
            "date":    self.edit_date.text(),
            "opening": self.edit_opening.text(),
            "result":  "*",
            "moves":   [],
        }


# ═══════════════════════════════════════════════════════════════
# 音效管理器
# ═══════════════════════════════════════════════════════════════
class SoundManager:
    def __init__(self):
        self._sounds: dict = {}
        self._enabled = True
        assets_dir = os.path.join(os.path.dirname(os.path.abspath(__file__)), "assets")
        sound_files = {
            'move':    'move.wav',
            'capture': 'capture.wav',
            'check':   'check.wav',
            'win':     'win.wav',
            'invalid': 'invalid.wav',
        }
        for key, fname in sound_files.items():
            path = os.path.join(assets_dir, fname)
            if os.path.exists(path):
                effect = QSoundEffect()
                effect.setSource(QUrl.fromLocalFile(path))
                effect.setVolume(0.85)
                self._sounds[key] = effect

    def play(self, key: str):
        if not self._enabled:
            return
        effect = self._sounds.get(key)
        if effect:
            effect.play()

    def set_enabled(self, v: bool):
        self._enabled = v


# ═══════════════════════════════════════════════════════════════
# 主窗口
# ═══════════════════════════════════════════════════════════════
class MainWindow(QMainWindow):

    def __init__(self):
        super().__init__()
        self.setWindowTitle("象棋棋谱 - ChessBook")
        self.resize(1150, 740)
        self.setMinimumSize(860, 620)

        self._library = GameLibrary()
        self._game: Game = None
        self._sound = SoundManager()
        self._auto_play_timer = QTimer(self)
        self._auto_play_timer.setInterval(1200)
        self._auto_play_timer.timeout.connect(self._auto_step)

        self._load_builtin_games()
        self._build_ui()
        self.setStyleSheet(STYLESHEET)
        self._connect_signals()
        self._build_menu()

        if len(self._library) > 0:
            self._game_list.setCurrentRow(0)
            self._load_game(0)

    # ─── 数据加载 ─────────────────────────────────────────────────
    def _load_builtin_games(self):
        for g in BUILTIN_GAMES:
            self._library.load_from_dict(g)
        data_dir = os.path.join(os.path.dirname(os.path.abspath(__file__)), "data")
        if os.path.isdir(data_dir):
            for fname in sorted(os.listdir(data_dir)):
                if fname.endswith(".json"):
                    try:
                        self._library.load_from_file(os.path.join(data_dir, fname))
                    except Exception as e:
                        print(f"加载棋谱失败 {fname}: {e}")

    # ─── 界面构建 ─────────────────────────────────────────────────
    def _build_ui(self):
        central = QWidget()
        central.setObjectName("centralWidget")
        self.setCentralWidget(central)

        main_layout = QHBoxLayout(central)
        main_layout.setContentsMargins(8, 8, 8, 8)
        main_layout.setSpacing(8)

        splitter = QSplitter(Qt.Orientation.Horizontal)
        main_layout.addWidget(splitter)

        splitter.addWidget(self._build_left_panel())
        splitter.addWidget(self._build_center_panel())
        splitter.addWidget(self._build_right_panel())
        splitter.setSizes([220, 490, 320])
        splitter.setStretchFactor(0, 0)
        splitter.setStretchFactor(1, 1)
        splitter.setStretchFactor(2, 0)

        self._status_bar = QStatusBar()
        self.setStatusBar(self._status_bar)
        self._status_bar.showMessage("就绪")

    def _build_left_panel(self) -> QWidget:
        panel = QGroupBox("棋谱库")
        layout = QVBoxLayout(panel)
        layout.setContentsMargins(6, 14, 6, 6)
        layout.setSpacing(6)

        self._game_list = QListWidget()
        for i in range(len(self._library)):
            g = self._library.games[i]
            item = QListWidgetItem(g.get("title", f"棋谱 {i+1}"))
            item.setToolTip(f"开局：{g.get('opening','')}\n结果：{g.get('result','')}")
            self._game_list.addItem(item)
        layout.addWidget(self._game_list)

        btn_new  = QPushButton("♟  新建棋谱（对弈）")
        btn_new.setObjectName("btnNew")
        btn_open = QPushButton("📂  打开棋谱文件")
        btn_new.clicked.connect(self._new_game)
        btn_open.clicked.connect(self._open_file)
        layout.addWidget(btn_new)
        layout.addWidget(btn_open)
        return panel

    def _build_center_panel(self) -> QWidget:
        panel = QWidget()
        layout = QVBoxLayout(panel)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(4)

        self._label_title = QLabel("请选择棋谱")
        self._label_title.setObjectName("labelTitle")
        self._label_title.setAlignment(Qt.AlignmentFlag.AlignCenter)
        layout.addWidget(self._label_title)

        self._label_info = QLabel("")
        self._label_info.setObjectName("labelInfo")
        self._label_info.setAlignment(Qt.AlignmentFlag.AlignCenter)
        layout.addWidget(self._label_info)

        self._label_turn = QLabel("")
        self._label_turn.setObjectName("labelTurn")
        self._label_turn.setAlignment(Qt.AlignmentFlag.AlignCenter)
        layout.addWidget(self._label_turn)

        self._board_view = BoardView()
        self._board_view.setSizePolicy(
            QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Expanding)
        layout.addWidget(self._board_view, 1)

        self._slider = QSlider(Qt.Orientation.Horizontal)
        self._slider.setMinimum(0)
        self._slider.setMaximum(0)
        layout.addWidget(self._slider)

        self._label_step = QLabel("步数：0 / 0")
        self._label_step.setObjectName("labelStep")
        self._label_step.setAlignment(Qt.AlignmentFlag.AlignCenter)
        layout.addWidget(self._label_step)

        layout.addWidget(self._build_control_bar())
        return panel

    def _build_control_bar(self) -> QWidget:
        bar = QWidget()
        layout = QHBoxLayout(bar)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(6)

        self._btn_start = QPushButton("⏮")
        self._btn_prev  = QPushButton("◀")
        self._btn_play  = QPushButton("▶  自动播放")
        self._btn_play.setObjectName("btnPlay")
        self._btn_next  = QPushButton("▶")
        self._btn_end   = QPushButton("⏭")
        self._btn_undo  = QPushButton("↩  悔棋")
        self._btn_undo.setObjectName("btnUndo")
        self._btn_save  = QPushButton("💾  保存棋谱")
        self._btn_save.setObjectName("btnSave")

        for btn in [self._btn_start, self._btn_prev, self._btn_next, self._btn_end]:
            btn.setFixedWidth(50)
        self._btn_play.setMinimumWidth(110)
        self._btn_undo.setMinimumWidth(80)
        self._btn_save.setMinimumWidth(100)

        layout.addWidget(self._btn_start)
        layout.addWidget(self._btn_prev)
        layout.addStretch()
        layout.addWidget(self._btn_play)
        layout.addStretch()
        layout.addWidget(self._btn_next)
        layout.addWidget(self._btn_end)
        layout.addStretch()
        layout.addWidget(self._btn_undo)
        layout.addWidget(self._btn_save)
        return bar

    def _build_right_panel(self) -> QWidget:
        panel = QWidget()
        layout = QVBoxLayout(panel)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(6)

        move_group = QGroupBox("棋步记录")
        mg = QVBoxLayout(move_group)
        mg.setContentsMargins(6, 14, 6, 6)
        self._move_list = MoveListWidget()
        mg.addWidget(self._move_list)
        layout.addWidget(move_group, 2)

        comment_group = QGroupBox("注释 / 解说")
        cg = QVBoxLayout(comment_group)
        cg.setContentsMargins(6, 14, 6, 6)
        self._comment_edit = QTextEdit()
        self._comment_edit.setReadOnly(True)
        self._comment_edit.setMaximumHeight(130)
        cg.addWidget(self._comment_edit)
        layout.addWidget(comment_group, 0)

        info_group = QGroupBox("棋谱信息")
        ig = QVBoxLayout(info_group)
        ig.setContentsMargins(6, 14, 6, 6)
        self._info_text = QTextEdit()
        self._info_text.setReadOnly(True)
        self._info_text.setMaximumHeight(110)
        ig.addWidget(self._info_text)
        layout.addWidget(info_group, 0)
        return panel

    def _build_menu(self):
        mb = self.menuBar()
        file_menu = mb.addMenu("文件(&F)")
        act_new  = QAction("新建棋谱(&N)", self)
        act_new.setShortcut(QKeySequence.StandardKey.New)
        act_new.triggered.connect(self._new_game)
        act_open = QAction("打开棋谱(&O)", self)
        act_open.setShortcut(QKeySequence.StandardKey.Open)
        act_open.triggered.connect(self._open_file)
        act_save = QAction("保存棋谱(&S)", self)
        act_save.setShortcut(QKeySequence.StandardKey.Save)
        act_save.triggered.connect(self._save_game)
        act_quit = QAction("退出(&Q)", self)
        act_quit.setShortcut(QKeySequence.StandardKey.Quit)
        act_quit.triggered.connect(self.close)
        file_menu.addAction(act_new)
        file_menu.addAction(act_open)
        file_menu.addAction(act_save)
        file_menu.addSeparator()
        file_menu.addAction(act_quit)

        game_menu = mb.addMenu("对局(&G)")
        act_undo = QAction("悔棋(&U)", self)
        act_undo.setShortcut("Ctrl+Z")
        act_undo.triggered.connect(self._undo_move)
        game_menu.addAction(act_undo)

        help_menu = mb.addMenu("帮助(&H)")
        act_about = QAction("关于(&A)", self)
        act_about.triggered.connect(self._show_about)
        help_menu.addAction(act_about)

    # ─── 信号连接 ─────────────────────────────────────────────────
    def _connect_signals(self):
        self._game_list.currentRowChanged.connect(self._load_game)
        self._btn_start.clicked.connect(self._goto_start)
        self._btn_prev.clicked.connect(self._step_back)
        self._btn_next.clicked.connect(self._step_forward)
        self._btn_end.clicked.connect(self._goto_end)
        self._btn_play.clicked.connect(self._toggle_play)
        self._btn_undo.clicked.connect(self._undo_move)
        self._btn_save.clicked.connect(self._save_game)
        self._slider.valueChanged.connect(self._slider_changed)
        self._move_list.currentRowChanged.connect(self._move_list_clicked)
        self._board_view.piece_selected.connect(self._on_piece_selected)
        self._board_view.move_requested.connect(self._on_move_requested)

    # ─── 棋谱加载 ─────────────────────────────────────────────────
    def _load_game(self, index: int):
        if index < 0 or index >= len(self._library):
            return
        self._stop_auto_play()
        self._board_view.stop_check_flash()
        self._board_view.clear_selection()

        self._game = self._library.get_game(index, playback=True)
        g = self._library.games[index]

        self._label_title.setText(self._game.title)
        parts = []
        if self._game.event:  parts.append(f"赛事：{self._game.event}")
        if self._game.date:   parts.append(f"日期：{self._game.date}")
        if self._game.result: parts.append(f"结果：{self._game.result}")
        self._label_info.setText("    ".join(parts))

        info_html = ""
        if self._game.opening:     info_html += f"<b>开局：</b>{self._game.opening}<br>"
        if self._game.description: info_html += f"<b>说明：</b>{self._game.description}"
        self._info_text.setHtml(info_html)

        self._slider.setMaximum(self._game.total_moves)
        self._slider.setValue(0)
        self._refresh_ui()

    # ─── 新建棋谱（对弈模式） ─────────────────────────────────────
    def _new_game(self):
        dlg = NewGameDialog(self)
        if dlg.exec() != QDialog.DialogCode.Accepted:
            return
        self._stop_auto_play()
        self._board_view.stop_check_flash()
        self._board_view.clear_selection()

        data = dlg.get_data()
        self._game = Game(data, playback=False)
        self._game.state = Game.STATE_PLAYING

        self._label_title.setText(self._game.title)
        self._label_info.setText(f"日期：{self._game.date}")
        self._info_text.setHtml("<b>对弈模式</b> — 点击棋子选中，再点击目标格走子")

        self._slider.setMaximum(0)
        self._slider.setValue(0)
        self._game_list.clearSelection()
        self._refresh_ui()
        self._status_bar.showMessage("新局开始！红方先走。")

    # ─── 棋子选中 ─────────────────────────────────────────────────
    def _on_piece_selected(self, row: int, col: int):
        if not self._game or self._game.state != Game.STATE_PLAYING:
            return
        targets = self._game.get_legal_targets(row, col)
        if targets is not None:
            self._board_view.set_selection((row, col), targets)
        else:
            self._board_view.clear_selection()

    # ─── 走子请求 ─────────────────────────────────────────────────
    def _on_move_requested(self, fr: tuple, to: tuple):
        if not self._game or self._game.state != Game.STATE_PLAYING:
            return

        result = self._game.do_move(fr, to)
        if not result['ok']:
            self._sound.play('invalid')
            return

        self._board_view.stop_check_flash()

        # 播放音效
        if result['captured']:
            self._sound.play('capture')
        else:
            self._sound.play('move')

        # 更新棋步列表
        self._slider.setMaximum(self._game.total_moves)
        self._refresh_ui()

        # 将军处理
        if result['check'] and not result['game_over']:
            king = self._game.board.find_king(self._game.red_turn)
            if king:
                self._board_view.start_check_flash((king.row, king.col))
            self._sound.play('check')
            side = "红方" if self._game.red_turn else "黑方"
            self._status_bar.showMessage(f"将军！{side}被将军，请应将！")

        # 胜负处理
        if result['game_over']:
            self._sound.play('win')
            winner_name = "红方" if result['winner'] == 'red' else "黑方"
            QTimer.singleShot(600, lambda: self._show_game_over(winner_name))

    # ─── 胜负弹窗 ─────────────────────────────────────────────────
    def _show_game_over(self, winner_name: str):
        msg = QMessageBox(self)
        msg.setWindowTitle("对局结束")
        msg.setIcon(QMessageBox.Icon.Information)
        msg.setText(f"🎉  {winner_name} 获胜！")
        msg.setInformativeText("对局已结束。您可以保存棋谱，或新建一局继续对弈。")
        btn_save = msg.addButton("💾 保存棋谱", QMessageBox.ButtonRole.AcceptRole)
        btn_new  = msg.addButton("♟ 新建对局", QMessageBox.ButtonRole.ResetRole)
        msg.addButton("关闭", QMessageBox.ButtonRole.RejectRole)
        msg.setStyleSheet(STYLESHEET + "QMessageBox { background: #2B2B2B; color: #FFF; }"
                          "QLabel { color: #FFF; font-size: 14px; }")
        msg.exec()
        clicked = msg.clickedButton()
        if clicked == btn_save:
            self._save_game()
        elif clicked == btn_new:
            self._new_game()

    # ─── 悔棋 ─────────────────────────────────────────────────────
    def _undo_move(self):
        if not self._game:
            return
        if self._game.state == Game.STATE_PLAYING:
            if self._game.current_index == 0:
                self._status_bar.showMessage("已是初始局面，无法悔棋。")
                return
            self._game.step_backward()
            self._board_view.stop_check_flash()
            self._board_view.clear_selection()
            self._slider.setMaximum(self._game.total_moves)
            self._refresh_ui()
            self._status_bar.showMessage("悔棋成功。")
        elif self._game.is_playback:
            self._step_back()

    # ─── 保存棋谱 ─────────────────────────────────────────────────
    def _save_game(self):
        if not self._game:
            return
        default_name = self._game.title.replace(" ", "_") + ".json"
        path, _ = QFileDialog.getSaveFileName(
            self, "保存棋谱", default_name,
            "JSON 棋谱 (*.json);;所有文件 (*)"
        )
        if not path:
            return
        try:
            self._game.save_to_file(path)
            self._status_bar.showMessage(f"棋谱已保存：{path}")
            QMessageBox.information(self, "保存成功", f"棋谱已保存到：\n{path}")
        except Exception as e:
            QMessageBox.critical(self, "保存失败", f"无法保存棋谱：\n{e}")

    # ─── 打开文件 ─────────────────────────────────────────────────
    def _open_file(self):
        path, _ = QFileDialog.getOpenFileName(
            self, "打开棋谱文件", "",
            "JSON 棋谱 (*.json);;所有文件 (*)"
        )
        if not path:
            return
        try:
            old_count = len(self._library)
            self._library.load_from_file(path)
            for i in range(old_count, len(self._library)):
                g = self._library.games[i]
                self._game_list.addItem(QListWidgetItem(g.get("title", f"棋谱 {i+1}")))
            self._game_list.setCurrentRow(old_count)
            self._status_bar.showMessage(f"已加载：{path}")
        except Exception as e:
            QMessageBox.critical(self, "加载失败", f"无法加载棋谱文件：\n{e}")

    # ─── 回放控制 ─────────────────────────────────────────────────
    def _step_forward(self):
        if self._game and self._game.step_forward():
            self._sound.play('move')
            self._refresh_ui()

    def _step_back(self):
        if self._game and self._game.step_backward():
            self._refresh_ui()

    def _goto_start(self):
        if self._game:
            self._game.goto_start()
            self._refresh_ui()

    def _goto_end(self):
        if self._game:
            self._game.goto_end()
            self._refresh_ui()

    def _toggle_play(self):
        if self._auto_play_timer.isActive():
            self._stop_auto_play()
        else:
            if self._game and self._game.current_index >= self._game.total_moves:
                self._game.goto_start()
                self._refresh_ui()
            self._auto_play_timer.start()
            self._btn_play.setText("⏸  暂停")

    def _stop_auto_play(self):
        self._auto_play_timer.stop()
        self._btn_play.setText("▶  自动播放")

    def _auto_step(self):
        if self._game:
            if not self._game.step_forward():
                self._stop_auto_play()
            else:
                self._sound.play('move')
            self._refresh_ui()

    def _slider_changed(self, value: int):
        if self._game and value != self._game.current_index:
            self._game.goto(value)
            self._refresh_ui(update_slider=False)

    def _move_list_clicked(self, row: int):
        if self._game and row >= 0:
            target = row + 1
            if target != self._game.current_index:
                self._game.goto(target)
                self._refresh_ui(update_move_list=False)

    # ─── UI 刷新 ──────────────────────────────────────────────────
    def _refresh_ui(self, update_slider=True, update_move_list=True):
        if not self._game:
            return

        idx   = self._game.current_index
        total = self._game.total_moves
        is_playing = self._game.state == Game.STATE_PLAYING

        # 棋盘
        last_from = last_to = None
        if idx > 0:
            rec = self._game.move_records[idx-1]
            last_from, last_to = rec.fr, rec.to

        # 将军位置（用于持续显示，非闪烁）
        check_pos = None
        if is_playing and self._game.board.is_in_check(self._game.red_turn):
            king = self._game.board.find_king(self._game.red_turn)
            if king:
                check_pos = (king.row, king.col)

        self._board_view.set_board(
            self._game.board,
            last_from=last_from,
            last_to=last_to,
            check_king=check_pos,
            interactive=is_playing,
        )

        # 回合提示
        if is_playing:
            side = "🔴 红方走棋" if self._game.red_turn else "⚫ 黑方走棋"
            self._label_turn.setText(side)
        else:
            self._label_turn.setText("")

        # 步数
        self._label_step.setText(f"步数：{idx} / {total}")

        # 进度条
        if update_slider:
            self._slider.blockSignals(True)
            self._slider.setMaximum(total)
            self._slider.setValue(idx)
            self._slider.blockSignals(False)

        # 棋步列表
        if update_move_list:
            self._move_list.blockSignals(True)
            self._move_list.populate(self._game.move_records, idx)
            self._move_list.blockSignals(False)

        # 注释
        comment = self._game.current_move.comment if self._game.current_move else ""
        self._comment_edit.setPlainText(comment)

        # 按钮状态
        self._btn_start.setEnabled(idx > 0)
        self._btn_prev.setEnabled(idx > 0)
        self._btn_next.setEnabled(idx < total and not is_playing)
        self._btn_end.setEnabled(idx < total and not is_playing)
        self._btn_play.setEnabled(not is_playing)
        self._btn_undo.setEnabled(is_playing and idx > 0)

        # 状态栏
        if idx > 0:
            rec = self._game.move_records[idx-1]
            side = "红方" if idx % 2 == 1 else "黑方"
            self._status_bar.showMessage(f"第 {idx} 步：{side} {rec.move_text}")
        elif is_playing:
            self._status_bar.showMessage("新局开始！红方先走。")
        else:
            self._status_bar.showMessage("开局")

    # ─── 关于 ─────────────────────────────────────────────────────
    def _show_about(self):
        QMessageBox.about(
            self, "关于象棋棋谱",
            "<h2>象棋棋谱 ChessBook v2.0</h2>"
            "<p>支持功能：</p>"
            "<ul>"
            "<li>完整中国象棋规则（走子合法性验证）</li>"
            "<li>对弈模式：新建棋谱、点击走子、吃子</li>"
            "<li>将军检测与闪烁动画、音效</li>"
            "<li>胜负判定（将死 / 困毙）</li>"
            "<li>悔棋、保存棋谱（JSON 格式）</li>"
            "<li>内置 8 个经典棋谱回放</li>"
            "</ul>"
            "<p>快捷键：← → 前进/后退 | Home/End 跳转 | Space 自动播放 | Ctrl+Z 悔棋</p>"
        )

    # ─── 键盘快捷键 ───────────────────────────────────────────────
    def keyPressEvent(self, event):
        key = event.key()
        mod = event.modifiers()
        if key == Qt.Key.Key_Right:
            self._step_forward()
        elif key == Qt.Key.Key_Left:
            self._step_back()
        elif key == Qt.Key.Key_Home:
            self._goto_start()
        elif key == Qt.Key.Key_End:
            self._goto_end()
        elif key == Qt.Key.Key_Space:
            self._toggle_play()
        elif key == Qt.Key.Key_Z and mod == Qt.KeyboardModifier.ControlModifier:
            self._undo_move()
        else:
            super().keyPressEvent(event)
