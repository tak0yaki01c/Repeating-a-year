import pygame
import math
import sys

MAX_HP = 100
MAX_BRAIN = 100

# HPバーの位置とサイズ（左下）
BAR_W, BAR_H = 250, 30
BAR_X = 40
BAR_Y = 480 - BAR_H - 20

# 追加した内容
BRAIN_W = 200
BRAIN_H = 6
BRAIN_Y = BAR_Y - 10

RANK_X = BAR_X + BRAIN_W + 10
RANK_Y = BRAIN_Y - 25

WHITE = (255, 255, 255)
_font = None


def draw_heart(surface, center, scale=10, color=WHITE, width=0, steps=1000):
    """ハートを描く関数"""
    cx, cy = center
    points = []
    for i in range(steps):
        t = 2 * math.pi * i / steps
        x = 16 * math.sin(t) ** 3
        y = 13 * math.cos(t) - 5 * math.cos(2 * t) - 2 * math.cos(3 * t) - math.cos(4 * t)
        points.append((cx + scale * x, cy - scale * y))
    pygame.draw.polygon(surface, color, points, width)


# 学力マーク
def draw_book(surface, center, scale=100, color=WHITE, width=0):
    cx, cy = center
    k = scale / 10
    left_page = [(-16, 10), (-9, 12), (-1.5, 9), (-1.5, -9), (-9, -7), (-16, -9)]
    right_page = [(-x, y) for x, y in left_page]
    for page in (left_page, right_page):
        points = [(cx + k * x, cy - k * y) for x, y in page]
        pygame.draw.polygon(surface, color, points, width)


def get_rank(brain):
    table = [
        (99, "SS", (255, 15, 180)), (95, "S+", (0, 0, 128)), (90, "S", (0, 0, 128)),
        (80, "A", (255, 255, 90)), (70, "B", (210, 0, 0)), (60, "C", (0, 255, 51)),
        (50, "D", (0, 255, 255)), (40, "E", (80, 80, 80)),
    ]
    for border, rank, color in table:
        if brain >= border:
            return rank, color
    return "-", (0, 0, 0)


def draw_status(surface, playerhp, brain):
    """HPバー・学力バー・ランクを描く"""
    global _font
    if _font is None:
        if sys.platform == "emscripten":
            _font = pygame.font.Font(None, 28)
        else:
            _font = pygame.font.SysFont("courier", 24)
        _font.set_bold(True)

    ratio = playerhp / MAX_HP
    if ratio > 0.5:
        color = (0, 200, 0)
    elif ratio > 0.25:
        color = (255, 200, 0)
    else:
        color = (220, 0, 0)

    pygame.draw.rect(surface, (80, 80, 80), (BAR_X, BAR_Y, BAR_W, BAR_H))
    pygame.draw.rect(surface, color, (BAR_X, BAR_Y, BAR_W * ratio, BAR_H))
    pygame.draw.rect(surface, WHITE, (BAR_X, BAR_Y, BAR_W, BAR_H), 2)

    draw_heart(surface, (20, 445), scale=0.7)
    draw_book(surface, (20, 420), scale=7.5)

    text = _font.render(f"{playerhp:>3}/{MAX_HP}", True, WHITE)
    surface.blit(text, (BAR_X + 5, BAR_Y + 3))

    brain_ratio = brain / MAX_BRAIN
    pygame.draw.rect(surface, (80, 80, 80), (BAR_X, BRAIN_Y, BRAIN_W, BRAIN_H))
    pygame.draw.rect(surface, (255, 140, 0), (BAR_X, BRAIN_Y, BRAIN_W * brain_ratio, BRAIN_H))

    rank, rankcolor = get_rank(brain)
    rank_text = _font.render(rank, True, rankcolor)
    rank_box = pygame.Rect(RANK_X, RANK_Y, 30, 30)
    pygame.draw.rect(surface, (180, 180, 180), rank_box)
    pygame.draw.rect(surface, (0, 0, 0), rank_box, 3)
    surface.blit(rank_text, rank_text.get_rect(center=rank_box.center))