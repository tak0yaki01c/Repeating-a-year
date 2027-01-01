import asyncio
import json
import os
import sys

os.environ["SDL_IME_SHOW_UI"] = "1"  # 日本語変換の候補を表示
import pygame

import story
from playerhp import draw_status

WEB = sys.platform == "emscripten"  # ブラウザで動いているか
if WEB:
    import platform
    from urllib.parse import unquote

pygame.init()
W, H = 640, 480
PANEL_Y = 260  # これより下が黒い文章エリア
screen = pygame.display.set_mode((W, H))
pygame.display.set_caption("高専進級体験")
clock = pygame.time.Clock()

BASE = os.path.dirname(os.path.abspath(__file__))
SAVE_FILE = os.path.join(BASE, "save.json")
SAVE_KEY = "repeating-a-year-save"  # ブラウザ版の保存名
WHITE, BLACK, GRAY = (255, 255, 255), (0, 0, 0), (130, 130, 130)
FONT_FILE = os.path.join(BASE, "font.ttf")  # ブラウザには日本語フォントがないので同梱する
font = pygame.font.Font(FONT_FILE, 22)
big = pygame.font.Font(FONT_FILE, 36)
_images = {}


def events():
    for e in pygame.event.get():
        if e.type == pygame.QUIT:
            pygame.quit()
            sys.exit()
        yield e


async def flip():
    pygame.display.flip()
    clock.tick(60)
    await asyncio.sleep(0)  # ブラウザに画面更新の時間を渡す


def clicked(e):
    # タッチ操作も左クリックとして届く
    return e.type == pygame.MOUSEBUTTONDOWN and e.button == 1


def text_center(text, f, color, center):
    img = f.render(text, True, color)
    screen.blit(img, img.get_rect(center=center))


def draw_picture(name):
    """images/<name>.png があれば表示。なければ仮の枠を表示"""
    if name not in _images:
        path = os.path.join(BASE, "images", name + ".webp")
        if os.path.exists(path):
            _images[name] = pygame.transform.smoothscale(
                pygame.image.load(path).convert_alpha(), (W, PANEL_Y))
        else:
            _images[name] = None
    if _images[name]:
        screen.blit(_images[name], (0, 0))
    else:
        pygame.draw.rect(screen, (60, 70, 100), (0, 0, W, PANEL_Y))
        text_center(name, big, WHITE, (W // 2, PANEL_Y // 2))


def draw_scene(picture, state):
    screen.fill(BLACK)
    draw_picture(picture)
    pygame.draw.line(screen, WHITE, (0, PANEL_Y), (W, PANEL_Y), 3)
    draw_status(screen, state["hp"], state["brain"])


def draw_text(text):
    x, y = 30, PANEL_Y + 18
    for ch in text:
        width = font.size(ch)[0]
        if x + width > W - 30:
            x, y = 30, y + 32
        screen.blit(font.render(ch, True, WHITE), (x, y))
        x += width


async def say(text, picture, state, wait_ms=None):
    """一文字ずつ表示。wait_msがなければクリックで次へ"""
    text = text.replace("{name}", state["name"])
    pygame.event.clear(pygame.MOUSEBUTTONDOWN)
    start = pygame.time.get_ticks()
    skip = False
    done_at = None
    while True:
        now = pygame.time.get_ticks()
        count = len(text) if skip else min(len(text), (now - start) // 30)
        for e in events():
            if clicked(e):
                if count < len(text):
                    skip = True  # 途中でクリックすると全文表示
                elif wait_ms is None:
                    return
        draw_scene(picture, state)
        draw_text(text[:count])
        if count == len(text):
            if done_at is None:
                done_at = now
            if wait_ms is None:
                text_center("▼", font, WHITE, (W - 30, H - 30))
            elif now - done_at >= wait_ms:
                return
        await flip()

async def fade_out(duration=1500):
    snapshot = screen.copy()
    cover = pygame.Surface((W,H))
    start = pygame.time.get_ticks()
    while True:
        list(events())
        passed = pygame.time.get_ticks() - start
        screen.blit(snapshot,(0,0))
        cover.set_alpha(min(255,int(255* passed / duration )))
        screen.blit(cover,(0,0))
        await flip()
        if passed >= duration + 500:
            return
    
async def choose(event, picture, state, label, **words):
    question, options = event
    question = question.format(name=state["name"], **words)
    rects = [pygame.Rect(17 + i * 208, 315, 190, 56) for i in range(3)]
    pygame.event.clear(pygame.MOUSEBUTTONDOWN)
    while True:
        for e in events():
            if clicked(e):
                for rect, option in zip(rects, options):
                    if rect.collidepoint(e.pos):
                        _, hp, brain, result, *effect = option
                        state["hp"] = max(0, min(100, state["hp"] + hp))
                        state["brain"] = max(0, min(100, state["brain"] + brain))
                        await say(result, picture, state, wait_ms=3000)
                        if "fade" in effect:
                            await fade_out()
                        return
        draw_scene(picture, state)
        draw_text(question)
        for rect, option in zip(rects, options):
            hover = rect.collidepoint(pygame.mouse.get_pos())
            pygame.draw.rect(screen, (60, 60, 60) if hover else BLACK, rect)
            pygame.draw.rect(screen, WHITE, rect, 3)
            text_center(option[0], font, WHITE, rect.center)
        text_center(label, font, GRAY, (540, 445))
        await flip()


def write_save(state):
    data = json.dumps(state)  # 英数字だけにして文字化けを防ぐ
    if WEB:
        platform.window.localStorage.setItem(SAVE_KEY, data)
    else:
        with open(SAVE_FILE, "w", encoding="utf-8") as f:
            f.write(data)


def delete_save():
    if WEB:
        platform.window.localStorage.removeItem(SAVE_KEY)
    elif os.path.exists(SAVE_FILE):
        os.remove(SAVE_FILE)


def load_save():
    try:
        if WEB:
            data = json.loads(str(platform.window.localStorage.getItem(SAVE_KEY)))
        else:
            with open(SAVE_FILE, encoding="utf-8") as f:
                data = json.load(f)
        if all(k in data for k in ("name", "turn", "hp", "brain")):
            return data
    except (OSError, ValueError, TypeError):
        pass
    return None


async def title():
    new_btn = pygame.Rect(200, 280, 240, 60)
    cont_btn = pygame.Rect(200, 365, 240, 60)
    while True:
        save = load_save()
        for e in events():
            if clicked(e):
                if new_btn.collidepoint(e.pos):
                    return None
                if cont_btn.collidepoint(e.pos) and save:
                    return save
        screen.fill(WHITE)
        text_center("高専進級体験", big, BLACK, (W // 2, 110))
        for rect, label, on in ((new_btn, "はじめから", True), (cont_btn, "つづきから", bool(save))):
            pygame.draw.rect(screen, BLACK, rect)
            text_center(label, font, WHITE if on else GRAY, rect.center)
        await flip()


# 透明な入力欄をゲーム画面の四角の上に重ねる（日本語変換はブラウザに任せる）
# 文字化けを防ぐため、この中は英数字だけで書く
OPEN_INPUT_JS = """
(() => {
  const old = document.getElementById("name-input");
  if (old) old.remove();
  const i = document.createElement("input");
  i.id = "name-input";
  i.maxLength = 8;
  i.autocomplete = "off";
  i.style.cssText = "position:fixed;z-index:1000;box-sizing:border-box;border:0;outline:0;padding:0;background:transparent;color:white;caret-color:white;text-align:center";
  for (const type of ["keydown", "keyup", "keypress"]) {
    i.addEventListener(type, (e) => {
      e.stopPropagation();
      if (type === "keydown" && e.key === "Enter" && !e.isComposing && e.keyCode !== 229) i.dataset.done = "1";
    });
  }
  document.body.appendChild(i);
  i.focus();
})()
"""

# 入力欄の位置を画面の大きさに合わせ、入力中の文字とEnterの状態を返す
READ_INPUT_JS = """
(() => {
  const i = document.getElementById("name-input");
  const c = document.getElementById("canvas").getBoundingClientRect();
  const sx = c.width / 640, sy = c.height / 480;
  i.style.left = (c.left + 170 * sx) + "px";
  i.style.top = (c.top + 210 * sy) + "px";
  i.style.width = (300 * sx) + "px";
  i.style.height = (50 * sy) + "px";
  i.style.fontSize = (22 * sy) + "px";
  return (i.dataset.done || "0") + encodeURIComponent(i.value);
})()
"""


def draw_name_screen(box, ok, typed):
    screen.fill(BLACK)
    text_center("名前を入力してください（8文字まで）", font, WHITE, (W // 2, 160))
    pygame.draw.rect(screen, WHITE, box, 3)
    text_center(typed, font, WHITE, box.center)
    pygame.draw.rect(screen, WHITE, ok, 3)
    text_center("決定", font, WHITE, ok.center)


async def input_name_web():
    box = pygame.Rect(170, 210, 300, 50)
    ok = pygame.Rect(260, 300, 120, 50)
    pygame.event.clear(pygame.MOUSEBUTTONDOWN)
    platform.window.eval(OPEN_INPUT_JS)
    while True:
        answer = str(platform.window.eval(READ_INPUT_JS))
        name = unquote(answer[1:]).strip()[:8]
        done = answer[0] == "1"
        for e in events():
            if clicked(e) and ok.collidepoint(e.pos):
                done = True
        if done and name:
            platform.window.eval('document.getElementById("name-input").remove()')
            return name
        draw_name_screen(box, ok, "")  # 文字は重ねた入力欄が表示する
        await flip()


async def input_name():
    if WEB:
        return await input_name_web()

    name, composing = "", ""
    box = pygame.Rect(170, 210, 300, 50)
    ok = pygame.Rect(260, 300, 120, 50)
    pygame.key.start_text_input()
    pygame.key.set_text_input_rect(box)
    while True:
        done = False
        for e in events():
            if e.type == pygame.TEXTINPUT:
                name, composing = (name + e.text)[:8], ""
            elif e.type == pygame.TEXTEDITING:
                composing = e.text
            elif e.type == pygame.KEYDOWN and not composing:
                if e.key == pygame.K_BACKSPACE:
                    name = name[:-1]
                elif e.key in (pygame.K_RETURN, pygame.K_KP_ENTER):
                    done = True
            elif clicked(e) and ok.collidepoint(e.pos):
                done = True
        if done and name.strip():
            pygame.key.stop_text_input()
            return name.strip()
        screen.fill(BLACK)
        text_center("名前を入力してください（8文字まで）", font, WHITE, (W // 2, 160))
        pygame.draw.rect(screen, WHITE, box, 3)
        text_center(name + composing + "_", font, WHITE, box.center)
        pygame.draw.rect(screen, WHITE, ok, 3)
        text_center("決定", font, WHITE, ok.center)
        await flip()


async def fade_in(picture, state):
    """黒画面で3秒待ってからフェードイン"""
    start = pygame.time.get_ticks()
    cover = pygame.Surface((W, H))
    while True:
        list(events())
        passed = pygame.time.get_ticks() - start
        if passed >= 4500:
            return
        screen.fill(BLACK)
        if passed >= 3000:
            draw_scene(picture, state)
            cover.set_alpha(255 - int(255 * (passed - 3000) / 1500))
            screen.blit(cover, (0, 0))
        await flip()


async def play(state):
    while state["turn"] <= story.MAX_TURN:
        write_save(state)  # ターン開始時に自動保存
        label = f"ターン {state['turn']}/{story.MAX_TURN}"
        await choose(story.MORNING, "picture-2", state, label)
        for number in range(1, 5):
            await choose(story.CLASS, "picture-1", state, label, number=number)
        await choose(story.NIGHT, "picture-3", state, label)
        state["turn"] += 1

    clear = state["hp"] >= story.CLEAR_HP and state["brain"] >= story.CLEAR_BRAIN
    for line in story.CLEAR_TEXT if clear else story.FAIL_TEXT:
        await say(line, "picture-1", state)
    delete_save()


async def main():
    while True:
        state = await title()
        if state is None:
            state = {"name": await input_name(), "turn": 1,
                     "hp": story.START_HP, "brain": story.START_BRAIN}
            await fade_in(story.INTRO[0][0], state)
            for picture, lines in story.INTRO:
                for line in lines:
                    await say(line, picture, state)
        await play(state)


if __name__ == "__main__":
    asyncio.run(main())