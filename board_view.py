#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
中国象棋棋谱应用 - 棋盘绘制与交互组件
支持：点击选子、合法目标高亮、将军闪烁动画
"""
from PyQt6.QtWidgets import QWidget
from PyQt6.QtCore import Qt, QRect, QTimer, pyqtSignal
from PyQt6.QtGui import (
    QPainter, QPen, QBrush, QColor, QFont,
    QRadialGradient, QPainterPath
)
from model import Board, Piece
from typing import Optional, Tuple, List


# ─── 颜色主题 ────────────────────────────────────────────────────
COLOR_BOARD_BG    = QColor(0xF0, 0xD9, 0xA0)
COLOR_BOARD_LINE  = QColor(0x5A, 0x3E, 0x1B)
COLOR_BORDER      = QColor(0x8B, 0x69, 0x14)
COLOR_RED_GRAD_HI = QColor(0xFF, 0x88, 0x66)
COLOR_RED_GRAD_MID= QColor(0xCC, 0x22, 0x11)
COLOR_RED_GRAD_LO = QColor(0x88, 0x00, 0x00)
COLOR_BLK_GRAD_HI = QColor(0x66, 0x66, 0x66)
COLOR_BLK_GRAD_MID= QColor(0x22, 0x22, 0x22)
COLOR_BLK_GRAD_LO = QColor(0x00, 0x00, 0x00)
COLOR_SHADOW      = QColor(0, 0, 0, 55)
COLOR_SELECTED    = QColor(0xFF, 0xDD, 0x00, 200)   # 选中棋子
COLOR_LEGAL_DOT   = QColor(0x00, 0xCC, 0x55, 170)   # 合法目标点
COLOR_LAST_FROM   = QColor(0x88, 0xCC, 0xFF, 130)   # 上一步出发格
COLOR_LAST_TO     = QColor(0x44, 0xAA, 0xFF, 160)   # 上一步落点格
COLOR_CHECK_FLASH = QColor(0xFF, 0x22, 0x00, 200)   # 将军闪烁


class BoardView(QWidget):
    """棋盘绘制与交互组件"""

    # 信号：用户点击了一个走子（fr, to）
    move_requested = pyqtSignal(tuple, tuple)
    # 信号：用户选中了一个棋子（row, col）
    piece_selected = pyqtSignal(int, int)

    def __init__(self, parent=None):
        super().__init__(parent)
        self._board: Optional[Board] = None
        self._last_from: Optional[Tuple[int,int]] = None
        self._last_to:   Optional[Tuple[int,int]] = None
        self._selected:  Optional[Tuple[int,int]] = None   # 当前选中棋子坐标
        self._legal_targets: List[Tuple[int,int]] = []     # 合法目标格
        self._check_king: Optional[Tuple[int,int]] = None  # 被将军的将/帅坐标
        self._interactive: bool = False   # 是否允许交互（对弈模式）

        # 将军闪烁动画
        self._flash_timer = QTimer(self)
        self._flash_timer.setInterval(200)
        self._flash_timer.timeout.connect(self._on_flash_tick)
        self._flash_visible = True
        self._flash_count = 0

        self.setMinimumSize(400, 440)
        self.setCursor(Qt.CursorShape.ArrowCursor)

    # ─── 公开接口 ─────────────────────────────────────────────────
    def set_board(self, board: Board,
                  last_from: Optional[Tuple[int,int]] = None,
                  last_to:   Optional[Tuple[int,int]] = None,
                  check_king: Optional[Tuple[int,int]] = None,
                  interactive: bool = False):
        self._board = board
        self._last_from = last_from
        self._last_to   = last_to
        self._check_king = check_king
        self._interactive = interactive
        self.update()

    def set_selection(self, pos: Optional[Tuple[int,int]],
                      legal_targets: List[Tuple[int,int]]):
        self._selected = pos
        self._legal_targets = legal_targets
        self.update()

    def clear_selection(self):
        self._selected = None
        self._legal_targets = []
        self.update()

    def start_check_flash(self, king_pos: Tuple[int,int]):
        """启动将军闪烁动画"""
        self._check_king = king_pos
        self._flash_visible = True
        self._flash_count = 0
        self._flash_timer.start()

    def stop_check_flash(self):
        self._flash_timer.stop()
        self._flash_visible = True
        self._check_king = None
        self.update()

    def _on_flash_tick(self):
        self._flash_visible = not self._flash_visible
        self._flash_count += 1
        self.update()
        if self._flash_count >= 10:   # 闪烁 5 次后停止
            self._flash_timer.stop()
            self._flash_visible = True

    # ─── 坐标转换 ─────────────────────────────────────────────────
    def _cell_size(self) -> float:
        margin = 36
        cs_w = (self.width()  - margin * 2) / 8
        cs_h = (self.height() - margin * 2) / 9
        return min(cs_w, cs_h)

    def _origin(self) -> Tuple[float, float]:
        cs = self._cell_size()
        ox = (self.width()  - cs * 8) / 2
        oy = (self.height() - cs * 9) / 2
        return ox, oy

    def _cell_to_pixel(self, row: int, col: int) -> Tuple[float, float]:
        cs = self._cell_size()
        ox, oy = self._origin()
        return ox + col * cs, oy + row * cs

    def _pixel_to_cell(self, px: float, py: float) -> Optional[Tuple[int,int]]:
        cs = self._cell_size()
        ox, oy = self._origin()
        col = round((px - ox) / cs)
        row = round((py - oy) / cs)
        if 0 <= row <= 9 and 0 <= col <= 8:
            # 只在格点附近才算命中
            cx, cy = self._cell_to_pixel(row, col)
            if abs(px - cx) < cs * 0.5 and abs(py - cy) < cs * 0.5:
                return (row, col)
        return None

    # ─── 鼠标交互 ─────────────────────────────────────────────────
    def mousePressEvent(self, event):
        if not self._interactive or not self._board:
            return
        if event.button() != Qt.MouseButton.LeftButton:
            return

        pos = self._pixel_to_cell(event.position().x(), event.position().y())
        if pos is None:
            self.clear_selection()
            return

        row, col = pos

        # 如果点击的是合法目标格 → 发出走子信号
        if self._selected and pos in self._legal_targets:
            self.move_requested.emit(self._selected, pos)
            self.clear_selection()
            return

        # 如果点击了棋子 → 选中
        piece = self._board.get(row, col)
        if piece:
            self.piece_selected.emit(row, col)
        else:
            self.clear_selection()

    def mouseMoveEvent(self, event):
        if not self._interactive:
            return
        pos = self._pixel_to_cell(event.position().x(), event.position().y())
        if pos and (self._board and self._board.get(*pos) or pos in self._legal_targets):
            self.setCursor(Qt.CursorShape.PointingHandCursor)
        else:
            self.setCursor(Qt.CursorShape.ArrowCursor)

    # ─── 主绘制 ───────────────────────────────────────────────────
    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        self._draw_board_bg(painter)
        self._draw_grid(painter)
        self._draw_overlays(painter)
        if self._board:
            self._draw_pieces(painter)

    # ─── 棋盘背景 ─────────────────────────────────────────────────
    def _draw_board_bg(self, painter: QPainter):
        cs = self._cell_size()
        ox, oy = self._origin()
        margin = cs * 0.6
        outer = QRect(int(ox-margin), int(oy-margin),
                      int(cs*8+margin*2), int(cs*9+margin*2))
        painter.setBrush(QBrush(COLOR_BOARD_BG))
        painter.setPen(QPen(COLOR_BORDER, 3))
        painter.drawRoundedRect(outer, 6, 6)

    # ─── 棋盘线条 ─────────────────────────────────────────────────
    def _draw_grid(self, painter: QPainter):
        cs = self._cell_size()
        ox, oy = self._origin()
        pen = QPen(COLOR_BOARD_LINE, 1.2)
        painter.setPen(pen)

        for r in range(10):
            y = oy + r * cs
            painter.drawLine(int(ox), int(y), int(ox+8*cs), int(y))

        for c in range(9):
            x = ox + c * cs
            if c == 0 or c == 8:
                painter.drawLine(int(x), int(oy), int(x), int(oy+9*cs))
            else:
                painter.drawLine(int(x), int(oy), int(x), int(oy+4*cs))
                painter.drawLine(int(x), int(oy+5*cs), int(x), int(oy+9*cs))

        self._draw_river(painter, cs, ox, oy)
        self._draw_palace(painter, cs, ox, oy)
        self._draw_marks(painter, cs, ox, oy)

    def _draw_river(self, painter, cs, ox, oy):
        font = QFont("Microsoft YaHei", max(8, int(cs*0.28)))
        font.setBold(True)
        painter.setFont(font)
        painter.setPen(QPen(COLOR_BOARD_LINE, 1))
        yc = oy + 4.5 * cs
        painter.drawText(QRect(int(ox+cs*0.5), int(yc-cs*0.35),
                               int(cs*2.5), int(cs*0.7)),
                         Qt.AlignmentFlag.AlignCenter, "楚  河")
        painter.drawText(QRect(int(ox+cs*5), int(yc-cs*0.35),
                               int(cs*2.5), int(cs*0.7)),
                         Qt.AlignmentFlag.AlignCenter, "汉  界")

    def _draw_palace(self, painter, cs, ox, oy):
        pen = QPen(COLOR_BOARD_LINE, 1.2)
        painter.setPen(pen)
        painter.drawLine(int(ox+3*cs), int(oy),      int(ox+5*cs), int(oy+2*cs))
        painter.drawLine(int(ox+5*cs), int(oy),      int(ox+3*cs), int(oy+2*cs))
        painter.drawLine(int(ox+3*cs), int(oy+7*cs), int(ox+5*cs), int(oy+9*cs))
        painter.drawLine(int(ox+5*cs), int(oy+7*cs), int(ox+3*cs), int(oy+9*cs))

    def _draw_marks(self, painter, cs, ox, oy):
        positions = [(2,1),(2,7),(7,1),(7,7),
                     (3,0),(3,2),(3,4),(3,6),(3,8),
                     (6,0),(6,2),(6,4),(6,6),(6,8)]
        painter.setPen(QPen(COLOR_BOARD_LINE, 1.0))
        tick = cs * 0.12
        for r, c in positions:
            x = ox + c * cs
            y = oy + r * cs
            for dx, dy in [(-1,-1),(1,-1),(-1,1),(1,1)]:
                if (c==0 and dx==-1) or (c==8 and dx==1): continue
                if (r==0 and dy==-1) or (r==9 and dy==1): continue
                sx = x + dx*tick*0.5
                sy = y + dy*tick*0.5
                painter.drawLine(int(sx), int(sy), int(sx+dx*tick), int(sy))
                painter.drawLine(int(sx), int(sy), int(sx), int(sy+dy*tick))

    # ─── 叠加层（高亮、选中、合法目标、将军） ─────────────────────
    def _draw_overlays(self, painter: QPainter):
        cs = self._cell_size()
        r  = cs * 0.48

        # 上一步高亮
        for pos, color in [(self._last_from, COLOR_LAST_FROM),
                           (self._last_to,   COLOR_LAST_TO)]:
            if pos:
                x, y = self._cell_to_pixel(*pos)
                painter.setBrush(QBrush(color))
                painter.setPen(Qt.PenStyle.NoPen)
                painter.drawEllipse(int(x-r), int(y-r), int(r*2), int(r*2))

        # 选中棋子高亮（金色光环）
        if self._selected:
            x, y = self._cell_to_pixel(*self._selected)
            painter.setBrush(Qt.BrushStyle.NoBrush)
            painter.setPen(QPen(COLOR_SELECTED, max(2, cs*0.07)))
            painter.drawEllipse(int(x-r*1.1), int(y-r*1.1),
                                int(r*2.2), int(r*2.2))

        # 合法目标点（绿色圆点或圆环）
        for pos in self._legal_targets:
            x, y = self._cell_to_pixel(*pos)
            target_piece = self._board.get(*pos) if self._board else None
            if target_piece:
                # 可吃子：画红色圆环
                painter.setBrush(Qt.BrushStyle.NoBrush)
                painter.setPen(QPen(QColor(0xFF,0x44,0x00,180), max(2, cs*0.07)))
                painter.drawEllipse(int(x-r*1.05), int(y-r*1.05),
                                    int(r*2.1), int(r*2.1))
            else:
                # 空格：画绿色小圆点
                dot_r = r * 0.28
                painter.setBrush(QBrush(COLOR_LEGAL_DOT))
                painter.setPen(Qt.PenStyle.NoPen)
                painter.drawEllipse(int(x-dot_r), int(y-dot_r),
                                    int(dot_r*2), int(dot_r*2))

        # 将军闪烁
        if self._check_king and self._flash_visible:
            x, y = self._cell_to_pixel(*self._check_king)
            painter.setBrush(QBrush(COLOR_CHECK_FLASH))
            painter.setPen(Qt.PenStyle.NoPen)
            painter.drawEllipse(int(x-r*1.15), int(y-r*1.15),
                                int(r*2.3), int(r*2.3))

    # ─── 棋子绘制 ─────────────────────────────────────────────────
    def _draw_pieces(self, painter: QPainter):
        cs = self._cell_size()
        radius = cs * 0.44
        for piece in self._board.all_pieces():
            x, y = self._cell_to_pixel(piece.row, piece.col)
            self._draw_piece(painter, piece, x, y, radius)

    def _draw_piece(self, painter: QPainter, piece: Piece,
                    cx: float, cy: float, r: float):
        # 阴影
        painter.setBrush(QBrush(COLOR_SHADOW))
        painter.setPen(Qt.PenStyle.NoPen)
        painter.drawEllipse(int(cx-r+2), int(cy-r+2), int(r*2), int(r*2))

        # 主体渐变
        grad = QRadialGradient(cx-r*0.25, cy-r*0.25, r*1.2)
        if piece.is_red:
            grad.setColorAt(0.0, COLOR_RED_GRAD_HI)
            grad.setColorAt(0.5, COLOR_RED_GRAD_MID)
            grad.setColorAt(1.0, COLOR_RED_GRAD_LO)
            border = QColor(0x66, 0x00, 0x00)
        else:
            grad.setColorAt(0.0, COLOR_BLK_GRAD_HI)
            grad.setColorAt(0.5, COLOR_BLK_GRAD_MID)
            grad.setColorAt(1.0, COLOR_BLK_GRAD_LO)
            border = QColor(0x44, 0x44, 0x44)

        painter.setBrush(QBrush(grad))
        painter.setPen(QPen(border, max(1, r*0.06)))
        painter.drawEllipse(int(cx-r), int(cy-r), int(r*2), int(r*2))

        # 内圈
        ir = r * 0.82
        painter.setBrush(Qt.BrushStyle.NoBrush)
        painter.setPen(QPen(QColor(255,255,255,55), max(1, r*0.04)))
        painter.drawEllipse(int(cx-ir), int(cy-ir), int(ir*2), int(ir*2))

        # 文字
        font = QFont("Microsoft YaHei", max(8, int(r*1.0)))
        font.setBold(True)
        painter.setFont(font)
        painter.setPen(QPen(QColor(255,255,255,230)))
        painter.drawText(QRect(int(cx-r), int(cy-r), int(r*2), int(r*2)),
                         Qt.AlignmentFlag.AlignCenter, piece.name)
