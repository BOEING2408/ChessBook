#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
中国象棋棋谱应用 - 数据模型（完整规则引擎版）
包含：走子合法性验证、将军检测、胜负判定
"""
import json
import copy
from dataclasses import dataclass, field
from typing import Optional, List, Tuple, Dict


# ═══════════════════════════════════════════════════════════════
# 棋子定义
# ═══════════════════════════════════════════════════════════════
PIECE_NAMES = {
    'R_KING':   '帅', 'R_ADVISOR': '仕', 'R_BISHOP': '相',
    'R_KNIGHT': '马', 'R_ROOK':    '车', 'R_CANNON': '炮',
    'R_PAWN':   '兵',
    'B_KING':   '将', 'B_ADVISOR': '士', 'B_BISHOP': '象',
    'B_KNIGHT': '马', 'B_ROOK':    '车', 'B_CANNON': '炮',
    'B_PAWN':   '卒',
}

# 棋子类型（不含颜色前缀）
KING    = 'KING'
ADVISOR = 'ADVISOR'
BISHOP  = 'BISHOP'
KNIGHT  = 'KNIGHT'
ROOK    = 'ROOK'
CANNON  = 'CANNON'
PAWN    = 'PAWN'


@dataclass
class Piece:
    kind: str       # e.g. 'R_ROOK'
    row: int
    col: int

    @property
    def is_red(self) -> bool:
        return self.kind.startswith('R_')

    @property
    def piece_type(self) -> str:
        return self.kind[2:]   # 去掉 'R_' 或 'B_'

    @property
    def name(self) -> str:
        return PIECE_NAMES.get(self.kind, '?')

    def clone(self) -> 'Piece':
        return Piece(self.kind, self.row, self.col)


# ═══════════════════════════════════════════════════════════════
# 初始棋盘布局
# ═══════════════════════════════════════════════════════════════
INITIAL_BOARD = [
    (0, 0, 'B_ROOK'),   (0, 1, 'B_KNIGHT'), (0, 2, 'B_BISHOP'),
    (0, 3, 'B_ADVISOR'),(0, 4, 'B_KING'),   (0, 5, 'B_ADVISOR'),
    (0, 6, 'B_BISHOP'), (0, 7, 'B_KNIGHT'), (0, 8, 'B_ROOK'),
    (2, 1, 'B_CANNON'), (2, 7, 'B_CANNON'),
    (3, 0, 'B_PAWN'),   (3, 2, 'B_PAWN'),   (3, 4, 'B_PAWN'),
    (3, 6, 'B_PAWN'),   (3, 8, 'B_PAWN'),
    (6, 0, 'R_PAWN'),   (6, 2, 'R_PAWN'),   (6, 4, 'R_PAWN'),
    (6, 6, 'R_PAWN'),   (6, 8, 'R_PAWN'),
    (7, 1, 'R_CANNON'), (7, 7, 'R_CANNON'),
    (9, 0, 'R_ROOK'),   (9, 1, 'R_KNIGHT'), (9, 2, 'R_BISHOP'),
    (9, 3, 'R_ADVISOR'),(9, 4, 'R_KING'),   (9, 5, 'R_ADVISOR'),
    (9, 6, 'R_BISHOP'), (9, 7, 'R_KNIGHT'), (9, 8, 'R_ROOK'),
]


# ═══════════════════════════════════════════════════════════════
# 棋盘类
# ═══════════════════════════════════════════════════════════════
class Board:
    """棋盘状态与规则引擎"""

    def __init__(self, setup: bool = True):
        self.grid: List[List[Optional[Piece]]] = [
            [None] * 9 for _ in range(10)
        ]
        if setup:
            self._init_pieces()

    def _init_pieces(self):
        for row, col, kind in INITIAL_BOARD:
            p = Piece(kind, row, col)
            self.grid[row][col] = p

    # ── 基础访问 ────────────────────────────────────────────────
    def get(self, row: int, col: int) -> Optional[Piece]:
        if 0 <= row <= 9 and 0 <= col <= 8:
            return self.grid[row][col]
        return None

    def all_pieces(self) -> List[Piece]:
        return [p for row in self.grid for p in row if p]

    def find_king(self, is_red: bool) -> Optional[Piece]:
        kind = 'R_KING' if is_red else 'B_KING'
        for p in self.all_pieces():
            if p.kind == kind:
                return p
        return None

    # ── 执行/撤销走子 ───────────────────────────────────────────
    def apply_move(self, fr: Tuple[int,int], to: Tuple[int,int]) -> Optional[Piece]:
        r1, c1 = fr
        r2, c2 = to
        piece = self.grid[r1][c1]
        if not piece:
            return None
        captured = self.grid[r2][c2]
        self.grid[r2][c2] = piece
        self.grid[r1][c1] = None
        piece.row, piece.col = r2, c2
        return captured

    def undo_move(self, fr: Tuple[int,int], to: Tuple[int,int],
                  captured: Optional[Piece]):
        r1, c1 = fr
        r2, c2 = to
        piece = self.grid[r2][c2]
        self.grid[r1][c1] = piece
        self.grid[r2][c2] = captured
        if piece:
            piece.row, piece.col = r1, c1

    def clone(self) -> 'Board':
        b = Board(setup=False)
        for r in range(10):
            for c in range(9):
                p = self.grid[r][c]
                if p:
                    b.grid[r][c] = p.clone()
        return b

    # ═══════════════════════════════════════════════════════════
    # 走子合法性规则
    # ═══════════════════════════════════════════════════════════
    def legal_moves(self, piece: Piece) -> List[Tuple[int,int]]:
        """返回某棋子所有合法目标格（已过滤走后自将）"""
        raw = self._raw_moves(piece)
        result = []
        # 必须在循环外固定 fr，因为 apply_move 会修改 piece.row/col
        fr = (piece.row, piece.col)
        for to in raw:
            captured = self.apply_move(fr, to)
            in_check = self.is_in_check(piece.is_red)
            self.undo_move(fr, to, captured)
            if not in_check:
                result.append(to)
        return result

    def _raw_moves(self, piece: Piece) -> List[Tuple[int,int]]:
        """不考虑自将的原始可达格"""
        pt = piece.piece_type
        r, c = piece.row, piece.col
        red = piece.is_red

        if pt == ROOK:    return self._rook_moves(r, c, red)
        if pt == CANNON:  return self._cannon_moves(r, c, red)
        if pt == KNIGHT:  return self._knight_moves(r, c, red)
        if pt == BISHOP:  return self._bishop_moves(r, c, red)
        if pt == ADVISOR: return self._advisor_moves(r, c, red)
        if pt == KING:    return self._king_moves(r, c, red)
        if pt == PAWN:    return self._pawn_moves(r, c, red)
        return []

    def _enemy(self, r: int, c: int, is_red: bool) -> bool:
        p = self.get(r, c)
        return p is not None and p.is_red != is_red

    def _friendly(self, r: int, c: int, is_red: bool) -> bool:
        p = self.get(r, c)
        return p is not None and p.is_red == is_red

    def _empty(self, r: int, c: int) -> bool:
        return self.get(r, c) is None

    def _can_land(self, r: int, c: int, is_red: bool) -> bool:
        return 0 <= r <= 9 and 0 <= c <= 8 and not self._friendly(r, c, is_red)

    # ── 车 ──────────────────────────────────────────────────────
    def _rook_moves(self, r, c, red):
        moves = []
        for dr, dc in [(-1,0),(1,0),(0,-1),(0,1)]:
            nr, nc = r+dr, c+dc
            while 0 <= nr <= 9 and 0 <= nc <= 8:
                if self._empty(nr, nc):
                    moves.append((nr, nc))
                elif self._enemy(nr, nc, red):
                    moves.append((nr, nc))
                    break
                else:
                    break
                nr += dr; nc += dc
        return moves

    # ── 炮 ──────────────────────────────────────────────────────
    def _cannon_moves(self, r, c, red):
        moves = []
        for dr, dc in [(-1,0),(1,0),(0,-1),(0,1)]:
            nr, nc = r+dr, c+dc
            # 移动（空格）
            while 0 <= nr <= 9 and 0 <= nc <= 8 and self._empty(nr, nc):
                moves.append((nr, nc))
                nr += dr; nc += dc
            # 跳过炮架
            nr += dr; nc += dc
            while 0 <= nr <= 9 and 0 <= nc <= 8:
                if not self._empty(nr, nc):
                    if self._enemy(nr, nc, red):
                        moves.append((nr, nc))
                    break
                nr += dr; nc += dc
        return moves

    # ── 马 ──────────────────────────────────────────────────────
    def _knight_moves(self, r, c, red):
        moves = []
        # (腿方向, 落点偏移)
        steps = [
            ((-1,0), [(-2,-1),(-2,1)]),
            ((1,0),  [(2,-1),(2,1)]),
            ((0,-1), [(-1,-2),(1,-2)]),
            ((0,1),  [(-1,2),(1,2)]),
        ]
        for (lr,lc), targets in steps:
            if self._empty(r+lr, c+lc):
                for dr, dc in targets:
                    nr, nc = r+dr, c+dc
                    if self._can_land(nr, nc, red):
                        moves.append((nr, nc))
        return moves

    # ── 象/相 ────────────────────────────────────────────────────
    def _bishop_moves(self, r, c, red):
        moves = []
        half_board_min = 5 if red else 0
        half_board_max = 9 if red else 4
        for dr, dc in [(-2,-2),(-2,2),(2,-2),(2,2)]:
            nr, nc = r+dr, c+dc
            if not (0 <= nr <= 9 and 0 <= nc <= 8):
                continue
            if not (half_board_min <= nr <= half_board_max):
                continue
            # 象眼不能有棋子
            if self._empty(r+dr//2, c+dc//2) and self._can_land(nr, nc, red):
                moves.append((nr, nc))
        return moves

    # ── 士/仕 ────────────────────────────────────────────────────
    def _advisor_moves(self, r, c, red):
        moves = []
        palace_rows = range(7, 10) if red else range(0, 3)
        palace_cols = range(3, 6)
        for dr, dc in [(-1,-1),(-1,1),(1,-1),(1,1)]:
            nr, nc = r+dr, c+dc
            if nr in palace_rows and nc in palace_cols and self._can_land(nr, nc, red):
                moves.append((nr, nc))
        return moves

    # ── 将/帅 ────────────────────────────────────────────────────
    def _king_moves(self, r, c, red):
        moves = []
        palace_rows = range(7, 10) if red else range(0, 3)
        palace_cols = range(3, 6)
        for dr, dc in [(-1,0),(1,0),(0,-1),(0,1)]:
            nr, nc = r+dr, c+dc
            if nr in palace_rows and nc in palace_cols and self._can_land(nr, nc, red):
                moves.append((nr, nc))
        # 将帅对脸（飞将）检测：如果走到某格后两将对脸，不合法（在 legal_moves 里过滤）
        return moves

    # ── 兵/卒 ────────────────────────────────────────────────────
    def _pawn_moves(self, r, c, red):
        moves = []
        if red:
            # 红兵：向上（row 减小），过河后可左右
            forward = (-1, 0)
            sideways = [(0,-1),(0,1)]
            crossed = r <= 4   # 过河
        else:
            forward = (1, 0)
            sideways = [(0,-1),(0,1)]
            crossed = r >= 5
        # 前进
        nr, nc = r+forward[0], c+forward[1]
        if self._can_land(nr, nc, red):
            moves.append((nr, nc))
        # 过河后可左右
        if crossed:
            for dr, dc in sideways:
                nr, nc = r+dr, c+dc
                if self._can_land(nr, nc, red):
                    moves.append((nr, nc))
        return moves

    # ═══════════════════════════════════════════════════════════
    # 将军检测
    # ═══════════════════════════════════════════════════════════
    def is_in_check(self, is_red: bool) -> bool:
        """检测 is_red 方的将/帅是否被将军"""
        king = self.find_king(is_red)
        if not king:
            return True  # 将已被吃，视为被将军
        kr, kc = king.row, king.col

        # 检查所有敌方棋子是否能攻击到将
        for p in self.all_pieces():
            if p.is_red == is_red:
                continue
            raw = self._raw_moves(p)
            if (kr, kc) in raw:
                return True

        # 飞将检测：两将同列无间隔棋子
        enemy_king = self.find_king(not is_red)
        if enemy_king and enemy_king.col == kc:
            min_r = min(kr, enemy_king.row) + 1
            max_r = max(kr, enemy_king.row)
            if all(self._empty(rr, kc) for rr in range(min_r, max_r)):
                return True

        return False

    def has_any_legal_move(self, is_red: bool) -> bool:
        """检测 is_red 方是否有任何合法走法（用于判断将死/困毙）"""
        for p in self.all_pieces():
            if p.is_red == is_red:
                if self.legal_moves(p):
                    return True
        return False

    # ═══════════════════════════════════════════════════════════
    # 胜负判定
    # ═══════════════════════════════════════════════════════════
    def check_game_over(self, next_is_red: bool) -> Optional[str]:
        """
        在 next_is_red 方走棋之前调用。
        返回: 'red_win' / 'black_win' / None
        """
        if not self.has_any_legal_move(next_is_red):
            # 将死或困毙
            return 'black_win' if next_is_red else 'red_win'
        return None


# ═══════════════════════════════════════════════════════════════
# 走步记录
# ═══════════════════════════════════════════════════════════════
@dataclass
class MoveRecord:
    move_text: str
    fr: Tuple[int, int]
    to: Tuple[int, int]
    comment: str = ""
    captured: Optional[Piece] = field(default=None, repr=False)


# ═══════════════════════════════════════════════════════════════
# 中文棋谱记法生成
# ═══════════════════════════════════════════════════════════════
_COL_RED   = ['九','八','七','六','五','四','三','二','一']  # col 0..8 → 九..一
_COL_BLACK = ['1','2','3','4','5','6','7','8','9']

def _col_name(col: int, is_red: bool) -> str:
    if is_red:
        return _COL_RED[col]
    return _COL_BLACK[col]

def _row_diff_name(diff: int) -> str:
    return str(abs(diff))

def generate_move_text(piece: Piece, fr: Tuple[int,int], to: Tuple[int,int]) -> str:
    """生成中文棋谱记法，如 '炮二平五'"""
    r1, c1 = fr
    r2, c2 = to
    name = piece.name
    col_from = _col_name(c1, piece.is_red)

    dr = r2 - r1
    dc = c2 - c1

    if dr == 0:
        # 平移
        col_to = _col_name(c2, piece.is_red)
        return f"{name}{col_from}平{col_to}"
    else:
        # 进退
        if piece.is_red:
            direction = '进' if dr < 0 else '退'
        else:
            direction = '进' if dr > 0 else '退'

        # 马、象、仕：用目标列
        if piece.piece_type in (KNIGHT, BISHOP, ADVISOR):
            dest = _col_name(c2, piece.is_red)
        else:
            dest = _row_diff_name(dr)

        return f"{name}{col_from}{direction}{dest}"


# ═══════════════════════════════════════════════════════════════
# 对局管理（对弈模式）
# ═══════════════════════════════════════════════════════════════
class Game:
    """管理一局棋的完整状态（对弈 + 棋谱回放）"""

    # 游戏状态
    STATE_PLAYING  = 'playing'
    STATE_OVER     = 'over'
    STATE_PLAYBACK = 'playback'   # 纯回放模式（只读棋谱）

    def __init__(self, data: Optional[dict] = None, playback: bool = False):
        self.title: str = "新建棋谱"
        self.event: str = ""
        self.date: str = ""
        self.result: str = "*"
        self.description: str = ""
        self.opening: str = ""
        self.move_records: List[MoveRecord] = []

        # 对弈状态
        self.board = Board(setup=True)
        self.current_index: int = 0
        self._history: List[Optional[Piece]] = []
        self.red_turn: bool = True   # True = 红方走棋
        self.state: str = self.STATE_PLAYING
        self.winner: Optional[str] = None   # 'red' / 'black'

        if data:
            self._load_from_dict(data)
            if playback:
                self.state = self.STATE_PLAYBACK

    def _load_from_dict(self, data: dict):
        self.title = data.get("title", "未命名棋谱")
        self.event = data.get("event", "")
        self.date  = data.get("date", "")
        self.result = data.get("result", "*")
        self.description = data.get("description", "")
        self.opening = data.get("opening", "")
        raw_moves = data.get("moves", [])
        self.move_records = []
        for m in raw_moves:
            self.move_records.append(MoveRecord(
                move_text=m.get("move", ""),
                fr=tuple(m.get("from", [0,0])),
                to=tuple(m.get("to", [0,0])),
                comment=m.get("comment", ""),
            ))

    # ── 属性 ────────────────────────────────────────────────────
    @property
    def total_moves(self) -> int:
        return len(self.move_records)

    @property
    def current_move(self) -> Optional[MoveRecord]:
        if 0 < self.current_index <= self.total_moves:
            return self.move_records[self.current_index - 1]
        return None

    @property
    def is_playback(self) -> bool:
        return self.state == self.STATE_PLAYBACK

    # ── 对弈模式：执行走子 ──────────────────────────────────────
    def do_move(self, fr: Tuple[int,int], to: Tuple[int,int]) -> dict:
        """
        执行一步走子（对弈模式）。
        返回 dict: {
            'ok': bool,
            'captured': Piece or None,
            'check': bool,          # 走后是否将军对方
            'game_over': bool,
            'winner': 'red'/'black'/None,
            'move_text': str,
        }
        """
        result = {'ok': False, 'captured': None, 'check': False,
                  'game_over': False, 'winner': None, 'move_text': ''}

        if self.state != self.STATE_PLAYING:
            return result

        piece = self.board.get(fr[0], fr[1])
        if not piece:
            return result
        if piece.is_red != self.red_turn:
            return result

        legal = self.board.legal_moves(piece)
        if to not in legal:
            return result

        # 生成记法
        move_text = generate_move_text(piece, fr, to)

        # 执行
        captured = self.board.apply_move(fr, to)
        self._history.append(captured)

        # 截断后续棋谱（如果在回放中途走子）
        self.move_records = self.move_records[:self.current_index]
        rec = MoveRecord(move_text=move_text, fr=fr, to=to, captured=captured)
        self.move_records.append(rec)
        self.current_index += 1

        # 切换回合
        self.red_turn = not self.red_turn

        # 将军检测
        in_check = self.board.is_in_check(self.red_turn)
        result['check'] = in_check

        # 胜负判定
        over = self.board.check_game_over(self.red_turn)
        if over:
            self.state = self.STATE_OVER
            self.winner = 'red' if over == 'red_win' else 'black'
            self.result = '红胜' if self.winner == 'red' else '黑胜'
            result['game_over'] = True
            result['winner'] = self.winner

        result['ok'] = True
        result['captured'] = captured
        result['move_text'] = move_text
        return result

    # ── 回放模式：前进/后退 ─────────────────────────────────────
    def step_forward(self) -> bool:
        if self.current_index >= self.total_moves:
            return False
        rec = self.move_records[self.current_index]
        captured = self.board.apply_move(rec.fr, rec.to)
        rec.captured = captured
        self._history.append(captured)
        self.current_index += 1
        self.red_turn = not self.red_turn
        return True

    def step_backward(self) -> bool:
        if self.current_index <= 0:
            return False
        self.current_index -= 1
        rec = self.move_records[self.current_index]
        captured = self._history.pop() if self._history else None
        self.board.undo_move(rec.fr, rec.to, captured)
        self.red_turn = not self.red_turn
        return True

    def goto_start(self):
        while self.current_index > 0:
            self.step_backward()

    def goto_end(self):
        while self.current_index < self.total_moves:
            self.step_forward()

    def goto(self, index: int):
        if index < self.current_index:
            while self.current_index > index:
                self.step_backward()
        else:
            while self.current_index < index:
                self.step_forward()

    # ── 序列化为 JSON ────────────────────────────────────────────
    def to_dict(self) -> dict:
        return {
            "title": self.title,
            "event": self.event,
            "date": self.date,
            "result": self.result,
            "description": self.description,
            "opening": self.opening,
            "moves": [
                {
                    "move": rec.move_text,
                    "from": list(rec.fr),
                    "to": list(rec.to),
                    "comment": rec.comment,
                }
                for rec in self.move_records
            ]
        }

    def save_to_file(self, path: str):
        with open(path, 'w', encoding='utf-8') as f:
            json.dump(self.to_dict(), f, ensure_ascii=False, indent=2)

    # ── 合法目标格（供 UI 高亮） ─────────────────────────────────
    def get_legal_targets(self, row: int, col: int) -> List[Tuple[int,int]]:
        piece = self.board.get(row, col)
        if not piece:
            return []
        if self.state != self.STATE_PLAYING:
            return []
        if piece.is_red != self.red_turn:
            return []
        return self.board.legal_moves(piece)


# ═══════════════════════════════════════════════════════════════
# 棋谱库
# ═══════════════════════════════════════════════════════════════
class GameLibrary:
    def __init__(self):
        self.games: List[dict] = []

    def load_from_file(self, path: str):
        with open(path, 'r', encoding='utf-8') as f:
            data = json.load(f)
        if isinstance(data, list):
            self.games.extend(data)
        elif isinstance(data, dict):
            self.games.append(data)

    def load_from_dict(self, data: dict):
        self.games.append(data)

    def get_game(self, index: int, playback: bool = True) -> Game:
        return Game(self.games[index], playback=playback)

    def __len__(self):
        return len(self.games)
