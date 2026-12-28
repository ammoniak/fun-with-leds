"""Pac-Man: autonomous arcade gameplay with sub-pixel anti-aliasing on both square and ring displays."""
import collections
import math
import random

SHOW_TEXT = False

WALL_BLUE = (14, 42, 200)
WALL_FLASH = (210, 230, 255)
GATE_PINK = (255, 110, 195)
PELLET_COLOR = (120, 95, 48)
POWER_BASE = (255, 230, 145)
PAC_YELLOW = (255, 215, 0)
EYE_WHITE = (255, 255, 255)
FRIGHT_BLUE = (20, 60, 255)
FRIGHT_WHITE = (240, 240, 255)
CHERRY_RED = (255, 20, 40)
CHERRY_STEM = (40, 220, 60)
HUD_BAR_BG = (12, 12, 26)
HUD_BAR_FILL = (0, 210, 90)
HUD_POWER_FILL = (70, 155, 255)

W, H = 48, 24
COLS_X = [2, 6, 10, 14, 18, 22, 25, 29, 33, 37, 41, 45]
ROWS_Y = [2, 6, 10, 14, 18]
N_ROWS, N_COLS = len(ROWS_Y), len(COLS_X)
GHOST_HOUSE = {(2, 5), (2, 6)}
POWER_NODES = {(0, 0), (0, 11), (4, 0), (4, 11)}
TUNNEL_ROW = 2


def _build_graph():
    edges = set()

    def sym_h(r, c):
        for a, b in ((c, c + 1), (N_COLS - 1 - c, N_COLS - 2 - c)):
            edges.add(((r, a), (r, b)))
            edges.add(((r, b), (r, a)))

    def sym_v(r, c):
        for a in (c, N_COLS - 1 - c):
            edges.add(((r, a), (r + 1, a)))
            edges.add(((r + 1, a), (r, a)))

    for c in (0, 1, 3, 4, 5):
        sym_h(0, c)
    for c in range(6):
        sym_h(1, c)
        sym_h(4, c)
    for c in (0, 1, 2, 3, 5):
        sym_h(2, c)
    for c in (0, 2, 3, 4, 5):
        sym_h(3, c)
    for c in (0, 2, 3, 5):
        sym_v(0, c)
    for c in (0, 1, 3, 4):
        sym_v(1, c)
    for c in (0, 2, 4):
        sym_v(2, c)
    for c in (0, 1, 2, 4, 5):
        sym_v(3, c)

    edges.add(((TUNNEL_ROW, 0), (TUNNEL_ROW, N_COLS - 1)))
    edges.add(((TUNNEL_ROW, N_COLS - 1), (TUNNEL_ROW, 0)))

    pac_adj = collections.defaultdict(list)
    ghost_adj = collections.defaultdict(list)
    for u, v in edges:
        if u not in GHOST_HOUSE and v not in GHOST_HOUSE:
            pac_adj[u].append(v)
        ghost_adj[u].append(v)
    for c in (5, 6):
        ghost_adj[(2, c)].append((1, c))
        ghost_adj[(1, c)].append((2, c))
    return dict(pac_adj), dict(ghost_adj), edges


def _all_pairs(adj):
    table = {}
    for start in adj:
        dist = {start: 0}
        q = collections.deque([start])
        while q:
            u = q.popleft()
            d = dist[u] + 1
            for v in adj[u]:
                if v not in dist:
                    dist[v] = d
                    q.append(v)
        table[start] = dist
    return table


def _wall_grid(edges, col):
    mask = [[True] * W for _ in range(21)]

    def carve(cx, cy):
        for dy in (-1, 0, 1):
            for dx in (-1, 0, 1):
                px, py = cx + dx, cy + dy
                if 0 <= px < W and 0 <= py < 21:
                    mask[py][px] = False

    for r in range(N_ROWS):
        for c in range(N_COLS):
            carve(COLS_X[c], ROWS_Y[r])
    for (r1, c1), (r2, c2) in edges:
        if r1 == r2 and abs(c1 - c2) == N_COLS - 1:
            cy = ROWS_Y[r1]
            for px in (0, 1, 46, 47):
                for dy in (-1, 0, 1):
                    mask[cy + dy][px] = False
            continue
        x1, y1, x2, y2 = COLS_X[c1], ROWS_Y[r1], COLS_X[c2], ROWS_Y[r2]
        steps = max(abs(x2 - x1), abs(y2 - y1))
        for i in range(steps + 1):
            carve(x1 + (x2 - x1) * i // steps, y1 + (y2 - y1) * i // steps)

    grid = [[(0, 0, 0)] * W for _ in range(H)]
    for y in range(21):
        for x in range(W):
            if mask[y][x]:
                grid[y][x] = col
    for x in range(21, 27):
        grid[8][x] = GATE_PINK
    return grid


def _dir_between(u, v):
    if u[0] == v[0] and abs(u[1] - v[1]) == N_COLS - 1:
        return (-1, 0) if u[1] == 0 else (1, 0)
    dx = COLS_X[v[1]] - COLS_X[u[1]]
    dy = ROWS_Y[v[0]] - ROWS_Y[u[0]]
    return (1 if dx > 0 else -1, 0) if dx else (0, 1 if dy > 0 else -1)


def _edge_len(u, v):
    if u[0] == v[0] and abs(u[1] - v[1]) == N_COLS - 1:
        return float(COLS_X[0] + (W - COLS_X[N_COLS - 1]))
    return float(abs(COLS_X[v[1]] - COLS_X[u[1]]) + abs(ROWS_Y[v[0]] - ROWS_Y[u[0]]))


class _Entity:
    def __init__(self, node, speed):
        self.node = self.target = node
        self.x, self.y = float(COLS_X[node[1]]), float(ROWS_Y[node[0]])
        self.dir = (1, 0)
        self.speed = speed
        self.progress = self.seg_len = self.traveled = 0.0

    def start(self, nxt):
        self.target = nxt
        self.dir = _dir_between(self.node, nxt)
        self.progress = 0.0
        self.seg_len = _edge_len(self.node, nxt)

    def _sync_xy(self):
        if self.node == self.target or self.seg_len <= 0.0:
            self.x, self.y = float(COLS_X[self.node[1]]), float(ROWS_Y[self.node[0]])
            return
        r1, c1 = self.node
        r2, c2 = self.target
        if r1 == r2 and abs(c1 - c2) == N_COLS - 1:
            self.x = (COLS_X[c1] + self.dir[0] * self.progress) % W
            self.y = float(ROWS_Y[r1])
        else:
            self.x = COLS_X[c1] + self.dir[0] * self.progress
            self.y = ROWS_Y[r1] + self.dir[1] * self.progress

    def advance(self, dist):
        if self.node == self.target:
            return True, dist
        rem = self.seg_len - self.progress
        if dist >= rem:
            self.traveled += rem
            self.node = self.target
            self.progress = self.seg_len = 0.0
            self._sync_xy()
            return True, dist - rem
        self.progress += dist
        self.traveled += dist
        self._sync_xy()
        return False, 0.0


class _Ghost(_Entity):
    def __init__(self, name, color, home, delay):
        super().__init__(home, 7.8)
        self.name, self.color, self.home, self.delay = name, color, home, delay
        self.state = "house"
        self.timer = delay


class _PacManSim:
    def __init__(self, seed=40):
        self.rng = random.Random(seed)
        self.pac_adj, self.ghost_adj, self.edges = _build_graph()
        self.pac_dist = _all_pairs(self.pac_adj)
        self.ghost_dist = _all_pairs(self.ghost_adj)
        self.wall_normal = _wall_grid(self.edges, WALL_BLUE)
        self.wall_flash = _wall_grid(self.edges, WALL_FLASH)
        self.all_nodes = [(r, c) for r in range(N_ROWS) for c in range(N_COLS) if (r, c) not in GHOST_HOUSE]
        self.node_xy = {(r, c): (COLS_X[c], ROWS_Y[r]) for r, c in self.all_nodes}
        seen, self.mid_edges, self.mid_lookup = set(), [], {}
        for u, v in self.edges:
            k = (min(u, v), max(u, v))
            if k in seen or u in GHOST_HOUSE or v in GHOST_HOUSE or {u, v} == {(3, 5), (3, 6)}:
                continue
            if u[0] == v[0] and abs(u[1] - v[1]) == N_COLS - 1:
                continue
            seen.add(k)
            mid = ((COLS_X[u[1]] + COLS_X[v[1]]) // 2, (ROWS_Y[u[0]] + ROWS_Y[v[0]]) // 2)
            self.mid_edges.append((u, v, mid))
            self.mid_lookup[(u, v)] = self.mid_lookup[(v, u)] = mid
        self.reset_game()

    def reset_game(self):
        self.lives, self.level, self.elapsed = 3, 1, 0.0
        self.eat_flash = 0.0
        self.eat_pos = (24.0, 10.0)
        self._init_level()

    def _init_level(self):
        self.pellets = {self.node_xy[n] for n in self.all_nodes if n not in {(3, 5), (3, 6)}}
        self.power = {self.node_xy[n] for n in POWER_NODES}
        for _, _, mid in self.mid_edges:
            self.pellets.add(mid)
        self.total_pellets = len(self.pellets)
        self.cherry_on = self.cherry_done = False
        self.fright = 0.0
        self._reset_actors()
        self.mode, self.mode_t = "ready", 0.4

    def _reset_actors(self):
        ps = 10.0 + min(self.level - 1, 4) * 0.4
        gs = 7.8 + min(self.level - 1, 4) * 0.35
        self.pac = _Entity((3, 5), ps)
        self.pac.dir = (-1, 0)
        self.ghosts = [
            _Ghost("Blinky", (255, 25, 25), (1, 5), 0.0),
            _Ghost("Pinky", (255, 110, 200), (2, 5), 1.0),
            _Ghost("Inky", (0, 235, 255), (2, 6), 2.4),
            _Ghost("Clyde", (255, 150, 0), (2, 5), 3.8),
        ]
        for g in self.ghosts:
            g.speed = gs
        self.ghosts[0].state = "chase"
        self.fright = 0.0

    def _pac_next(self):
        cur, nbs, prev = self.pac.node, self.pac_adj[self.pac.node], self.pac.dir
        danger = [g.target if g.node != g.target else g.node for g in self.ghosts if g.state == "chase"]
        prey = [g.target if g.node != g.target else g.node for g in self.ghosts if g.state == "frightened"]
        p_nodes = [n for n in POWER_NODES if self.node_xy[n] in self.power]
        rem = [n for n in self.all_nodes if self.node_xy[n] in self.pellets]
        if not rem and self.pellets:
            for u, v, mid in self.mid_edges:
                if mid in self.pellets:
                    if u != cur:
                        rem.append(u)
                    if v != cur:
                        rem.append(v)

        best, best_s = nbs[0], -1e9
        for nb in nbs:
            d = self.pac_dist[nb]
            s = 0.0
            md = min((d.get(gn, 99) for gn in danger), default=99)
            s += -5000.0 if md == 0 else (-950.0 if md == 1 else (-220.0 if md == 2 else (-45.0 if md == 3 else min(md, 6) * 4.0)))
            if prey and self.fright > 1.0:
                mp = min(d.get(gn, 99) for gn in prey)
                if mp < 99:
                    s += (16 - mp) * 30.0
            if p_nodes and md <= 4:
                mpp = min(d.get(p, 99) for p in p_nodes)
                if mpp < 99:
                    s += (12 - mpp) * 36.0
            if self.cherry_on:
                s += (10 - d.get((3, 5), 99)) * 20.0
            mid = self.mid_lookup.get((cur, nb))
            if mid and mid in self.pellets:
                s += 28.0
            if rem:
                s -= min(d.get(p, 99) for p in rem) * 14.0
                if self.node_xy[nb] in self.pellets:
                    s += 22.0
            nd = _dir_between(cur, nb)
            if nd == prev:
                s += 8.0
            elif nd == (-prev[0], -prev[1]) and md > 2:
                s -= 35.0
            if s > best_s:
                best_s, best = s, nb
        return best

    def _ghost_next(self, g):
        cur = g.node
        nbs = self.ghost_adj[cur]
        if g.state != "eaten" and cur not in GHOST_HOUSE:
            flt = [n for n in nbs if n not in GHOST_HOUSE]
            if flt:
                nbs = flt
        rev = (-g.dir[0], -g.dir[1])
        cands = [n for n in nbs if _dir_between(cur, n) != rev] or nbs
        if g.state == "eaten":
            dh = self.ghost_dist[g.home]
            return min(cands, key=lambda n: dh.get(n, 99))
        if g.state == "frightened":
            dp = self.ghost_dist[self.pac.node]
            return self.rng.choice(cands) if self.rng.random() < 0.2 else max(cands, key=lambda n: dp.get(n, 0))
        if cur in GHOST_HOUSE:
            return next((n for n in nbs if n[0] == 1), cands[0])
        dp = self.ghost_dist[self.pac.node]
        if g.name == "Blinky":
            return min(cands, key=lambda n: dp.get(n, 99) + self.rng.uniform(0, 0.25))
        if g.name == "Pinky":
            dt = self.ghost_dist[self.pac.target]
            return min(cands, key=lambda n: dt.get(n, 99) + self.rng.uniform(0, 0.5))
        if g.name == "Inky":
            return self.rng.choice(cands) if self.rng.random() < 0.25 else min(cands, key=lambda n: dp.get(n, 99) + self.rng.uniform(0, 0.9))
        return max(cands, key=lambda n: dp.get(n, 0)) if dp.get(cur, 99) < 4 else min(cands, key=lambda n: dp.get(n, 99) + self.rng.uniform(0, 0.7))

    def step(self, dt):
        self.elapsed += dt
        if self.eat_flash > 0:
            self.eat_flash = max(0.0, self.eat_flash - dt)
        if self.mode == "ready":
            self.mode_t -= dt
            if self.mode_t <= 0:
                self.mode = "play"
            return
        if self.mode == "dying":
            self.mode_t -= dt
            if self.mode_t <= 0:
                self.lives -= 1
                if self.lives <= 0:
                    self.reset_game()
                else:
                    self._reset_actors()
                    self.mode, self.mode_t = "ready", 0.35
            return
        if self.mode == "clear":
            self.mode_t -= dt
            if self.mode_t <= 0:
                self.level += 1
                self._init_level()
            return

        gs = 7.8 + min(self.level - 1, 4) * 0.35
        if self.fright > 0:
            self.fright = max(0.0, self.fright - dt)
            if self.fright == 0:
                for g in self.ghosts:
                    if g.state == "frightened":
                        g.state, g.speed = "chase", gs

        rem = self.pac.speed * dt
        for _ in range(3):
            arr, rem = self.pac.advance(rem)
            eaten = [p for p in self.pellets if min(abs(p[0] - self.pac.x), W - abs(p[0] - self.pac.x)) <= 1.15 and abs(p[1] - self.pac.y) <= 1.15]
            for p in eaten:
                self.pellets.remove(p)
                if p in self.power:
                    self.power.remove(p)
                    self.fright = max(4.5, 7.0 - self.level * 0.4)
                    for g in self.ghosts:
                        if g.state == "chase":
                            g.state, g.speed = "frightened", 5.2
            if not self.cherry_done and len(self.pellets) <= self.total_pellets // 2:
                self.cherry_done = self.cherry_on = True
            if not self.pellets:
                self.mode, self.mode_t = "clear", 1.3
                return
            if arr:
                if self.cherry_on and self.pac.node == (3, 5):
                    self.cherry_on = False
                    self.eat_flash, self.eat_pos = 0.35, (self.pac.x, self.pac.y)
                self.pac.start(self._pac_next())
                if rem <= 1e-4:
                    break
            else:
                break

        for g in self.ghosts:
            if g.state == "house":
                g.timer -= dt
                g.y = ROWS_Y[g.home[0]] + 0.35 * math.sin(self.elapsed * 6.0 + g.delay)
                if g.timer <= 0:
                    g.y = float(ROWS_Y[g.home[0]])
                    g.state = "frightened" if self.fright > 0 else "chase"
                    g.speed = 5.2 if g.state == "frightened" else gs
                continue
            gr = g.speed * dt
            for _ in range(3):
                ga, gr = g.advance(gr)
                if ga:
                    if g.state == "eaten" and g.node == g.home:
                        g.state, g.speed = "chase", gs
                    g.start(self._ghost_next(g))
                    if gr <= 1e-4:
                        break
                else:
                    break
            dx = min(abs(self.pac.x - g.x), W - abs(self.pac.x - g.x))
            if dx < 1.9 and abs(self.pac.y - g.y) < 1.9:
                if g.state == "frightened":
                    g.state, g.speed = "eaten", 16.0
                    self.eat_flash, self.eat_pos = 0.35, (g.x, g.y)
                elif g.state == "chase":
                    self.mode, self.mode_t = "dying", 0.9
                    return

    def render_frame(self):
        base = self.wall_flash if (self.mode == "clear" and int(self.elapsed * 7) % 2 == 0) else self.wall_normal
        frame = [list(row) for row in base]

        def blend_px(x, y, col, w):
            if w <= 0.02 or y < 0 or y >= 21:
                return
            x %= W
            w = w ** 1.8
            inv = 1.0 - w
            br, bg_, bb = frame[y][x]
            frame[y][x] = (min(255, int(br * inv + col[0] * w)),
                           min(255, int(bg_ * inv + col[1] * w)),
                           min(255, int(bb * inv + col[2] * w)))

        def draw_sub(fx, fy, pixels):
            ix, iy = math.floor(fx), math.floor(fy)
            tx, ty = fx - ix, fy - iy
            wts = ((0, 0, (1 - tx) * (1 - ty)), (1, 0, tx * (1 - ty)), (0, 1, (1 - tx) * ty), (1, 1, tx * ty))
            acc = {}
            for dx, dy, col in pixels:
                for ox, oy, w in wts:
                    if w <= 0.001:
                        continue
                    key = ((ix + dx + ox) % W, iy + dy + oy)
                    p = acc.get(key)
                    if p is None:
                        acc[key] = [col[0] * w, col[1] * w, col[2] * w, w]
                    else:
                        p[0] += col[0] * w
                        p[1] += col[1] * w
                        p[2] += col[2] * w
                        p[3] += w
            for (px, py), (cr, cg, cb, tw) in acc.items():
                if tw > 0.01 and 0 <= py < 21:
                    inv = 1.0 / tw
                    blend_px(px, py, (cr * inv, cg * inv, cb * inv), min(1.0, tw))

        pulse = 0.55 + 0.45 * math.sin(self.elapsed * 7.5)
        pm = (int(POWER_BASE[0] * pulse), int(POWER_BASE[1] * pulse), int(POWER_BASE[2] * pulse))
        ph = (pm[0] // 4, pm[1] // 4, pm[2] // 4)
        for px, py in self.pellets:
            if (px, py) in self.power:
                frame[py][px] = pm
                if pulse > 0.55:
                    for ox, oy in ((-1, 0), (1, 0), (0, -1), (0, 1)):
                        if 0 <= px + ox < W and 0 <= py + oy < 21:
                            frame[py + oy][px + ox] = ph
            else:
                frame[py][px] = PELLET_COLOR

        if self.cherry_on:
            cx, cy = COLS_X[5], ROWS_Y[3]
            frame[cy + 1][cx - 1] = frame[cy + 1][cx + 1] = CHERRY_RED
            frame[cy][cx] = frame[cy - 1][cx + 1] = CHERRY_STEM

        if self.mode == "dying":
            prog = 1.0 - self.mode_t / 0.9
            px, py = int(round(self.pac.x)) % W, int(round(self.pac.y))
            fade = max(0.0, 1.0 - prog)
            c = (int(255 * fade), int(200 * fade), 0)
            rad = 1.0 + max(0.0, prog - 0.35) * 3.5
            for ang in (0.0, 0.785, 1.57, 2.356, 3.14, 3.927, 4.71, 5.498):
                sy = int(round(py + math.sin(ang) * rad))
                if 0 <= sy < 21:
                    frame[sy][int(round(px + math.cos(ang) * rad)) % W] = c
        else:
            cp = (self.pac.traveled * 0.45) % 1.0
            m_open = cp < 0.55 and self.mode == "play"
            w_open = 0.12 < cp < 0.42 and self.mode == "play"
            ddx, ddy = self.pac.dir
            pts = []
            for dy in (-1, 0, 1):
                for dx in (-1, 0, 1):
                    if m_open and ((ddx == 1 and dx == 1 and dy == 0) or (ddx == -1 and dx == -1 and dy == 0)
                                   or (ddy == -1 and dy == -1 and dx == 0) or (ddy == 1 and dy == 1 and dx == 0)
                                   or (w_open and dx == 0 and dy == 0)):
                        continue
                    pts.append((dx, dy, PAC_YELLOW))
            draw_sub(self.pac.x, self.pac.y, pts)

        if self.mode != "dying" or self.mode_t > 0.6:
            sk = int(self.elapsed * 8) % 2
            for g in self.ghosts:
                if g.state == "eaten":
                    draw_sub(g.x, g.y, [(-1, 0, EYE_WHITE), (1, 0, EYE_WHITE)])
                    continue
                if g.state == "frightened":
                    flash = self.fright < 1.8 and int(self.elapsed * 8) % 2 == 0
                    bc, ec = (FRIGHT_WHITE, (255, 35, 35)) if flash else (FRIGHT_BLUE, EYE_WHITE)
                else:
                    bc, ec = g.color, EYE_WHITE
                ex = 1 if g.dir[0] > 0 else (-1 if g.dir[0] < 0 else 0)
                ey = -1 if g.dir[1] < 0 else 0
                pts = []
                for dy in (-1, 0, 1):
                    for dx in (-1, 0, 1):
                        if dy == 1 and dx == 0 and sk == 0:
                            continue
                        col = ec if (dx == ex and dy == ey) else ((bc[0] // 2, bc[1] // 2, bc[2] // 2) if (dy == 1 and abs(dx) == 1 and sk == 1) else bc)
                        pts.append((dx, dy, col))
                draw_sub(g.x, g.y, pts)

        if self.eat_flash > 0:
            fx, fy = int(round(self.eat_pos[0])) % W, int(round(self.eat_pos[1]))
            k = self.eat_flash / 0.35
            sp = (int(80 * k), int(255 * k), int(255 * k))
            for ox, oy in ((0, 0), (-1, 0), (1, 0), (0, -1), (0, 1)):
                if 0 <= fy + oy < 21:
                    frame[fy + oy][(fx + ox) % W] = sp

        # Bottom HUD (y=21..23)
        for i in range(self.lives):
            lx = 1 + i * 4
            for ox, oy in ((0, 21), (1, 21), (0, 22), (0, 23), (1, 23)):
                frame[oy][lx + ox] = PAC_YELLOW
        for i in range(min(self.level, 5)):
            frame[22][14 + i * 2] = (255, 190, 0)
        ratio = min(1.0, self.fright / 6.5) if self.fright > 0 else (self.total_pellets - len(self.pellets)) / max(1, self.total_pellets)
        fc = HUD_POWER_FILL if self.fright > 0 else HUD_BAR_FILL
        full = int(ratio * 23)
        for i in range(23):
            frame[22][24 + i] = fc if i < full else HUD_BAR_BG
        return frame


def _render_ring(rows, cols, into):
    """360-degree Pac-Man chase around the round ring display!"""
    frame = [[(0, 0, 0)] * cols for _ in range(rows)]
    for x in range(cols):
        frame[0][x] = WALL_BLUE
        frame[rows - 1][x] = WALL_BLUE

    mid = rows // 2
    # 0..14s: Ghosts chase Pac-Man clockwise; 14..30s: Pac-Man eats Power Pellet and chases blue ghosts back!
    frightened = into >= 14.0
    if not frightened:
        pac_x = (into * 16.0) % cols
        pac_dir = 1
        ghost_offsets = (-14, -22, -30, -38)
    else:
        t2 = into - 14.0
        pac_x = (14.0 * 16.0 - t2 * 18.0) % cols
        pac_dir = -1
        ghost_offsets = (-14 + t2 * 2.5, -22 + t2 * 2.5, -30 + t2 * 2.5, -38 + t2 * 2.5)

    # Pellets along the ring
    for x in range(0, cols, 4):
        frame[mid][x] = PELLET_COLOR
    # Flashing power pellet at the turnaround point
    if not frightened:
        pp_x = int(14.0 * 16.0) % cols
        k = 0.55 + 0.45 * math.sin(into * 8.0)
        pc = (int(255 * k), int(230 * k), int(145 * k))
        for oy in (-1, 0, 1):
            for ox in (-1, 0, 1):
                if abs(ox) + abs(oy) <= 1:
                    frame[mid + oy][(pp_x + ox) % cols] = pc

    # Draw 5x5 Pac-Man
    px = int(round(pac_x)) % cols
    chomp = int(into * 8) % 2 == 0
    for dy in (-2, -1, 0, 1, 2):
        for dx in (-2, -1, 0, 1, 2):
            if abs(dx) == 2 and abs(dy) == 2:
                continue
            if chomp and dx * pac_dir > 0 and abs(dy) <= (1 if abs(dx) == 2 else 0):
                continue
            if 1 <= mid + dy < rows - 1:
                frame[mid + dy][(px + dx) % cols] = PAC_YELLOW

    # Draw 4 ghosts
    ghost_cols = [(255, 25, 25), (255, 110, 200), (0, 235, 255), (255, 150, 0)]
    for col, off in zip(ghost_cols, ghost_offsets):
        gx = int(round(pac_x + off)) % cols
        bc = (FRIGHT_WHITE if (into > 26.0 and int(into * 8) % 2 == 0) else FRIGHT_BLUE) if frightened else col
        for dy in (-2, -1, 0, 1, 2):
            for dx in (-1, 0, 1):
                if dy == -2 and abs(dx) == 1:
                    continue
                if dy == 2 and dx == 0 and int(into * 8) % 2 == 0:
                    continue
                if 1 <= mid + dy < rows - 1:
                    frame[mid + dy][(gx + dx) % cols] = EYE_WHITE if (dy == -1 and dx == pac_dir) else bc
    return frame


_sim_state = {"sim": None, "last_into": -1.0}


def render(d, t, levels, into):
    """Autonomous Pac-Man on the 24x48 square display; 360-degree Pac-Man chase on the round ring."""
    if d.ring or d.rows < 24 or d.cols < 48:
        return _render_ring(d.rows, d.cols, into)

    sim = _sim_state["sim"]
    last = _sim_state["last_into"]
    if sim is None or into < last - 0.5 or into - last > 3.0:
        # Start a fresh deterministic match synced to the current background slot
        seed = int(t // 30) & 0xFFFF
        sim = _PacManSim(seed=seed)
        dt = 1.0 / d.fps
        steps = min(int(into * d.fps), int(35 * d.fps))
        for _ in range(steps):
            sim.step(dt)
        _sim_state["sim"] = sim
        _sim_state["last_into"] = into
    else:
        dt = into - last
        if dt > 0:
            sim.step(min(dt, 0.1))
            _sim_state["last_into"] = into

    return sim.render_frame()
