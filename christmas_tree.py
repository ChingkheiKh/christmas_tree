import math
import random
import pygame


def clamp_rgb(r: float, g: float, b: float) -> tuple[int, int, int]:
    """Clamp RGB values strictly to valid 0..255 integers."""
    return (
        max(0, min(255, int(round(r)))),
        max(0, min(255, int(round(g)))),
        max(0, min(255, int(round(b)))),
    )


def hill_surface_y(x: float, width: int, height: int) -> float:
    """Return the y-coordinate of the open-top foreground hill at screen x."""
    horizon_y = height * 0.68
    nx = x / max(1.0, float(width))
    open_top_ridge = math.exp(-((nx - 0.34) ** 2) / 0.085) * height * 0.075
    gentle_slope = (nx - 0.34) * height * 0.04
    return horizon_y + height * 0.03 - open_top_ridge + gentle_slope


def build_text_targets(
    lines: list[str],
    box_rect: pygame.Rect,
    font_cache: dict[int, list[tuple[list[tuple[float, float]], float]]],
    origin_x: float,
    origin_y: float,
    rng: random.Random,
) -> list[dict]:
    """Build target coordinates for 'MERRY CHRISTMAS 2026' inside box_rect."""
    if box_rect.width <= 10 or box_rect.height <= 10:
        return []

    line_h = box_rect.height / max(1, len(lines))
    font_px = max(20, min(140, int(line_h * 0.66)))
    cache_key = (font_px // 4) * 4

    if cache_key not in font_cache:
        font = pygame.font.SysFont("arial", cache_key, bold=True)
        cached_lines: list[tuple[list[tuple[float, float]], float]] = []
        for text in lines:
            surf = font.render(text, True, (255, 255, 255))
            sw, sh = surf.get_size()
            if sw <= 0 or sh <= 0:
                cached_lines.append(([], 1.0))
                continue
            pts: list[tuple[float, float]] = []
            step = max(2, sh // 20)
            for py in range(0, sh, step):
                for px in range(0, sw, step):
                    color = surf.get_at((px, py))
                    if color.a > 128 and (color.r + color.g + color.b) > 180:
                        pts.append((px / sw, py / sh))
            cached_lines.append((pts, sw / sh))
        font_cache[cache_key] = cached_lines

    palette = [
        (255, 225, 130),
        (255, 185, 95),
        (255, 110, 110),
        (130, 240, 175),
        (255, 245, 200),
    ]

    particles: list[dict] = []
    for idx, (pts, aspect) in enumerate(font_cache[cache_key]):
        cy = box_rect.top + (idx + 0.5) * line_h
        target_h = line_h * 0.66
        target_w = min(box_rect.width * 0.94, target_h * max(0.5, aspect))
        for nx, ny in pts:
            tx = box_rect.centerx + (nx - 0.5) * target_w
            ty = cy + (ny - 0.5) * target_h
            ang = rng.uniform(0.0, math.tau)
            dist = rng.uniform(12.0, 95.0)
            particles.append({
                "x": origin_x + math.cos(ang) * dist,
                "y": origin_y + math.sin(ang) * dist,
                "tx": tx,
                "ty": ty,
                "color": rng.choice(palette),
                "phase": rng.uniform(0.0, math.tau),
            })
    return particles


class Spark:
    def __init__(self, x: float, y: float, vx: float, vy: float, color: tuple[int, int, int], life: float):
        self.x = x
        self.y = y
        self.vx = vx
        self.vy = vy
        self.color = color
        self.life = life
        self.max_life = max(0.05, life)

    def update(self, dt: float) -> bool:
        self.life -= dt
        if self.life <= 0.0:
            return False
        self.x += self.vx * dt
        self.y += self.vy * dt
        self.vx *= 0.985
        self.vy = self.vy * 0.985 + 26.0 * dt
        return True

    def draw(self, surf: pygame.Surface) -> None:
        ratio = max(0.0, min(1.0, self.life / self.max_life))
        r, g, b = self.color
        col = clamp_rgb(r * ratio, g * ratio, b * ratio)
        ix, iy = int(round(self.x)), int(round(self.y))
        if 0 <= ix < surf.get_width() and 0 <= iy < surf.get_height():
            pygame.draw.circle(surf, col, (ix, iy), 3 if ratio > 0.65 else 2)


class SkyMessageFirework:
    """Launches a firecracker/rocket and forms 'MERRY CHRISTMAS 2026' in the night sky."""

    LINES = ["MERRY", "CHRISTMAS", "2026"]

    def __init__(self, width: int, height: int):
        self.width = max(1, width)
        self.height = max(1, height)
        self.rng = random.Random(2026)
        self.font_cache: dict[int, list[tuple[list[tuple[float, float]], float]]] = {}
        self.sparks: list[Spark] = []
        self.letters: list[dict] = []
        self.phase = "delay"
        self.timer = 0.5
        self.rx = self.width * 0.68
        self.ry = self.height * 0.70
        self.target_y = self.height * 0.24

    def _sky_box(self) -> pygame.Rect:
        left = int(self.width * 0.43)
        top = int(self.height * 0.08)
        w = max(40, int(self.width * 0.52))
        h = max(40, int(self.height * 0.36))
        return pygame.Rect(left, top, w, h)

    def resize(self, width: int, height: int) -> None:
        nw = max(1, width)
        nh = max(1, height)
        sx = nw / self.width
        sy = nh / self.height
        self.rx *= sx
        self.ry *= sy
        self.target_y *= sy
        for p in self.letters:
            p["x"] *= sx
            p["y"] *= sy
            p["tx"] *= sx
            p["ty"] *= sy
        for s in self.sparks:
            s.x *= sx
            s.y *= sy
        self.width = nw
        self.height = nh

    def update(self, dt: float) -> None:
        self.sparks = [s for s in self.sparks if s.update(dt)]

        if self.phase == "delay":
            self.timer -= dt
            if self.timer <= 0.0:
                self.phase = "launch"
                self.rx = self.width * 0.68
                self.ry = self.height * 0.70
                self.target_y = self.height * 0.24
                self.letters.clear()

        elif self.phase == "launch":
            self.ry -= self.height * 0.75 * dt
            self.rx += math.sin(self.ry * 0.025) * 18.0 * dt
            for _ in range(3):
                self.sparks.append(
                    Spark(
                        self.rx + self.rng.uniform(-4.0, 4.0),
                        self.ry + 8.0,
                        self.rng.uniform(-24.0, 24.0),
                        self.rng.uniform(20.0, 65.0),
                        (255, 210, 120),
                        self.rng.uniform(0.35, 0.55),
                    )
                )
            if self.ry <= self.target_y:
                self.phase = "burst"
                self.timer = 4.8
                self.letters = build_text_targets(
                    self.LINES,
                    self._sky_box(),
                    self.font_cache,
                    self.rx,
                    self.ry,
                    self.rng,
                )
                for _ in range(130):
                    ang = self.rng.uniform(0.0, math.tau)
                    spd = self.rng.uniform(35.0, 220.0)
                    col = self.rng.choice([
                        (255, 215, 110),
                        (255, 95, 95),
                        (110, 235, 160),
                        (140, 200, 255),
                    ])
                    self.sparks.append(
                        Spark(
                            self.rx,
                            self.ry,
                            math.cos(ang) * spd,
                            math.sin(ang) * spd,
                            col,
                            self.rng.uniform(0.9, 1.8),
                        )
                    )

        elif self.phase == "burst":
            self.timer -= dt
            pull = min(1.0, dt * 8.5)
            for p in self.letters:
                p["x"] += (p["tx"] - p["x"]) * pull
                p["y"] += (p["ty"] - p["y"]) * pull
                p["phase"] += dt * 7.0

            if self.rng.random() < 0.35:
                box = self._sky_box()
                fx = self.rng.uniform(box.left, box.right)
                fy = self.rng.uniform(box.top, box.bottom)
                for _ in range(18):
                    ang = self.rng.uniform(0.0, math.tau)
                    spd = self.rng.uniform(25.0, 105.0)
                    self.sparks.append(
                        Spark(fx, fy, math.cos(ang) * spd, math.sin(ang) * spd, (255, 220, 140), 0.85)
                    )

            if self.timer <= 0.0:
                self.phase = "delay"
                self.timer = 1.2

    def draw(self, surf: pygame.Surface) -> None:
        if self.phase == "launch":
            pygame.draw.circle(surf, (255, 245, 205), (int(round(self.rx)), int(round(self.ry))), 5)

        for s in self.sparks:
            s.draw(surf)

        if self.phase == "burst":
            fade = min(1.0, self.timer / 0.8) if self.timer < 0.8 else 1.0
            for p in self.letters:
                twinkle = 0.78 + 0.22 * math.sin(p["phase"])
                factor = max(0.0, min(1.0, fade * twinkle))
                r, g, b = p["color"]
                col = clamp_rgb(r * factor, g * factor, b * factor)
                ix, iy = int(round(p["x"])), int(round(p["y"]))
                if 0 <= ix < surf.get_width() and 0 <= iy < surf.get_height():
                    pygame.draw.circle(surf, col, (ix, iy), 3)


def draw_night_sky_and_hills(
    surf: pygame.Surface,
    width: int,
    height: int,
    stars: list[tuple[float, float, float, float]],
    t: float,
) -> None:
    horizon_y = int(height * 0.68)
    top_col = (6, 12, 26)
    mid_col = (14, 26, 48)
    bot_col = (22, 38, 42)

    for y in range(0, horizon_y, 2):
        ratio = y / max(1, horizon_y)
        if ratio < 0.65:
            k = ratio / 0.65
            c = clamp_rgb(
                top_col[0] + (mid_col[0] - top_col[0]) * k,
                top_col[1] + (mid_col[1] - top_col[1]) * k,
                top_col[2] + (mid_col[2] - top_col[2]) * k,
            )
        else:
            k = (ratio - 0.65) / 0.35
            c = clamp_rgb(
                mid_col[0] + (bot_col[0] - mid_col[0]) * k,
                mid_col[1] + (bot_col[1] - mid_col[1]) * k,
                mid_col[2] + (bot_col[2] - mid_col[2]) * k,
            )
        pygame.draw.rect(surf, c, (0, y, width, 2))

    for sx, sy, base_r, phase in stars:
        x = int(sx * width)
        y = int(sy * horizon_y * 0.92)
        tw = max(0.0, min(1.0, 0.45 + 0.55 * math.sin(t * 2.2 + phase)))
        val = 235.0 * tw
        star_col = clamp_rgb(val, val, val * 1.08)
        radius = max(1, int(round(base_r * tw)))
        pygame.draw.circle(surf, star_col, (x, y), radius)

    # Distant rolling hills
    far_hill: list[tuple[int, int]] = []
    for i in range(0, width + 25, 25):
        hy = horizon_y - int(math.sin(i * 0.0045 + 0.8) * height * 0.045 + math.cos(i * 0.011) * height * 0.015)
        far_hill.append((i, hy))
    far_hill.extend([(width, height), (0, height)])
    pygame.draw.polygon(surf, (15, 29, 34), far_hill)

    # Open-top foreground hill
    near_hill: list[tuple[int, int]] = [
        (i, int(round(hill_surface_y(float(i), width, height))))
        for i in range(0, width + 25, 25)
    ]
    near_hill.extend([(width, height), (0, height)])
    pygame.draw.polygon(surf, (22, 43, 28), near_hill)


def draw_tree_balloon(
    surf: pygame.Surface,
    cx: float,
    ground_y: float,
    scale: float,
    t: float,
    lights: list[dict],
) -> None:
    # Warm background glow effect behind the Christmas tree balloon
    glow_w = max(8, int(380 * scale))
    glow_h = max(8, int(460 * scale))
    glow_surf = pygame.Surface((glow_w, glow_h), pygame.SRCALPHA)
    for r_mult, alpha in [(175, 16), (120, 26), (70, 38)]:
        rad = max(1, int(r_mult * scale))
        pygame.draw.circle(glow_surf, (255, 195, 95, alpha), (glow_w // 2, int(glow_h * 0.52)), rad)
    surf.blit(glow_surf, (int(round(cx - glow_w / 2.0)), int(round(ground_y - glow_h * 0.92))))

    # Basket & burner flame
    basket_w = 34.0 * scale
    basket_h = 24.0 * scale
    basket_x = cx - basket_w * 0.5
    basket_y = ground_y - basket_h - 2.0 * scale
    pygame.draw.rect(surf, (110, 72, 38), (basket_x, basket_y, basket_w, basket_h), border_radius=3)
    pygame.draw.rect(surf, (65, 40, 20), (basket_x, basket_y, basket_w, basket_h), width=2, border_radius=3)

    flame_h = (18.0 + 4.0 * math.sin(t * 14.0)) * scale
    pygame.draw.polygon(
        surf,
        (255, 175, 50),
        [
            (cx - 7.0 * scale, basket_y),
            (cx + 7.0 * scale, basket_y),
            (cx + 3.0 * scale, basket_y - flame_h),
            (cx - 3.0 * scale, basket_y - flame_h * 0.85),
        ],
    )
    pygame.draw.polygon(
        surf,
        (255, 245, 180),
        [
            (cx - 3.0 * scale, basket_y),
            (cx + 3.0 * scale, basket_y),
            (cx, basket_y - flame_h * 0.6),
        ],
    )

    # Balloon throat & tethers anchored to the hill
    throat_top_y = basket_y - 22.0 * scale
    pygame.draw.polygon(
        surf,
        (32, 78, 46),
        [
            (cx - 14.0 * scale, basket_y - 4.0 * scale),
            (cx + 14.0 * scale, basket_y - 4.0 * scale),
            (cx + 42.0 * scale, throat_top_y),
            (cx - 42.0 * scale, throat_top_y),
        ],
    )

    w_screen, h_screen = surf.get_size()
    left_x = cx - 115.0 * scale
    right_x = cx + 115.0 * scale
    left_anchor = (left_x, hill_surface_y(left_x, w_screen, h_screen) + 4.0 * scale)
    right_anchor = (right_x, hill_surface_y(right_x, w_screen, h_screen) + 4.0 * scale)
    rope_w = max(1, int(round(2.0 * scale)))
    pygame.draw.line(surf, (140, 130, 110), (cx - 36.0 * scale, throat_top_y + 6.0 * scale), left_anchor, rope_w)
    pygame.draw.line(surf, (140, 130, 110), (cx + 36.0 * scale, throat_top_y + 6.0 * scale), right_anchor, rope_w)

    # Evergreen balloon boughs
    tree_top_y = ground_y - 285.0 * scale
    tiers = [
        (tree_top_y + 18.0 * scale, 52.0 * scale, (20, 68, 38)),
        (tree_top_y + 68.0 * scale, 84.0 * scale, (18, 62, 35)),
        (tree_top_y + 124.0 * scale, 112.0 * scale, (16, 56, 32)),
        (tree_top_y + 178.0 * scale, 124.0 * scale, (14, 50, 29)),
    ]
    for tier_y, half_w, col in tiers:
        pygame.draw.polygon(
            surf,
            col,
            [
                (cx, tier_y - 44.0 * scale),
                (cx + half_w, tier_y + 28.0 * scale),
                (cx + half_w * 0.65, tier_y + 42.0 * scale),
                (cx - half_w * 0.65, tier_y + 42.0 * scale),
                (cx - half_w, tier_y + 28.0 * scale),
            ],
        )

    # Twinkling lights & ornaments
    for lgt in lights:
        lx = cx + lgt["dx"] * scale
        ly = tree_top_y + lgt["dy"] * scale
        pulse = max(0.0, min(1.0, 0.55 + 0.45 * math.sin(t * 3.5 + lgt["phase"])))
        r, g, b = lgt["color"]
        col = clamp_rgb(r * pulse, g * pulse, b * pulse)
        pygame.draw.circle(surf, col, (int(round(lx)), int(round(ly))), max(2, int(round(lgt["size"] * scale))))

    # Star topper
    star_y = tree_top_y - 12.0 * scale
    star_outer = 18.0 * scale
    star_inner = 8.0 * scale
    star_pts = []
    for k in range(10):
        ang = -math.pi * 0.5 + k * (math.pi / 5.0)
        rad = star_outer if k % 2 == 0 else star_inner
        star_pts.append((cx + math.cos(ang) * rad, star_y + math.sin(ang) * rad))
    pygame.draw.polygon(surf, (255, 225, 115), star_pts)


def draw_bench_with_armrests(surf: pygame.Surface, bx: float, by: float, scale: float) -> None:
    """Draw a bench with armrests resting under/near the Christmas tree."""
    w = 96.0 * scale
    seat_h = 8.0 * scale
    seat_y = by - 22.0 * scale
    back_top_y = seat_y - 26.0 * scale
    x0 = bx - w * 0.5
    x1 = bx + w * 0.5

    wood_col = (128, 82, 46)
    wood_dark = (88, 54, 28)
    iron_col = (38, 42, 48)

    for sy in (back_top_y, back_top_y + 10.0 * scale):
        pygame.draw.rect(surf, wood_col, (x0 + 4.0 * scale, sy, w - 8.0 * scale, 6.0 * scale), border_radius=2)

    pygame.draw.rect(surf, wood_col, (x0, seat_y, w, seat_h), border_radius=2)
    pygame.draw.rect(surf, wood_dark, (x0, seat_y + seat_h - 2.0 * scale, w, 2.0 * scale))

    frame_w = max(2, int(round(3.5 * scale)))
    arm_down_w = max(2, int(round(3.0 * scale)))
    for side_x, arm_dir in ((x0 + 6.0 * scale, -1.0), (x1 - 6.0 * scale, 1.0)):
        pygame.draw.line(surf, iron_col, (side_x, back_top_y - 2.0 * scale), (side_x, by), frame_w)
        front_x = side_x + arm_dir * 12.0 * scale
        pygame.draw.line(surf, iron_col, (front_x, seat_y), (front_x, by), frame_w)
        arm_y = seat_y - 12.0 * scale
        pygame.draw.line(surf, iron_col, (side_x, arm_y), (front_x + arm_dir * 3.0 * scale, arm_y - 2.0 * scale), frame_w)
        pygame.draw.line(surf, iron_col, (front_x + arm_dir * 3.0 * scale, arm_y - 2.0 * scale), (front_x, seat_y), arm_down_w)


def generate_tree_lights() -> list[dict]:
    rng = random.Random(2026)
    colors = [
        (255, 220, 110),
        (255, 85, 85),
        (95, 225, 145),
        (110, 195, 255),
        (255, 240, 190),
        
    ]
    lights: list[dict] = []
    for _ in range(85):
        t_norm = rng.uniform(0.08, 0.96)
        max_half_w = 120.0 * t_norm
        lights.append({
            "dx": rng.uniform(-max_half_w, max_half_w),
            "dy": 12.0 + t_norm * 225.0,
            "color": rng.choice(colors),
            "size": rng.uniform(2.5, 4.5),
            "phase": rng.uniform(0.0, math.tau),
        })
    return lights


def main() -> None:
    pygame.init()
    windowed_size = (1280, 720)
    width, height = windowed_size
    fullscreen = False
    screen = pygame.display.set_mode((width, height), pygame.RESIZABLE)
    pygame.display.set_caption("Christmas Tree Balloon & 2026 Sky Fireworks (F: Fullscreen, Esc: Quit)")
    clock = pygame.time.Clock()

    rng = random.Random(42)
    stars = [(rng.random(), rng.random(), rng.uniform(1.0, 2.4), rng.uniform(0.0, math.tau)) for _ in range(130)]
    tree_lights = generate_tree_lights()
    firework = SkyMessageFirework(width, height)

    elapsed = 0.0
    running = True

    while running:
        dt = min(0.05, clock.tick(60) / 1000.0)
        elapsed += dt

        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                running = False
            elif event.type == pygame.KEYDOWN:
                if event.key == pygame.K_ESCAPE:
                    running = False
                elif event.key == pygame.K_f:
                    fullscreen = not fullscreen
                    if fullscreen:
                        info = pygame.display.Info()
                        width = max(640, info.current_w)
                        height = max(480, info.current_h)
                        screen = pygame.display.set_mode((width, height), pygame.FULLSCREEN)
                    else:
                        width, height = windowed_size
                        screen = pygame.display.set_mode((width, height), pygame.RESIZABLE)
                    firework.resize(width, height)
            elif event.type == pygame.VIDEORESIZE and not fullscreen:
                width = max(480, event.w)
                height = max(320, event.h)
                windowed_size = (width, height)
                screen = pygame.display.set_mode((width, height), pygame.RESIZABLE)
                firework.resize(width, height)

        firework.update(dt)

        scale = max(0.55, min(width / 1280.0, height / 720.0))
        draw_night_sky_and_hills(screen, width, height, stars, elapsed)

        tree_x = width * 0.27
        tree_ground_y = hill_surface_y(tree_x, width, height) + 6.0 * scale
        draw_tree_balloon(screen, tree_x, tree_ground_y, scale, elapsed, tree_lights)

        bench_x = tree_x + 115.0 * scale
        bench_ground_y = hill_surface_y(bench_x, width, height) + 4.0 * scale
        draw_bench_with_armrests(screen, bench_x, bench_ground_y, scale)

        firework.draw(screen)
        pygame.display.flip()

    pygame.quit()


if __name__ == "__main__":
    main()