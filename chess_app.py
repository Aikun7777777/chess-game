#!/usr/bin/env python3
"""International Chess - Native macOS App with AI Opponent"""
import tkinter as tk
from tkinter import ttk
import copy
import random

# ─── Chess Engine ───────────────────────────────────────────

INITIAL_BOARD = [
    ['br','bn','bb','bq','bk','bb','bn','br'],
    ['bp','bp','bp','bp','bp','bp','bp','bp'],
    [None]*8, [None]*8, [None]*8, [None]*8,
    ['wp','wp','wp','wp','wp','wp','wp','wp'],
    ['wr','wn','wb','wq','wk','wb','wn','wr'],
]

GLYPH = {
    'wk':'♔','wq':'♕','wr':'♖','wb':'♗','wn':'♘','wp':'♙',
    'bk':'♚','bq':'♛','br':'♜','bb':'♝','bn':'♞','bp':'♟',
}

def piece_color(p):
    return 'white' if p and p[0] == 'w' else 'black' if p else None

def opposite(c):
    return 'black' if c == 'white' else 'white'

def in_bounds(r, c):
    return 0 <= r < 8 and 0 <= c < 8

# Piece values
PIECE_VAL = {'p': 100, 'n': 320, 'b': 330, 'r': 500, 'q': 900, 'k': 20000}

# Piece-square tables (from white's perspective; flip for black)
# Bonus for each piece type on each square [row][col]
PST = {
    'p': [
        [0,  0,  0,  0,  0,  0,  0,  0],
        [50, 50, 50, 50, 50, 50, 50, 50],
        [10, 10, 20, 30, 30, 20, 10, 10],
        [5,  5, 10, 25, 25, 10,  5,  5],
        [0,  0,  0, 20, 20,  0,  0,  0],
        [5, -5,-10,  0,  0,-10, -5,  5],
        [5, 10, 10,-20,-20, 10, 10,  5],
        [0,  0,  0,  0,  0,  0,  0,  0],
    ],
    'n': [
        [-50,-40,-30,-30,-30,-30,-40,-50],
        [-40,-20,  0,  0,  0,  0,-20,-40],
        [-30,  0, 10, 15, 15, 10,  0,-30],
        [-30,  5, 15, 20, 20, 15,  5,-30],
        [-30,  0, 15, 20, 20, 15,  0,-30],
        [-30,  5, 10, 15, 15, 10,  5,-30],
        [-40,-20,  0,  5,  5,  0,-20,-40],
        [-50,-40,-30,-30,-30,-30,-40,-50],
    ],
    'b': [
        [-20,-10,-10,-10,-10,-10,-10,-20],
        [-10,  0,  0,  0,  0,  0,  0,-10],
        [-10,  0, 10, 10, 10, 10,  0,-10],
        [-10,  5,  5, 10, 10,  5,  5,-10],
        [-10,  0, 10, 10, 10, 10,  0,-10],
        [-10, 10, 10, 10, 10, 10, 10,-10],
        [-10,  5,  0,  0,  0,  0,  5,-10],
        [-20,-10,-10,-10,-10,-10,-10,-20],
    ],
    'r': [
        [0,  0,  0,  0,  0,  0,  0,  0],
        [5, 10, 10, 10, 10, 10, 10,  5],
        [-5,  0,  0,  0,  0,  0,  0, -5],
        [-5,  0,  0,  0,  0,  0,  0, -5],
        [-5,  0,  0,  0,  0,  0,  0, -5],
        [-5,  0,  0,  0,  0,  0,  0, -5],
        [-5,  0,  0,  0,  0,  0,  0, -5],
        [0,  0,  0,  5,  5,  0,  0,  0],
    ],
    'q': [
        [-20,-10,-10, -5, -5,-10,-10,-20],
        [-10,  0,  0,  0,  0,  0,  0,-10],
        [-10,  0,  5,  5,  5,  5,  0,-10],
        [-5,  0,  5,  5,  5,  5,  0, -5],
        [0,  0,  5,  5,  5,  5,  0, -5],
        [-10,  5,  5,  5,  5,  5,  0,-10],
        [-10,  0,  5,  0,  0,  0,  0,-10],
        [-20,-10,-10, -5, -5,-10,-10,-20],
    ],
    'k': [  # King middle-game PST
        [-30,-40,-40,-50,-50,-40,-40,-30],
        [-30,-40,-40,-50,-50,-40,-40,-30],
        [-30,-40,-40,-50,-50,-40,-40,-30],
        [-30,-40,-40,-50,-50,-40,-40,-30],
        [-20,-30,-30,-40,-40,-30,-30,-20],
        [-10,-20,-20,-20,-20,-20,-20,-10],
        [20, 20,  0,  0,  0,  0, 20, 20],
        [20, 30, 10,  0,  0, 10, 30, 20],
    ],
}

class ChessEngine:
    def __init__(self):
        self.reset()

    def reset(self):
        self.board = copy.deepcopy(INITIAL_BOARD)
        self.turn = 'white'
        self.castling = {'K': True, 'Q': True, 'k': True, 'q': True}
        self.ep_target = None
        self.move_history = []
        self.move_notations = []
        self.captured_white = []
        self.captured_black = []
        self.last_from = None
        self.last_to = None
        self.game_over = False
        self.result_msg = ''

    def _sq_attacked(self, r, c, by_color, brd=None):
        b = brd or self.board
        for dr, dc in [(-2,-1),(-2,1),(-1,-2),(-1,2),(1,-2),(1,2),(2,-1),(2,1)]:
            nr, nc = r+dr, c+dc
            if in_bounds(nr,nc) and b[nr][nc] and piece_color(b[nr][nc]) == by_color and b[nr][nc][1] == 'n':
                return True
        for dr in (-1,0,1):
            for dc in (-1,0,1):
                if dr == 0 and dc == 0: continue
                nr, nc = r+dr, c+dc
                if in_bounds(nr,nc) and b[nr][nc] and piece_color(b[nr][nc]) == by_color and b[nr][nc][1] == 'k':
                    return True
        pd = -1 if by_color == 'white' else 1
        for dc in (-1, 1):
            nr, nc = r+pd, c+dc
            if in_bounds(nr,nc) and b[nr][nc] and piece_color(b[nr][nc]) == by_color and b[nr][nc][1] == 'p':
                return True
        dirs = [(-1,0),(1,0),(0,-1),(0,1),(-1,-1),(-1,1),(1,-1),(1,1)]
        for i, (dr, dc) in enumerate(dirs):
            orth = i < 4
            nr, nc = r+dr, c+dc
            while in_bounds(nr, nc):
                p = b[nr][nc]
                if p:
                    if piece_color(p) == by_color:
                        t = p[1]
                        if orth and t in ('r','q'): return True
                        if not orth and t in ('b','q'): return True
                    break
                nr += dr; nc += dc
        return False

    def _find_king(self, color, brd=None):
        b = brd or self.board
        for r in range(8):
            for c in range(8):
                if b[r][c] and b[r][c] == color[0] + 'k':
                    return (r, c)
        return None

    def in_check(self, color, brd=None):
        k = self._find_king(color, brd)
        return self._sq_attacked(k[0], k[1], opposite(color), brd) if k else False

    def legal_moves(self, r, c, brd=None):
        b = brd or self.board
        piece = b[r][c]
        if not piece: return []
        color = piece_color(piece)
        enemy = opposite(color)
        moves = []

        def try_cell(tr, tc):
            if not in_bounds(tr, tc): return False
            tgt = b[tr][tc]
            if tgt and piece_color(tgt) == color: return False
            moves.append({'row': tr, 'col': tc, 'capture': tgt is not None})
            return tgt is None

        def slide(dr, dc):
            nr, nc = r+dr, c+dc
            while in_bounds(nr, nc) and try_cell(nr, nc):
                nr += dr; nc += dc

        t = piece[1]
        if t == 'p':
            d = -1 if color == 'white' else 1
            start_r = 6 if color == 'white' else 1
            if not b[r+d][c]:
                try_cell(r+d, c)
                if r == start_r and not b[r+2*d][c]:
                    moves.append({'row': r+2*d, 'col': c, 'capture': False, 'dpush': True})
            for dc in (-1, 1):
                tr, tc = r+d, c+dc
                if in_bounds(tr, tc) and b[tr][tc] and piece_color(b[tr][tc]) == enemy:
                    try_cell(tr, tc)
            if self.ep_target:
                er, ec = self.ep_target
                for dc in (-1, 1):
                    if r+d == er and c+dc == ec:
                        moves.append({'row': er, 'col': ec, 'capture': True, 'ep': True})
        elif t == 'n':
            for dr, dc in [(-2,-1),(-2,1),(-1,-2),(-1,2),(1,-2),(1,2),(2,-1),(2,1)]:
                try_cell(r+dr, c+dc)
        elif t == 'b':
            for dr, dc in [(-1,-1),(-1,1),(1,-1),(1,1)]: slide(dr, dc)
        elif t == 'r':
            for dr, dc in [(-1,0),(1,0),(0,-1),(0,1)]: slide(dr, dc)
        elif t == 'q':
            for dr, dc in [(-1,-1),(-1,1),(1,-1),(1,1),(-1,0),(1,0),(0,-1),(0,1)]: slide(dr, dc)
        elif t == 'k':
            for dr in (-1,0,1):
                for dc in (-1,0,1):
                    if dr or dc: try_cell(r+dr, c+dc)
            row = 7 if color == 'white' else 0
            if r == row and c == 4:
                K = 'K' if color == 'white' else 'k'
                Q = 'Q' if color == 'white' else 'q'
                if self.castling[K] and not b[row][5] and not b[row][6]:
                    if not self._sq_attacked(row,4,enemy,b) and \
                       not self._sq_attacked(row,5,enemy,b) and \
                       not self._sq_attacked(row,6,enemy,b):
                        moves.append({'row': row, 'col': 6, 'capture': False, 'castle': 'k'})
                if self.castling[Q] and not b[row][3] and not b[row][2] and not b[row][1]:
                    if not self._sq_attacked(row,4,enemy,b) and \
                       not self._sq_attacked(row,3,enemy,b) and \
                       not self._sq_attacked(row,2,enemy,b):
                        moves.append({'row': row, 'col': 2, 'capture': False, 'castle': 'q'})

        legal = []
        for m in moves:
            sim = copy.deepcopy(b)
            sim[m['row']][m['col']] = sim[r][c]
            sim[r][c] = None
            if m.get('ep'): sim[r][m['col']] = None
            king_pos = None
            for rr in range(8):
                for cc in range(8):
                    if sim[rr][cc] and sim[rr][cc] == color[0] + 'k':
                        king_pos = (rr, cc)
            if king_pos and not self._sq_attacked(king_pos[0], king_pos[1], enemy, sim):
                legal.append(m)
        return legal

    def has_legal(self, color, brd=None):
        b = brd or self.board
        for r in range(8):
            for c in range(8):
                if b[r][c] and piece_color(b[r][c]) == color:
                    if self.legal_moves(r, c, b): return True
        return False

    def _notation(self, piece, fr, fc, tr, tc, capture, prom=None):
        files = 'abcdefgh'
        ranks = '87654321'
        if piece[1] == 'p':
            s = files[fc] + 'x' if capture else ''
            s += files[tc] + ranks[tr]
            if prom: s += '=' + {'q':'Q','r':'R','b':'B','n':'N'}[prom]
            return s
        L = {'k':'K','q':'Q','r':'R','b':'B','n':'N'}[piece[1]]
        return L + ('x' if capture else '') + files[tc] + ranks[tr]

    def move(self, fr, fc, tr, tc, prom=None):
        piece = self.board[fr][fc]
        if not piece or piece_color(piece) != self.turn or self.game_over:
            return False
        moves = self.legal_moves(fr, fc)
        m = next((x for x in moves if x['row'] == tr and x['col'] == tc), None)
        if not m: return False

        self.move_history.append({
            'board': copy.deepcopy(self.board), 'turn': self.turn,
            'castling': dict(self.castling), 'ep_target': self.ep_target,
            'captured_white': list(self.captured_white),
            'captured_black': list(self.captured_black),
            'last_from': self.last_from, 'last_to': self.last_to,
        })

        capture = self.board[tr][tc] is not None or m.get('ep')
        note = self._notation(piece, fr, fc, tr, tc, capture, prom)

        self.board[tr][tc] = piece
        self.board[fr][fc] = None

        if m.get('ep'):
            cp = self.board[fr][tc]; self.board[fr][tc] = None
            (self.captured_white if piece_color(piece) == 'white' else self.captured_black).append(cp)
        elif self.board[tr][tc] and capture and not m.get('ep'):
            saved = self.move_history[-1]['board'][tr][tc]
            if saved:
                (self.captured_white if piece_color(piece) == 'white' else self.captured_black).append(saved)

        if piece[1] == 'p' and tr in (0, 7):
            self.board[tr][tc] = piece[0] + (prom or 'q')

        if m.get('castle') == 'k':
            self.board[tr][5] = self.board[tr][7]; self.board[tr][7] = None
        if m.get('castle') == 'q':
            self.board[tr][3] = self.board[tr][0]; self.board[tr][0] = None

        self.ep_target = None
        if m.get('dpush'):
            self.ep_target = (tr + (1 if piece_color(piece) == 'white' else -1), tc)

        if piece[1] == 'k':
            if piece_color(piece) == 'white': self.castling['K'] = self.castling['Q'] = False
            else: self.castling['k'] = self.castling['q'] = False
        if piece[1] == 'r':
            if fc == 0:
                if piece_color(piece) == 'white': self.castling['Q'] = False
                else: self.castling['q'] = False
            if fc == 7:
                if piece_color(piece) == 'white': self.castling['K'] = False
                else: self.castling['k'] = False
        if tr == 0 and tc == 0: self.castling['q'] = False
        if tr == 0 and tc == 7: self.castling['k'] = False
        if tr == 7 and tc == 0: self.castling['Q'] = False
        if tr == 7 and tc == 7: self.castling['K'] = False

        self.last_from = (fr, fc); self.last_to = (tr, tc)

        enemy = opposite(piece_color(piece))
        chk = self.in_check(enemy); hm = self.has_legal(enemy)
        suffix = '#' if (chk and not hm) else '+' if chk else ''
        self.move_notations.append(note + suffix)
        self.turn = enemy

        if chk and not hm:
            self.game_over = True
            self.result_msg = f'将死 (Checkmate)\n{"白方获胜！" if piece_color(piece) == "white" else "黑方获胜！"}'
        elif not chk and not hm:
            self.game_over = True
            self.result_msg = '逼和 (Stalemate)\n平局'
        return True

    def undo(self):
        if not self.move_history: return
        s = self.move_history.pop()
        self.board = s['board']; self.turn = s['turn']
        self.castling = s['castling']; self.ep_target = s['ep_target']
        self.captured_white = s['captured_white']
        self.captured_black = s['captured_black']
        self.last_from = s['last_from']; self.last_to = s['last_to']
        if self.move_notations: self.move_notations.pop()
        self.game_over = False; self.result_msg = ''

    def all_legal_moves(self, color=None, brd=None):
        """Return list of (fr, fc, tr, tc, move_dict) for all legal moves"""
        c = color or self.turn
        b = brd or self.board
        result = []
        for r in range(8):
            for cc in range(8):
                if b[r][cc] and piece_color(b[r][cc]) == c:
                    for m in self.legal_moves(r, cc, b):
                        result.append((r, cc, m['row'], m['col'], m))
        return result


# ─── AI Engine ──────────────────────────────────────────────

class ChessAI:
    def __init__(self, engine, depth=3):
        self.engine = engine
        self.depth = depth
        self.nodes = 0

    def _evaluate_board(self, brd):
        """Evaluate board from white's perspective. Positive = good for white."""
        score = 0
        for r in range(8):
            for cc in range(8):
                p = brd[r][cc]
                if not p: continue
                color = p[0]
                ptype = p[1]
                val = PIECE_VAL[ptype]
                # Positional bonus
                table = PST.get(ptype, [[0]*8]*8)
                if color == 'b':
                    pst_val = table[7-r][cc]  # Flip for black
                    val += pst_val
                else:
                    val += table[r][cc]
                if color == 'w':
                    score += val
                else:
                    score -= val
        return score

    def _minimax(self, board, depth, alpha, beta, maximizing, castling, ep_target):
        if depth == 0:
            return self._evaluate_board(board), None

        color = 'white' if maximizing else 'black'

        # Get all legal moves
        all_moves = []
        for r in range(8):
            for cc in range(8):
                if board[r][cc] and piece_color(board[r][cc]) == color:
                    for m in self.engine.legal_moves(r, cc, board):
                        all_moves.append((r, cc, m['row'], m['col'], m))

        if not all_moves:
            # Checkmate or stalemate
            in_check = self.engine.in_check(color, board)
            if in_check:
                return (-99999 if maximizing else 99999), None
            else:
                return 0, None  # Stalemate

        # Move ordering: captures first
        all_moves.sort(key=lambda x: (not x[4].get('capture'), not x[4].get('castle'), not x[4].get('ep')),
                       reverse=False)

        best_move = all_moves[0] if all_moves else None

        if maximizing:
            max_eval = -float('inf')
            for fr, fc, tr, tc, m in all_moves:
                # Simulate move
                sim = copy.deepcopy(board)
                sim[tr][tc] = sim[fr][fc]
                sim[fr][fc] = None
                if m.get('ep'): sim[fr][tc] = None
                if m.get('castle') == 'k': sim[tr][5] = sim[tr][7]; sim[tr][7] = None
                if m.get('castle') == 'q': sim[tr][3] = sim[tr][0]; sim[tr][0] = None
                # Pawn promotion → queen
                piece = board[fr][fc]
                if piece[1] == 'p' and tr in (0, 7):
                    sim[tr][tc] = piece[0] + 'q'

                new_ep = None
                if m.get('dpush'):
                    new_ep = (tr + (1 if color == 'white' else -1), tc)

                eval_, _ = self._minimax(sim, depth-1, alpha, beta, False, castling, new_ep)
                if eval_ > max_eval:
                    max_eval = eval_
                    best_move = (fr, fc, tr, tc, m)
                alpha = max(alpha, eval_)
                if beta <= alpha: break
            return max_eval, best_move
        else:
            min_eval = float('inf')
            for fr, fc, tr, tc, m in all_moves:
                sim = copy.deepcopy(board)
                sim[tr][tc] = sim[fr][fc]
                sim[fr][fc] = None
                if m.get('ep'): sim[fr][tc] = None
                if m.get('castle') == 'k': sim[tr][5] = sim[tr][7]; sim[tr][7] = None
                if m.get('castle') == 'q': sim[tr][3] = sim[tr][0]; sim[tr][0] = None
                piece = board[fr][fc]
                if piece[1] == 'p' and tr in (0, 7):
                    sim[tr][tc] = piece[0] + 'q'

                new_ep = None
                if m.get('dpush'):
                    new_ep = (tr + (-1 if color == 'white' else 1), tc)

                eval_, _ = self._minimax(sim, depth-1, alpha, beta, True, castling, new_ep)
                if eval_ < min_eval:
                    min_eval = eval_
                    best_move = (fr, fc, tr, tc, m)
                beta = min(beta, eval_)
                if beta <= alpha: break
            return min_eval, best_move

    def get_best_move(self):
        """Return (fr, fc, tr, tc, move_dict) for the best move"""
        board = copy.deepcopy(self.engine.board)
        maximizing = self.engine.turn == 'white'
        self.nodes = 0
        _, best = self._minimax(board, self.depth, -float('inf'), float('inf'),
                                maximizing, dict(self.engine.castling), self.engine.ep_target)
        return best


# ─── Chess App (tkinter) ────────────────────────────────────

class ChessApp:
    def __init__(self, root):
        self.root = root
        self.root.title("国际象棋")
        self.root.resizable(True, True)
        self.root.configure(bg='#1a1a2e')
        self.root.minsize(800, 600)

        self.engine = ChessEngine()
        self.ai = ChessAI(self.engine, depth=3)
        self.ai_enabled = True  # AI mode on by default
        self.ai_thinking = False
        self.selected = None
        self.legal_moves = []
        self.square_size = 60
        self.board_size = self.square_size * 8
        self.tutorial_on = False
        self.tutorial_step = 0

        self._build_ui()
        self._render()
        self.root.bind('<Configure>', self._on_resize)

    # ── UI Construction ──────────────────────────────────

    def _build_ui(self):
        main = tk.Frame(self.root, bg='#1a1a2e')
        main.pack(fill=tk.BOTH, expand=True, padx=12, pady=12)

        # Left: board
        self.canvas = tk.Canvas(main, bg='#1a1a2e', highlightthickness=0,
                                 width=self.board_size, height=self.board_size)
        self.canvas.pack(side=tk.LEFT, padx=(0, 12))
        self.canvas.bind('<Button-1>', self._on_board_click)

        # Right: sidebar
        sidebar = tk.Frame(main, bg='#16213e', width=270)
        sidebar.pack(side=tk.RIGHT, fill=tk.BOTH, expand=True)
        sidebar.pack_propagate(False)

        # Turn / Status
        self.turn_var = tk.StringVar(value='你的回合 - 执白')
        tk.Label(sidebar, textvariable=self.turn_var, font=('Helvetica', 14, 'bold'),
                 bg='#16213e', fg='#e2b04a').pack(pady=(12, 2))

        # AI Thinking indicator
        self.think_var = tk.StringVar(value='')
        tk.Label(sidebar, textvariable=self.think_var, font=('Helvetica', 10),
                 bg='#16213e', fg='#4fc3f7').pack(pady=(0, 4))

        # AI Controls
        ai_frame = tk.Frame(sidebar, bg='#16213e')
        ai_frame.pack(fill=tk.X, padx=12, pady=4)

        self.ai_btn_var = tk.StringVar(value='🤖 AI对战: 开')
        self.ai_btn = tk.Button(ai_frame, textvariable=self.ai_btn_var,
                                 command=self._toggle_ai, bg='#2a5a3a', fg='#fff',
                                 relief='flat', font=('Helvetica', 10, 'bold'), padx=8, pady=3)
        self.ai_btn.pack(side=tk.LEFT, padx=2)

        # Difficulty
        tk.Label(ai_frame, text=' 难度:', font=('Helvetica', 10),
                 bg='#16213e', fg='#a0a0b0').pack(side=tk.LEFT)
        self.diff_var = tk.StringVar(value='hard')
        diff_menu = ttk.Combobox(ai_frame, textvariable=self.diff_var,
                                  values=['easy', 'medium', 'hard'], state='readonly', width=7)
        diff_menu.pack(side=tk.LEFT, padx=4)
        diff_menu.bind('<<ComboboxSelected>>', self._on_diff_change)

        # Captured
        cap_frame = tk.Frame(sidebar, bg='#16213e')
        cap_frame.pack(fill=tk.X, padx=12, pady=4)
        tk.Label(cap_frame, text='被吃的棋子', font=('Helvetica', 9),
                 bg='#16213e', fg='#a0a0b0').pack(anchor='w')
        self.cap_w_var = tk.StringVar(value='—')
        self.cap_b_var = tk.StringVar(value='—')
        tk.Label(cap_frame, textvariable=self.cap_w_var, font=('Helvetica', 18),
                 bg='#16213e', fg='#e0e0e0').pack(anchor='w')
        tk.Label(cap_frame, textvariable=self.cap_b_var, font=('Helvetica', 18),
                 bg='#16213e', fg='#e0e0e0').pack(anchor='w')

        # Move history
        hist_frame = tk.Frame(sidebar, bg='#16213e')
        hist_frame.pack(fill=tk.BOTH, expand=True, padx=12, pady=4)
        tk.Label(hist_frame, text='走棋记录', font=('Helvetica', 9),
                 bg='#16213e', fg='#a0a0b0').pack(anchor='w')
        self.hist_text = tk.Text(hist_frame, height=8, font=('Menlo', 11),
                                  bg='#0d1b2a', fg='#e0e0e0', relief='flat',
                                  state=tk.DISABLED, wrap=tk.WORD)
        self.hist_text.pack(fill=tk.BOTH, expand=True)

        # Buttons
        btn_frame = tk.Frame(sidebar, bg='#16213e')
        btn_frame.pack(fill=tk.X, padx=12, pady=6)

        tk.Button(btn_frame, text='↩ 悔棋', command=self._undo,
                  bg='#2a2a4a', fg='#e0e0e0', relief='flat',
                  font=('Helvetica', 11), padx=8, pady=4).pack(side=tk.LEFT, padx=2)

        tk.Button(btn_frame, text='🔄 新游戏', command=self._new_game,
                  bg='#e2b04a', fg='#000', relief='flat',
                  font=('Helvetica', 11, 'bold'), padx=8, pady=4).pack(side=tk.LEFT, padx=2)

        # Tutorial
        tut_frame = tk.Frame(sidebar, bg='#16213e')
        tut_frame.pack(fill=tk.BOTH, expand=True, padx=12, pady=(6, 12))
        tk.Label(tut_frame, text='📖 教程', font=('Helvetica', 9),
                 bg='#16213e', fg='#a0a0b0').pack(anchor='w')

        self.tut_text = tk.Text(tut_frame, height=5, font=('Helvetica', 11),
                                 bg='#0d1b2a', fg='#e0e0e0', relief='flat',
                                 state=tk.DISABLED, wrap=tk.WORD)
        self.tut_text.pack(fill=tk.BOTH, expand=True)

        tut_btn_frame = tk.Frame(sidebar, bg='#16213e')
        tut_btn_frame.pack(fill=tk.X, padx=12, pady=(0, 12))
        tk.Button(tut_btn_frame, text='◀', command=self._tut_prev,
                  bg='#2a2a4a', fg='#e0e0e0', relief='flat', font=('Helvetica', 10)).pack(side=tk.LEFT, padx=2)
        tk.Button(tut_btn_frame, text='下一步 ▶', command=self._tut_next,
                  bg='#e2b04a', fg='#000', relief='flat', font=('Helvetica', 10, 'bold')).pack(side=tk.LEFT, padx=2)
        tk.Button(tut_btn_frame, text='退出教程', command=self._tut_exit,
                  bg='#c0392b', fg='#fff', relief='flat', font=('Helvetica', 10)).pack(side=tk.RIGHT, padx=2)

    # ── AI ──────────────────────────────────────────────

    def _toggle_ai(self):
        if self.ai_thinking: return
        self.ai_enabled = not self.ai_enabled
        if self.ai_enabled:
            self.ai_btn_var.set('🤖 AI对战: 开')
            self.ai_btn.config(bg='#2a5a3a')
        else:
            self.ai_btn_var.set('👥 双人对战')
            self.ai_btn.config(bg='#4a3a2a')

    def _on_diff_change(self, event=None):
        d = {'easy': 1, 'medium': 2, 'hard': 3}
        self.ai.depth = d.get(self.diff_var.get(), 3)

    def _trigger_ai_move(self):
        """Schedule AI move after a short delay so UI updates first"""
        if self.ai_thinking or self.engine.game_over:
            return
        self.ai_thinking = True
        self.think_var.set('AI 思考中...')
        self._render()
        self.root.after(50, self._do_ai_move)

    def _do_ai_move(self):
        if self.engine.game_over or not self.ai_enabled:
            self.ai_thinking = False
            self.think_var.set('')
            self._render()
            return

        best = self.ai.get_best_move()
        if best:
            fr, fc, tr, tc, m = best
            piece = self.engine.board[fr][fc]
            if piece and piece[1] == 'p' and tr in (0, 7):
                # AI always promotes to queen
                self.engine.move(fr, fc, tr, tc, 'q')
            else:
                self.engine.move(fr, fc, tr, tc)

        self.ai_thinking = False
        self.think_var.set('')
        self.selected = None
        self.legal_moves = []
        self._render()

    # ── Rendering ────────────────────────────────────────

    def _on_resize(self, event):
        if event.widget == self.root:
            new_size = min(event.width - 310, event.height - 60)
            self.square_size = max(40, new_size // 8)
            self.board_size = self.square_size * 8
            self.canvas.config(width=self.board_size, height=self.board_size)
            self._render()

    def _render(self):
        self.canvas.delete('all')
        ss = self.square_size

        for r in range(8):
            for c in range(8):
                x1, y1 = c * ss, r * ss
                x2, y2 = x1 + ss, y1 + ss

                is_light = (r + c) % 2 == 0
                base = '#e8d5b7' if is_light else '#b58863'

                fill = base
                if self.selected == (r, c):
                    fill = '#e2b04a'
                elif self.engine.last_from == (r, c) or self.engine.last_to == (r, c):
                    fill = '#d4a03c' if is_light else '#9a6e3f'
                elif self.engine.in_check(self.engine.turn):
                    king = self.engine._find_king(self.engine.turn)
                    if king == (r, c):
                        fill = '#ff4444'

                self.canvas.create_rectangle(x1, y1, x2, y2, fill=fill, outline='')

                # Legal move dots
                for m in self.legal_moves:
                    if m['row'] == r and m['col'] == c:
                        cx, cy = x1 + ss/2, y1 + ss/2
                        if m.get('capture'):
                            self.canvas.create_oval(x1+3, y1+3, x2-3, y2-3,
                                                     outline='#00000055', width=4)
                        else:
                            r_sz = ss * 0.22
                            self.canvas.create_oval(cx-r_sz, cy-r_sz, cx+r_sz, cy+r_sz,
                                                     fill='#00000044', outline='')

                # Piece
                piece = self.engine.board[r][c]
                if piece:
                    glyph = GLYPH.get(piece, '?')
                    self.canvas.create_text(x1 + ss/2, y1 + ss/2 + ss*0.02,
                                            text=glyph, font=('Helvetica', int(ss*0.68)),
                                            fill='#222' if piece[0] == 'w' else '#111')

                # Coordinates
                if r == 7:
                    coord_color = '#b58863' if is_light else '#e8d5b7'
                    self.canvas.create_text(x2-4, y2-4, text='abcdefgh'[c],
                                            font=('Helvetica', int(ss*0.14)),
                                            fill=coord_color, anchor='se')
                if c == 0:
                    coord_color = '#b58863' if is_light else '#e8d5b7'
                    self.canvas.create_text(x1+4, y1+4, text='87654321'[r],
                                            font=('Helvetica', int(ss*0.14)),
                                            fill=coord_color, anchor='nw')

        # Sidebar updates
        if self.ai_thinking:
            self.turn_var.set('AI 思考中...')
        elif self.engine.game_over:
            self.turn_var.set('游戏结束')
        elif self.ai_enabled:
            player = '你' if self.engine.turn == 'white' else 'AI'
            self.turn_var.set(f'{player}的回合')
        else:
            c = '白' if self.engine.turn == 'white' else '黑'
            self.turn_var.set(f'{c}方走棋')

        fmt = lambda arr: ' '.join(GLYPH.get(p, '?') for p in arr) or '—'
        self.cap_w_var.set(fmt(self.engine.captured_white))
        self.cap_b_var.set(fmt(self.engine.captured_black))

        self.hist_text.config(state=tk.NORMAL)
        self.hist_text.delete('1.0', tk.END)
        lines = []
        for i, note in enumerate(self.engine.move_notations):
            if i % 2 == 0:
                lines.append(f'{i//2+1}. {note}')
            else:
                lines[-1] += f' {note}'
        self.hist_text.insert('1.0', '  '.join(lines) or '等待第一步...')
        self.hist_text.config(state=tk.DISABLED)

        self._render_tutorial()

        if self.engine.game_over:
            self._show_game_over()

    # ── Board Interaction ────────────────────────────────

    def _on_board_click(self, event):
        if self.engine.game_over or self.ai_thinking:
            return
        # In AI mode, only allow clicking when it's human's turn (white)
        if self.ai_enabled and self.engine.turn == 'black':
            return

        c = event.x // self.square_size
        r = event.y // self.square_size
        if not in_bounds(r, c):
            return

        piece = self.engine.board[r][c]

        if self.selected:
            m = next((x for x in self.legal_moves if x['row'] == r and x['col'] == c), None)
            if m:
                p = self.engine.board[self.selected[0]][self.selected[1]]
                if p and p[1] == 'p' and r in (0, 7):
                    self._promo_dialog(self.selected[0], self.selected[1], r, c)
                else:
                    self.engine.move(self.selected[0], self.selected[1], r, c)
                    self.selected = None
                    self.legal_moves = []
                    self._render()
                    # Trigger AI response
                    if self.ai_enabled and not self.engine.game_over:
                        self._trigger_ai_move()
                return
            if piece and piece_color(piece) == self.engine.turn:
                self._select(r, c)
            else:
                self.selected = None
                self.legal_moves = []
                self._render()
        else:
            if piece and piece_color(piece) == self.engine.turn:
                self._select(r, c)

    def _select(self, r, c):
        self.selected = (r, c)
        self.legal_moves = self.engine.legal_moves(r, c)
        self._render()

    # ── Promotion Dialog ─────────────────────────────────

    def _promo_dialog(self, fr, fc, tr, tc):
        dialog = tk.Toplevel(self.root)
        dialog.title('选择升变棋子')
        dialog.configure(bg='#16213e')
        dialog.resizable(False, False)
        dialog.transient(self.root)
        dialog.grab_set()

        color = piece_color(self.engine.board[fr][fc])
        opts = [('q', '皇后'), ('r', '车'), ('b', '象'), ('n', '马')]

        frm = tk.Frame(dialog, bg='#16213e')
        frm.pack(padx=20, pady=20)

        for ptype, name in opts:
            btn = tk.Button(frm, text=f'{GLYPH[color[0]+ptype]} {name}',
                            font=('Helvetica', 28), bg='#2a2a4a', fg='#e0e0e0',
                            relief='flat', padx=16, pady=8,
                            command=lambda t=ptype: self._do_promo(fr, fc, tr, tc, t, dialog))
            btn.pack(pady=4, fill=tk.X)

    def _do_promo(self, fr, fc, tr, tc, ptype, dialog):
        dialog.destroy()
        self.engine.move(fr, fc, tr, tc, ptype)
        self.selected = None
        self.legal_moves = []
        self._render()
        if self.ai_enabled and not self.engine.game_over:
            self._trigger_ai_move()

    # ── Game Over ────────────────────────────────────────

    def _show_game_over(self):
        dialog = tk.Toplevel(self.root)
        dialog.title('游戏结束')
        dialog.configure(bg='#16213e')
        dialog.resizable(False, False)
        dialog.transient(self.root)
        dialog.grab_set()

        tk.Label(dialog, text=self.engine.result_msg, font=('Helvetica', 18),
                 bg='#16213e', fg='#e2b04a', justify='center').pack(padx=30, pady=20)
        tk.Button(dialog, text='🔄 开始新游戏', command=lambda: [dialog.destroy(), self._new_game()],
                  bg='#e2b04a', fg='#000', font=('Helvetica', 13, 'bold'),
                  relief='flat', padx=16, pady=6).pack(pady=(0, 20))

    # ── Buttons ───────────────────────────────────────────

    def _undo(self):
        if self.ai_thinking: return
        # In AI mode, undo both AI move and human move
        if self.ai_enabled and len(self.engine.move_history) >= 2:
            self.engine.undo()
            self.engine.undo()
        else:
            self.engine.undo()
        self.selected = None
        self.legal_moves = []
        self._render()

    def _new_game(self):
        self.engine.reset()
        self.selected = None
        self.legal_moves = []
        self.ai_thinking = False
        self.think_var.set('')
        self._render()

    # ── Tutorial ──────────────────────────────────────────

    TUTORIAL = [
        ('欢迎来到国际象棋！',
         '国际象棋（Chess）是世界上最流行的棋类游戏之一。\n'
         '棋盘有64个格子，双方各有16个棋子。\n白方先行。\n\n'
         '🤖 本应用支持AI对战！点击侧栏的\n"AI对战"按钮即可与电脑对弈。'),
        ('认识棋盘和棋子',
         '右下角必须是浅色格子（h1）。每方有：\n'
         '1王♔ 1后♕ 2车♖ 2马♘ 2象♗ 8兵♙\n'
         '皇后放在自己颜色格子上——白后在白格(d1)，黑后在黑格(d8)。'),
        ('车 (Rook) 的走法',
         '车沿横线或竖线任意距离移动，不能跳过其他棋子。\n'
         '车是仅次于皇后的强力棋子。'),
        ('象 (Bishop) 的走法',
         '象只能沿斜线任意距离移动。\n'
         '每个象始终停留在同一颜色的格子上——\n白格象永远在白格，黑格象永远在黑格。'),
        ('皇后 (Queen) 的走法',
         '皇后是最强的棋子！可以沿横、竖、斜任意方向移动任意距离，\n'
         '结合了车和象的能力。'),
        ('马 (Knight) 的走法',
         '马走"日"字形：直走两格再横走一格，或横走两格再直走一格。\n'
         '马是唯一可以跳过其他棋子的棋子。'),
        ('兵 (Pawn) 的走法',
         '兵只能向前走一格（首次可走两格），不能后退。\n'
         '兵吃子时走斜前方一格。走到对方底线可以升变！'),
        ('国王 (King) 的走法',
         '国王可以向任意方向走一格。\n'
         '国王是最重要的棋子——被将死就输了。\n国王不能走到被攻击的格子上。'),
        ('吃子规则',
         '棋子走到对方棋子所在的格子时就吃掉对方棋子。\n'
         '选中棋子后：圆点=可移动，红圈=可吃子。'),
        ('将军 (Check)',
         '国王正被对方攻击时，处于"被将军"状态。\n'
         '必须立即：①移动国王 ②挡住攻击 ③吃掉攻击者。'),
        ('将死 (Checkmate)',
         '国王被将军且没有任何合法走法可以逃脱时，\n'
         '就是将死——游戏结束，将军方获胜。'),
        ('逼和 (Stalemate)',
         '轮到一方走棋，国王未被将军，但没有任何合法走法，\n'
         '则为逼和（stalemate），以平局结束。'),
        ('王车易位 (Castling)',
         '每方各一次机会同时移动国王和车。\n'
         '条件：国王和车都没动过、中间无棋子、\n国王不经过或到达被攻击格子。\n'
         '短易位(O-O)：王→g线，车→f线\n长易位(O-O-O)：王→c线，车→d线'),
        ('吃过路兵 (En Passant)',
         '对方兵第一步走了两格且落点旁边有你的兵，\n'
         '你可以像它只走了一格那样吃掉它。\n仅限紧接着的下一步使用。'),
        ('兵的升变 (Promotion)',
         '兵走到对方底线必须升变为后、车、象或马（通常选后）。\n'
         '会弹出选择对话框。'),
        ('棋子价值与策略',
         '参考价值：兵=1 马≈3 象≈3 车≈5 后≈9 王=无价\n\n'
         '开局三原则：\n①占据中心(e4/d4)\n②尽快出动马和象\n③尽早易位保护国王'),
        ('自由练习',
         '你已经学完了所有基本规则！\n'
         '关闭教程，开始你的第一盘对局吧。'),
    ]

    def _render_tutorial(self):
        self.tut_text.config(state=tk.NORMAL)
        self.tut_text.delete('1.0', tk.END)
        t = self.TUTORIAL[self.tutorial_step]
        text = f'{self.tutorial_step+1}. {t[0]}\n\n{t[1]}'
        self.tut_text.insert('1.0', text)
        self.tut_text.config(state=tk.DISABLED)

    def _tut_next(self):
        if self.tutorial_step < len(self.TUTORIAL) - 1:
            self.tutorial_step += 1
            self._render()

    def _tut_prev(self):
        if self.tutorial_step > 0:
            self.tutorial_step -= 1
            self._render()

    def _tut_exit(self):
        self.tutorial_on = False
        self._render()


# ── Main ──────────────────────────────────────────────────

def main():
    root = tk.Tk()
    app = ChessApp(root)
    root.mainloop()

if __name__ == '__main__':
    main()
