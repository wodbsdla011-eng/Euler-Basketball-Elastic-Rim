import math
import pygame

WIDTH = 1050
HEIGHT = 680
FPS = 60
SUBSTEPS = 5
FLOOR_Y = 600

BG = (242, 244, 247)
FLOOR_COL = (218, 188, 148)
TEXT_COL = (30, 34, 40)
SUB_TEXT = (90, 96, 105)
BALL_COL = (232, 110, 35)
RIM_COL = (225, 65, 35)
RIM_HIT_COL = (255, 20, 60)
BOARD_COL = (255, 255, 255)
POLE_COL = (95, 100, 110)
NET_COL = (120, 130, 145)
GRAPH_LINE = (35, 115, 220)


class Ball:
    def __init__(self, x, y, r=20, m=1.0):
        self.init_x = x
        self.init_y = y
        self.x = float(x)
        self.y = float(y)
        self.vx = 0.0
        self.vy = 0.0
        self.r = r
        self.m = m
        self.moving = False
        self.path = []

    def reset(self):
        self.x = float(self.init_x)
        self.y = float(self.init_y)
        self.vx = 0.0
        self.vy = 0.0
        self.moving = False
        self.path = []

    def shoot(self, vx, vy):
        self.vx = vx
        self.vy = vy
        self.moving = True
        self.path = []

    def step(self, dt, g, use_drag=False, semi_implicit=True):
        if not self.moving:
            return
        ax = 0.0
        ay = g
        if use_drag:
            drag_c = 0.0001
            speed = math.hypot(self.vx, self.vy)
            ax -= drag_c * speed * self.vx
            ay -= drag_c * speed * self.vy

        if semi_implicit:
            self.vx += ax * dt
            self.vy += ay * dt
            self.x += self.vx * dt
            self.y += self.vy * dt
        else:
            self.x += self.vx * dt
            self.y += self.vy * dt
            self.vx += ax * dt
            self.vy += ay * dt

    def check_bounds(self, e):
        if self.y + self.r > FLOOR_Y:
            self.y = FLOOR_Y - self.r
            if self.vy > 0:
                self.vy = -self.vy * e
                self.vx *= 0.93
                if abs(self.vy) < 35:
                    self.vy = 0.0

        if self.x - self.r < 15:
            self.x = 15 + self.r
            self.vx = -self.vx * e
        elif self.x + self.r > WIDTH - 15:
            self.x = WIDTH - 15 - self.r
            self.vx = -self.vx * e

        if self.y - self.r < 15:
            self.y = 15 + self.r
            self.vy = -self.vy * e


class RimPoint:
    def __init__(self, x, y, r=8, m=0.45, k_mul=1.0):
        self.ox = float(x)
        self.oy = float(y)
        self.x = float(x)
        self.y = float(y)
        self.vx = 0.0
        self.vy = 0.0
        self.r = r
        self.m = m
        self.k_mul = k_mul

    def reset(self):
        self.x = self.ox
        self.y = self.oy
        self.vx = 0.0
        self.vy = 0.0

    def update(self, dt, k, c, stage):
        if stage == 1:
            self.reset()
            return

        dx = self.x - self.ox
        dy = self.y - self.oy

        if stage == 3:
            kx = k * self.k_mul * 3.5
            ky = k * self.k_mul
        else:
            kx = k * self.k_mul
            ky = k * self.k_mul

        fx = -kx * dx - c * self.vx
        fy = -ky * dy - c * self.vy

        self.vx += (fx / self.m) * dt
        self.vy += (fy / self.m) * dt
        self.x += self.vx * dt
        self.y += self.vy * dt

        if stage == 3:
            max_limit = 22.0
            d = math.hypot(self.x - self.ox, self.y - self.oy)
            if d > max_limit:
                scale = max_limit / d
                self.x = self.ox + (self.x - self.ox) * scale
                self.y = self.oy + (self.y - self.oy) * scale
                self.vx *= 0.6
                self.vy *= 0.6

    def disp(self):
        return math.hypot(self.x - self.ox, self.y - self.oy)


def apply_rim_distance_constraint(front_rim, back_rim, rest_width):
    dx = back_rim.x - front_rim.x
    dy = back_rim.y - front_rim.y
    dist = math.hypot(dx, dy) + 1e-6
    diff = (dist - rest_width) / dist
    w1 = 1.0 / front_rim.m
    w2 = 1.0 / back_rim.m
    w_sum = w1 + w2
    front_rim.x += dx * diff * (w1 / w_sum)
    front_rim.y += dy * diff * (w1 / w_sum)
    back_rim.x -= dx * diff * (w2 / w_sum)
    back_rim.y -= dy * diff * (w2 / w_sum)


class Net:
    def __init__(self, left_rim, right_rim, rows=4, cols=5, h=95):
        self.rows = rows
        self.cols = cols
        self.pts = []
        self.links = []

        for r in range(rows):
            ty = r / (rows - 1)
            narrow = ty * 14.0
            y = left_rim.oy + ty * h
            for c in range(cols):
                tx = c / (cols - 1)
                x1 = left_rim.ox + narrow
                x2 = right_rim.ox - narrow
                x = x1 + tx * (x2 - x1)
                self.pts.append([float(x), float(y), 0.0, 0.0, 0.0, 0.0, r == 0])

        for r in range(rows):
            for c in range(cols):
                i = r * cols + c
                if c + 1 < cols:
                    self.add_link(i, i + 1, 220.0)
                if r + 1 < rows:
                    self.add_link(i, i + cols, 300.0)
                if r + 1 < rows and c + 1 < cols:
                    self.add_link(i, i + cols + 1, 120.0)
                if r + 1 < rows and c - 1 >= 0:
                    self.add_link(i, i + cols - 1, 120.0)

    def add_link(self, a, b, k):
        pa = self.pts[a]
        pb = self.pts[b]
        length = math.hypot(pb[0] - pa[0], pb[1] - pa[1])
        self.links.append((a, b, length, k))

    def update(self, dt, g, left_rim, right_rim, ball):
        mass = 0.07
        for c in range(self.cols):
            t = c / (self.cols - 1)
            self.pts[c][0] = left_rim.x + t * (right_rim.x - left_rim.x)
            self.pts[c][1] = left_rim.y + t * (right_rim.y - left_rim.y)
            self.pts[c][2] = 0.0
            self.pts[c][3] = 0.0

        for p in self.pts:
            if not p[6]:
                p[4] = -0.3 * p[2]
                p[5] = mass * g * 0.45 - 0.3 * p[3]

        for a, b, rest_len, k in self.links:
            pa = self.pts[a]
            pb = self.pts[b]
            dx = pb[0] - pa[0]
            dy = pb[1] - pa[1]
            dist = math.hypot(dx, dy) + 1e-6
            nx = dx / dist
            ny = dy / dist

            rvx = pb[2] - pa[2]
            rvy = pb[3] - pa[3]
            damp = 1.4 * (rvx * nx + rvy * ny)
            f = k * (dist - rest_len) + damp

            if not pa[6]:
                pa[4] += f * nx
                pa[5] += f * ny
            if not pb[6]:
                pb[4] -= f * nx
                pb[5] -= f * ny

        if ball.moving:
            hit_r = ball.r + 7
            for p in self.pts:
                if p[6]:
                    continue
                dx = p[0] - ball.x
                dy = p[1] - ball.y
                dist = math.hypot(dx, dy)
                if 1e-4 < dist < hit_r:
                    nx = dx / dist
                    ny = dy / dist
                    ov = hit_r - dist
                    p[0] += nx * ov * 0.9
                    p[1] += ny * ov * 0.9
                    p[2] += ball.vx * 0.35
                    p[3] += ball.vy * 0.35
                    ball.vx *= 0.988
                    ball.vy *= 0.988

        for p in self.pts:
            if not p[6]:
                p[2] += (p[4] / mass) * dt
                p[3] += (p[5] / mass) * dt
                p[0] += p[2] * dt
                p[1] += p[3] * dt


def hit_backboard(ball, rect, e, use_friction=False):
    cx = max(rect.left, min(ball.x, rect.right))
    cy = max(rect.top, min(ball.y, rect.bottom))
    dx = ball.x - cx
    dy = ball.y - cy
    dist = math.hypot(dx, dy)

    if 0 < dist < ball.r:
        nx = dx / dist
        ny = dy / dist
        ov = ball.r - dist
        ball.x += nx * ov
        ball.y += ny * ov

        vn = ball.vx * nx + ball.vy * ny
        if vn < 0:
            ball.vx -= (1.0 + e) * vn * nx
            ball.vy -= (1.0 + e) * vn * ny
            if use_friction:
                tx, ty = -ny, nx
                vt = ball.vx * tx + ball.vy * ty
                ball.vx -= 0.18 * vt * tx
                ball.vy -= 0.18 * vt * ty


def hit_rim(ball, rim, e, stage):
    elastic = stage >= 2
    dx = ball.x - rim.x
    dy = ball.y - rim.y
    dist = math.hypot(dx, dy)
    min_d = ball.r + rim.r

    if 1e-5 < dist < min_d:
        nx = dx / dist
        ny = dy / dist
        ov = min_d - dist

        inv_mb = 1.0 / ball.m
        inv_mr = (1.0 / rim.m) if elastic else 0.0
        inv_sum = inv_mb + inv_mr

        ball.x += nx * ov * (inv_mb / inv_sum)
        ball.y += ny * ov * (inv_mb / inv_sum)
        if elastic:
            rim.x -= nx * ov * (inv_mr / inv_sum)
            rim.y -= ny * ov * (inv_mr / inv_sum)

        rvx = ball.vx - rim.vx
        rvy = ball.vy - rim.vy
        vn = rvx * nx + rvy * ny

        if vn < 0:
            j = -(1.0 + e) * vn / inv_sum
            ball.vx += j * nx * inv_mb
            ball.vy += j * ny * inv_mb
            if elastic:
                rim.vx -= j * nx * inv_mr
                rim.vy -= j * ny * inv_mr
            return j
    return 0.0


def load_korean_font(size, bold=False):
    path = pygame.font.match_font("malgungothic")
    if path:
        f = pygame.font.Font(path, size)
        f.set_bold(bold)
        return f
    return pygame.font.SysFont("malgungothic", size, bold=bold)


def make_ball_icon():
    surf = pygame.Surface((32, 32), pygame.SRCALPHA)
    pygame.draw.circle(surf, BALL_COL, (16, 16), 14)
    pygame.draw.circle(surf, (90, 40, 15), (16, 16), 14, 2)
    pygame.draw.line(surf, (90, 40, 15), (3, 16), (29, 16), 2)
    pygame.draw.line(surf, (90, 40, 15), (16, 3), (16, 29), 2)
    return surf


def main():
    pygame.init()
    pygame.display.set_icon(make_ball_icon())
    screen = pygame.display.set_mode((WIDTH, HEIGHT))
    pygame.display.set_caption("오일러 적분 농구 슛 & 탄성 변형 골대 시뮬레이션")
    clock = pygame.time.Clock()

    font = load_korean_font(15)
    small_font = load_korean_font(13)
    title_font = load_korean_font(20, bold=True)

    g = 980.0
    e = 0.72
    rim_k = 180.0
    rim_c = 4.5
    stage = 3
    semi_implicit = True
    slow_mode = False
    show_vec = True

    ball = Ball(210, 460)
    board = pygame.Rect(880, 145, 14, 175)
    pole = pygame.Rect(894, 235, 22, FLOOR_Y - 235)

    front_rim = RimPoint(765, 280, r=8, m=0.45, k_mul=1.0)
    back_rim = RimPoint(872, 280, r=8, m=0.80, k_mul=1.6)
    rim_rest_width = math.hypot(back_rim.ox - front_rim.ox, back_rim.oy - front_rim.oy)
    net = Net(front_rim, back_rim)

    dragging = False
    drag_p1 = (0, 0)
    drag_p2 = (0, 0)
    score = 0
    scored = False
    max_disp = 0.0
    last_j = 0.0
    history = [0.0] * 220

    running = True
    while running:
        dt = min(clock.tick(FPS) / 1000.0, 0.033)
        if slow_mode:
            dt *= 0.25
        sub_dt = dt / SUBSTEPS

        for ev in pygame.event.get():
            if ev.type == pygame.QUIT:
                running = False
            elif ev.type == pygame.KEYDOWN:
                if ev.key == pygame.K_r:
                    ball.reset()
                    front_rim.reset()
                    back_rim.reset()
                    scored = False
                    max_disp = 0.0
                    last_j = 0.0
                elif ev.key == pygame.K_SPACE:
                    ball.reset()
                    front_rim.reset()
                    back_rim.reset()
                    ball.shoot(550.0, -705.0)
                    scored = False
                    max_disp = 0.0
                    last_j = 0.0
                elif ev.key == pygame.K_m:
                    stage = (stage % 3) + 1
                    front_rim.reset()
                    back_rim.reset()
                elif ev.key == pygame.K_e:
                    semi_implicit = not semi_implicit
                elif ev.key == pygame.K_s:
                    slow_mode = not slow_mode
                elif ev.key == pygame.K_v:
                    show_vec = not show_vec
                elif ev.key == pygame.K_1:
                    g = max(200.0, g - 100.0)
                elif ev.key == pygame.K_2:
                    g = min(2000.0, g + 100.0)
                elif ev.key == pygame.K_3:
                    e = max(0.2, round(e - 0.05, 2))
                elif ev.key == pygame.K_4:
                    e = min(0.95, round(e + 0.05, 2))
                elif ev.key == pygame.K_5:
                    rim_k = max(60.0, rim_k - 40.0)
                elif ev.key == pygame.K_6:
                    rim_k = min(1000.0, rim_k + 40.0)
            elif ev.type == pygame.MOUSEBUTTONDOWN and ev.button == 1:
                dragging = True
                drag_p1 = ev.pos
                drag_p2 = ev.pos
            elif ev.type == pygame.MOUSEMOTION and dragging:
                drag_p2 = ev.pos
            elif ev.type == pygame.MOUSEBUTTONUP and ev.button == 1 and dragging:
                dragging = False
                dx = drag_p1[0] - drag_p2[0]
                dy = drag_p1[1] - drag_p2[1]
                ball.reset()
                ball.shoot(dx * 4.8, dy * 4.8)
                scored = False
                max_disp = 0.0
                last_j = 0.0

        for _ in range(SUBSTEPS):
            prev_y = ball.y
            ball.step(sub_dt, g, use_drag=(stage == 3), semi_implicit=semi_implicit)
            ball.check_bounds(e)
            hit_backboard(ball, board, e, use_friction=(stage == 3))

            j1 = hit_rim(ball, front_rim, e, stage)
            j2 = hit_rim(ball, back_rim, e, stage)
            if j1 > 0 or j2 > 0:
                last_j = max(j1, j2)

            front_rim.update(sub_dt, rim_k, rim_c, stage)
            back_rim.update(sub_dt, rim_k, rim_c, stage)
            if stage == 3:
                apply_rim_distance_constraint(front_rim, back_rim, rim_rest_width)

            net.update(sub_dt, g, front_rim, back_rim, ball)
            max_disp = max(max_disp, front_rim.disp(), back_rim.disp())

            if not scored and prev_y < front_rim.oy <= ball.y and front_rim.x < ball.x < back_rim.x:
                score += 1
                scored = True

        history.append(front_rim.y - front_rim.oy)
        if len(history) > 220:
            history.pop(0)

        if ball.moving and len(ball.path) < 90:
            ball.path.append((int(ball.x), int(ball.y)))

        screen.fill(BG)
        pygame.draw.rect(screen, FLOOR_COL, (0, FLOOR_Y, WIDTH, HEIGHT - FLOOR_Y))
        pygame.draw.line(screen, (140, 110, 75), (0, FLOOR_Y), (WIDTH, FLOOR_Y), 2)

        gx, gy, gw, gh = 730, 18, 295, 112
        pygame.draw.rect(screen, (255, 255, 255), (gx, gy, gw, gh))
        pygame.draw.rect(screen, (160, 165, 175), (gx, gy, gw, gh), 1)
        mid_y = gy + gh // 2 + 8
        pygame.draw.line(screen, (210, 215, 220), (gx, mid_y), (gx + gw, mid_y), 1)
        screen.blit(small_font.render("림 상하 변위 (실시간)", True, TEXT_COL), (gx + 8, gy + 5))

        gpts = []
        for i, val in enumerate(history):
            px = gx + 8 + int(i * (gw - 16) / len(history))
            py = mid_y + max(-40, min(40, int(val * 1.1)))
            gpts.append((px, py))
        if len(gpts) > 1:
            pygame.draw.lines(screen, GRAPH_LINE if stage >= 2 else (160, 160, 160), False, gpts, 2)

        pygame.draw.rect(screen, POLE_COL, pole)
        pygame.draw.rect(screen, BOARD_COL, board)
        pygame.draw.rect(screen, (60, 65, 75), board, 2)
        pygame.draw.rect(screen, RIM_COL, (board.left, 245, 4, 40))

        for a, b, _, _ in net.links:
            pa = net.pts[a]
            pb = net.pts[b]
            pygame.draw.line(screen, NET_COL, (pa[0], pa[1]), (pb[0], pb[1]), 2)

        if stage >= 2:
            pygame.draw.line(screen, (170, 175, 185), (front_rim.ox, front_rim.oy), (back_rim.ox, back_rim.oy), 2)
            if front_rim.disp() > 1.5:
                pygame.draw.line(screen, GRAPH_LINE, (front_rim.ox, front_rim.oy), (front_rim.x, front_rim.y), 2)

        ratio = min(1.0, front_rim.disp() / 22.0)
        rc = (
            int(RIM_COL[0] + (RIM_HIT_COL[0] - RIM_COL[0]) * ratio),
            int(RIM_COL[1] + (RIM_HIT_COL[1] - RIM_COL[1]) * ratio),
            int(RIM_COL[2] + (RIM_HIT_COL[2] - RIM_COL[2]) * ratio),
        )
        pygame.draw.line(screen, rc, (front_rim.x, front_rim.y), (back_rim.x, back_rim.y), 6)
        pygame.draw.circle(screen, rc, (int(front_rim.x), int(front_rim.y)), front_rim.r)
        pygame.draw.circle(screen, rc, (int(back_rim.x), int(back_rim.y)), back_rim.r)

        for i, pos in enumerate(ball.path):
            rad = max(2, int(4 * (i / max(1, len(ball.path)))))
            pygame.draw.circle(screen, (210, 145, 95), pos, rad)

        if dragging:
            dx = drag_p1[0] - drag_p2[0]
            dy = drag_p1[1] - drag_p2[1]
            vx0 = dx * 4.8
            vy0 = dy * 4.8
            pygame.draw.line(screen, (200, 60, 40), drag_p1, drag_p2, 2)
            for s in range(1, 24):
                t = s * 0.045
                px = ball.init_x + vx0 * t
                py = ball.init_y + vy0 * t + 0.5 * g * t * t
                if py > FLOOR_Y:
                    break
                pygame.draw.circle(screen, (90, 95, 105), (int(px), int(py)), 3)

        pygame.draw.circle(screen, BALL_COL, (int(ball.x), int(ball.y)), ball.r)
        pygame.draw.circle(screen, (90, 40, 15), (int(ball.x), int(ball.y)), ball.r, 2)

        if show_vec and ball.moving:
            pygame.draw.line(screen, (30, 150, 75), (ball.x, ball.y), (ball.x + ball.vx * 0.11, ball.y + ball.vy * 0.11), 2)

        stage_names = {
            1: "1단계: 기본 강체 모델 (고정 림)",
            2: "2단계: 단순 탄성 모델 (스프링 림/그물)",
            3: "3단계: 현실 제약조건 모델 (길이보존·최대변위·공기저항)",
        }
        euler_txt = "Semi-Implicit 오일러" if semi_implicit else "Explicit 오일러"
        spd_txt = "0.25배속 슬로우" if slow_mode else "기본 속도"
        cur_width = math.hypot(back_rim.x - front_rim.x, back_rim.y - front_rim.y)

        screen.blit(title_font.render("오일러 적분 농구 슛 & 탄성 변형 골대 시뮬레이션", True, TEXT_COL), (20, 14))
        lines = [
            f"득점: {score}   |   모델 단계 [M]: {stage_names[stage]}",
            f"적분 방식 [E]: {euler_txt}   |   속도 [S]: {spd_txt}   |   속도 벡터 [V]: {'표시' if show_vec else '숨김'}",
            f"중력 [1/2]: {g:.0f}   |   반발계수 [3/4]: {e:.2f}   |   림 탄성 k [5/6]: {rim_k:.0f}",
            f"최대 림 변위: {max_disp:.2f} px   |   현재 림 지름: {cur_width:.1f} px (원래 {rim_rest_width:.1f})   |   충격량(J): {last_j:.1f}",
            "조작: 마우스 드래그(슛)  |  [Space] 동일 조건 테스트 슛  |  [M] 1->2->3단계 전환  |  [R] 초기화",
        ]
        for idx, text in enumerate(lines):
            col = GRAPH_LINE if idx in (0, 3) else (SUB_TEXT if idx == 4 else TEXT_COL)
            screen.blit(font.render(text, True, col), (20, 48 + idx * 24))

        pygame.display.flip()

    pygame.quit()


if __name__ == "__main__":
    main()