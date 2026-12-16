"""Build game-development/hungry-shark/output/Game_Final.sb3.

Generates PNG/WAV assets with Pillow + the Python standard library, then writes
a Scratch 3.0 project whose entire gameplay is implemented with native Scratch
blocks. Re-running this script always rebuilds the same output from source.
"""

from __future__ import annotations

import hashlib
import json
import math
import random
import struct
import wave
import zipfile
from pathlib import Path
from typing import Any, Callable

from PIL import Image, ImageDraw

from scratch_blocks import (
    IdGen,
    Stack,
    Target,
    costume_ref,
    if_key,
    if_touching,
    if_var_equals,
    if_var_greater,
    sound_ref,
)

ROOT = Path(__file__).resolve().parents[1]
ASSETS = ROOT / "assets"
OUTPUT = ROOT / "output" / "Game_Final.sb3"

STAGE_W, STAGE_H = 480, 360
RATE = 44100

VAR_SCORE = "var-score"
VAR_LIVES = "var-lives"
BC_START = "bc-start"
BC_RESTART = "bc-restart"
BC_GAMEOVER = "bc-game-over"
BC_EAT = "bc-eat"
BC_HIT = "bc-hit"

SHARK_ID = "target-shark"
FISH_A_ID = "target-fish-a"
FISH_B_ID = "target-fish-b"
PREDATOR_ID = "target-predator"

ASSET_FILES: dict[str, Path] = {}
ASSET_META: dict[str, dict[str, Any]] = {}


# ---------------------------------------------------------------------------
# ASSETS
# ---------------------------------------------------------------------------

def save_png(name: str, image: Image.Image) -> dict[str, Any]:
    path = ASSETS / "sprites" / f"{name}.png"
    if name.startswith("ocean"):
        path = ASSETS / "backdrops" / f"{name}.png"
    path.parent.mkdir(parents=True, exist_ok=True)
    image.save(path, format="PNG")
    return register_asset(path, "png")


def save_wav(name: str, samples: list[int]) -> dict[str, Any]:
    path = ASSETS / "sounds" / f"{name}.wav"
    path.parent.mkdir(parents=True, exist_ok=True)
    with wave.open(str(path), "wb") as wav:
        wav.setnchannels(1)
        wav.setsampwidth(2)
        wav.setframerate(RATE)
        wav.writeframes(b"".join(struct.pack("<h", s) for s in samples))
    return register_asset(path, "wav")


def register_asset(path: Path, data_format: str) -> dict[str, Any]:
    data = path.read_bytes()
    asset_id = hashlib.md5(data).hexdigest()
    ASSET_FILES[f"{asset_id}.{data_format}"] = path
    info: dict[str, Any] = {
        "assetId": asset_id,
        "md5ext": f"{asset_id}.{data_format}",
        "dataFormat": data_format,
    }
    if data_format == "wav":
        with wave.open(str(path), "rb") as wav:
            info["rate"] = wav.getframerate()
            info["sampleCount"] = wav.getnframes()
        info["format"] = ""
    return info


def make_backdrop() -> dict[str, Any]:
    img = Image.new("RGBA", (STAGE_W, STAGE_H))
    draw = ImageDraw.Draw(img)
    for y in range(STAGE_H):
        t = y / STAGE_H
        r = int(6 + 8 * t)
        g = int(51 - 18 * t)
        b = int(97 - 32 * t)
        draw.line([(0, y), (STAGE_W, y)], fill=(r, g, b, 255))

    # Light rays from the surface.
    for i, x in enumerate((35, 120, 250, 390)):
        draw.polygon(
            [(x, 0), (x + 42, 0), (x + 95, 250), (x - 55, 250)],
            fill=(124, 240, 61, 10 + i * 3),
        )

    # Sandy sea floor.
    draw.polygon(
        [(0, 328), (60, 318), (140, 330), (235, 315), (330, 328), (420, 316), (480, 326), (480, 360), (0, 360)],
        fill=(194, 175, 121, 255),
    )
    for x in range(0, STAGE_W, 24):
        draw.ellipse((x, 340, x + 10, 345), fill=(168, 147, 98, 160))

    # Seaweed.
    rng = random.Random(12)
    for x in (28, 74, 402, 448):
        for offset in range(0, 3):
            px = x + offset * 7
            points = [(px, 330), (px - 6, 292), (px + 6, 258), (px - 4, 226 + rng.randint(-8, 8))]
            draw.line(points, fill=(38, 132, 92, 210), width=4, joint="curve")
            draw.ellipse((px - 9, 220, px + 6, 236), fill=(47, 158, 105, 210))

    # Bubbles.
    for x, y, r in ((90, 90, 6), (112, 60, 3), (300, 120, 5), (322, 92, 3), (410, 180, 7), (432, 150, 4)):
        draw.ellipse((x - r, y - r, x + r, y + r), outline=(210, 245, 255, 170), width=2)

    # Distant fish silhouettes.
    for x, y in ((180, 70), (205, 78), (360, 60)):
        draw.ellipse((x, y, x + 12, y + 6), fill=(120, 190, 210, 90))
        draw.polygon([(x, y + 3), (x - 6, y), (x - 6, y + 6)], fill=(120, 190, 210, 90))

    return save_png("ocean", img)


def draw_fish(
    size: tuple[int, int],
    body_color: tuple[int, int, int, int],
    fin_color: tuple[int, int, int, int],
    *,
    big_jaw: bool = False,
) -> Image.Image:
    w, h = size
    img = Image.new("RGBA", size, (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    cy = h // 2
    tail = int(w * 0.18)
    d.polygon([(tail, cy), (0, cy - h // 2), (2, cy + h // 2)], fill=fin_color)
    d.ellipse((tail - 3, 2, w - 5, h - 2), fill=body_color, outline=(235, 248, 255, 200), width=2)
    d.polygon([(w // 2, 2), (w // 2 + 8, -1), (w // 2 + 11, 8)], fill=fin_color)
    d.polygon([(w // 2 - 2, h - 2), (w // 2 + 8, h + 1), (w // 2 + 10, h - 8)], fill=fin_color)
    d.line([(tail + 4, cy - 5), (tail + 8, cy + 5)], fill=(20, 50, 70, 150), width=2)
    ex = w - int(w * 0.22)
    d.ellipse((ex, cy - 6, ex + 6, cy), fill=(255, 255, 255, 255))
    d.ellipse((ex + 2, cy - 5, ex + 5, cy - 2), fill=(15, 25, 35, 255))
    if big_jaw:
        d.polygon(
            [(w - 12, cy - 1), (w - 3, cy - 4), (w - 10, cy + 7), (w - 16, cy + 5)],
            fill=(70, 15, 20, 255),
        )
        for i in range(3):
            x = w - 12 + i * 4
            d.polygon([(x, cy - 1), (x + 2, cy + 2), (x + 4, cy - 1)], fill=(255, 255, 255, 255))
    else:
        d.arc((w - 18, cy - 3, w - 4, cy + 8), 190, 350, fill=(30, 60, 80, 200), width=2)
    return img


def make_shark(mouth_open: bool) -> dict[str, Any]:
    w, h = 84, 48
    img = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    body = (111, 168, 201, 255)
    fin = (74, 130, 166, 255)
    d.polygon([(22, h // 2), (0, 8), (4, h - 8)], fill=fin)
    d.ellipse((18, 6, w - 6, h - 6), fill=body, outline=(222, 244, 255, 230), width=2)
    d.polygon([(42, 7), (52, -2), (58, 12)], fill=fin)
    d.polygon([(40, h - 8), (52, h + 1), (56, h - 12)], fill=fin)
    for gx in (30, 36):
        d.line([(gx, 18), (gx + 2, 30)], fill=(45, 92, 125, 190), width=2)
    ex = w - 22
    d.ellipse((ex, 15, ex + 8, 23), fill=(255, 255, 255, 255))
    d.ellipse((ex + 3, 17, ex + 6, 21), fill=(12, 20, 28, 255))
    if mouth_open:
        d.polygon([(w - 22, 27), (w - 4, 30), (w - 21, 40), (w - 28, 36)], fill=(86, 18, 26, 255))
        for i in range(5):
            x = w - 23 + i * 4
            d.polygon([(x, 28), (x + 2, 33), (x + 4, 29)], fill=(255, 255, 255, 255))
            d.polygon([(x + 1, 38), (x + 3, 34), (x + 5, 38)], fill=(255, 255, 255, 255))
    else:
        d.line([(w - 25, 32), (w - 6, 32)], fill=(35, 70, 95, 220), width=2)
    return save_png(f"shark-{'open' if mouth_open else 'closed'}", img)


def make_chomp() -> list[int]:
    rng = random.Random(7)
    out: list[int] = []
    for i in range(int(RATE * 0.13)):
        t = i / RATE
        decay = math.exp(-t * 26)
        noise = rng.uniform(-1, 1) * decay
        tone = math.sin(2 * math.pi * 190 * t) * decay * 0.55
        out.append(int(max(-1, min(1, noise * 0.5 + tone)) * 26000))
    return out


def make_hit() -> list[int]:
    rng = random.Random(11)
    out: list[int] = []
    n = int(RATE * 0.3)
    phase = 0.0
    for i in range(n):
        t = i / RATE
        freq = 320 - 260 * (i / n)
        phase += 2 * math.pi * freq / RATE
        decay = math.exp(-t * 9)
        value = math.sin(phase) * decay + rng.uniform(-1, 1) * decay * 0.18
        out.append(int(value * 25000))
    return out


def make_gameover() -> list[int]:
    out: list[int] = []
    notes = ((392, 0.14), (330, 0.14), (262, 0.16), (196, 0.30))
    for freq, duration in notes:
        for i in range(int(RATE * duration)):
            t = i / RATE
            env = min(1.0, t * 40) * math.exp(-t * 3.2)
            value = math.sin(2 * math.pi * freq * t) * 0.7 + math.sin(4 * math.pi * freq * t) * 0.18
            out.append(int(value * env * 22000))
    return out


def build_assets() -> dict[str, dict[str, Any]]:
    ASSET_FILES.clear()
    return {
        "ocean": make_backdrop(),
        "shark_closed": make_shark(False),
        "shark_open": make_shark(True),
        "fish_a": save_png("fish-a", draw_fish((44, 24), (255, 159, 67, 255), (230, 110, 40, 255))),
        "fish_b": save_png("fish-b", draw_fish((40, 22), (255, 209, 102, 255), (235, 170, 60, 255))),
        "predator": save_png("predator", draw_fish((64, 36), (139, 58, 58, 255), (96, 36, 36, 255), big_jaw=True)),
        "chomp": save_wav("chomp", make_chomp()),
        "hit": save_wav("hit", make_hit()),
        "gameover": save_wav("gameover", make_gameover()),
    }


# ---------------------------------------------------------------------------
# SCRATCH PROJECT
# ---------------------------------------------------------------------------

def costume(name: str, asset: dict[str, Any], w: int, h: int) -> dict[str, Any]:
    return {
        "assetId": asset["assetId"],
        "name": name,
        "bitmapResolution": 1,
        "md5ext": asset["md5ext"],
        "dataFormat": "png",
        "rotationCenterX": w // 2,
        "rotationCenterY": h // 2,
    }


def sound(name: str, asset: dict[str, Any]) -> dict[str, Any]:
    return {
        "assetId": asset["assetId"],
        "name": name,
        "dataFormat": "wav",
        "format": "",
        "rate": asset["rate"],
        "sampleCount": asset["sampleCount"],
        "md5ext": asset["md5ext"],
    }


def broadcast(stack: Stack, name: str, broadcast_id: str) -> str:
    return stack.add(
        "event_broadcast",
        inputs={"BROADCAST_INPUT": Target.broadcast_ref(name, broadcast_id)},
    )


def random_goto(stack: Stack, x0: int, x1: int, y0: int, y1: int) -> str:
    target = stack.target
    block_id = stack.add("motion_gotoxy")
    rx = target.reporter(
        "operator_random",
        inputs={"FROM": Target.num(x0), "TO": Target.num(x1)},
        parent=block_id,
    )
    ry = target.reporter(
        "operator_random",
        inputs={"FROM": Target.num(y0), "TO": Target.num(y1)},
        parent=block_id,
    )
    target.blocks[block_id]["inputs"]["X"] = [2, rx]
    target.blocks[block_id]["inputs"]["Y"] = [2, ry]
    return block_id


def if_position_gt(stack: Stack, axis: str, value: int, body: Callable[[Stack], None]) -> str:
    target = stack.target
    if_id = stack.add("control_if")
    cmp = target.reporter("operator_gt", parent=if_id)
    reporter = target.reporter(f"motion_{axis}position", parent=cmp)
    target.blocks[cmp]["inputs"]["OPERAND1"] = [2, reporter]
    target.blocks[cmp]["inputs"]["OPERAND2"] = Target.num(value)
    target.blocks[if_id]["inputs"]["CONDITION"] = [2, cmp]
    stack.nested(if_id, "SUBSTACK", body)
    return if_id


def if_position_lt(stack: Stack, axis: str, value: int, body: Callable[[Stack], None]) -> str:
    target = stack.target
    if_id = stack.add("control_if")
    cmp = target.reporter("operator_lt", parent=if_id)
    reporter = target.reporter(f"motion_{axis}position", parent=cmp)
    target.blocks[cmp]["inputs"]["OPERAND1"] = [2, reporter]
    target.blocks[cmp]["inputs"]["OPERAND2"] = Target.num(value)
    target.blocks[if_id]["inputs"]["CONDITION"] = [2, cmp]
    stack.nested(if_id, "SUBSTACK", body)
    return if_id


def clamp_shark(stack: Stack) -> None:
    if_position_gt(stack, "x", 220, lambda s: s.add("motion_setx", inputs={"X": Target.num(220)}))
    if_position_lt(stack, "x", -220, lambda s: s.add("motion_setx", inputs={"X": Target.num(-220)}))
    if_position_gt(stack, "y", 160, lambda s: s.add("motion_sety", inputs={"Y": Target.num(160)}))
    if_position_lt(stack, "y", -160, lambda s: s.add("motion_sety", inputs={"Y": Target.num(-160)}))


def movement_key(stack: Stack, key: str, dx: int, dy: int, direction: int | None = None) -> None:
    def body(s: Stack) -> None:
        if direction is not None:
            s.add("motion_pointindirection", inputs={"DIRECTION": Target.num(direction)})
        if dx:
            s.add("motion_changexby", inputs={"DX": Target.num(dx)})
        if dy:
            s.add("motion_changeyby", inputs={"DY": Target.num(dy)})

    if_key(stack, key, body)


def build_stage(ids: IdGen, assets: dict[str, dict[str, Any]]) -> Target:
    stage = Target(
        ids,
        "Stage",
        is_stage=True,
        target_id="target-stage",
        costumes=[costume("ocean", assets["ocean"], STAGE_W, STAGE_H)],
        sounds=[sound("gameover", assets["gameover"])],
    )
    stage.variables[VAR_SCORE] = ["score", 0]
    stage.variables[VAR_LIVES] = ["lives", 3]
    for key, name in (
        (BC_START, "start"),
        (BC_RESTART, "restart"),
        (BC_GAMEOVER, "game-over"),
        (BC_EAT, "eat"),
        (BC_HIT, "hit"),
    ):
        stage.broadcasts[key] = name

    flag = Stack(stage, hat="event_whenflagclicked", x=40, y=60)
    flag.add("data_setvariableto", inputs={"VALUE": Target.num(0)}, fields={"VARIABLE": ["score", VAR_SCORE]})
    flag.add("data_setvariableto", inputs={"VALUE": Target.num(3)}, fields={"VARIABLE": ["lives", VAR_LIVES]})
    broadcast(flag, "start", BC_START)
    forever = flag.add("control_forever")

    def check_game_over(s: Stack) -> None:
        def on_zero(inner: Stack) -> None:
            broadcast(inner, "game-over", BC_GAMEOVER)
            inner.add("control_stop", fields={"STOP_OPTION": ["this script"]})

        if_var_equals(s, "lives", VAR_LIVES, 0, on_zero)

    flag.nested(forever, "SUBSTACK", check_game_over)

    space = Stack(stage, hat="event_whenkeypressed", fields={"KEY_OPTION": ["space", None]}, x=40, y=470)
    space.add("data_setvariableto", inputs={"VALUE": Target.num(0)}, fields={"VARIABLE": ["score", VAR_SCORE]})
    space.add("data_setvariableto", inputs={"VALUE": Target.num(3)}, fields={"VARIABLE": ["lives", VAR_LIVES]})
    broadcast(space, "restart", BC_RESTART)

    over = Stack(
        stage,
        hat="event_whenbroadcastreceived",
        fields={"BROADCAST_OPTION": ["game-over", BC_GAMEOVER]},
        x=40,
        y=700,
    )
    over.add("sound_play", fields=sound_ref("gameover", assets["gameover"]["assetId"]))
    return stage


def build_shark(ids: IdGen, assets: dict[str, dict[str, Any]]) -> Target:
    shark = Target(
        ids,
        "Shark",
        target_id=SHARK_ID,
        layer_order=4,
        costumes=[
            costume("shark-closed", assets["shark_closed"], 84, 48),
            costume("shark-open", assets["shark_open"], 84, 48),
        ],
        sounds=[sound("chomp", assets["chomp"])],
    )

    flag = Stack(shark, hat="event_whenflagclicked", x=300, y=60)
    flag.add("motion_gotoxy", inputs={"X": Target.num(0), "Y": Target.num(0)})
    flag.add("looks_show")
    flag.add(
        "looks_switchcostumeto",
        fields=costume_ref(shark, "shark-closed", assets["shark_closed"]["md5ext"]),
    )

    start = Stack(
        shark,
        hat="event_whenbroadcastreceived",
        fields={"BROADCAST_OPTION": ["start", BC_START]},
        x=300,
        y=280,
    )
    start.add("motion_gotoxy", inputs={"X": Target.num(0), "Y": Target.num(0)})
    start.add("looks_show")
    loop = start.add("control_forever")

    def movement(s: Stack) -> None:
        movement_key(s, "up arrow", 0, 7)
        movement_key(s, "down arrow", 0, -7)
        movement_key(s, "left arrow", -7, 0, -90)
        movement_key(s, "right arrow", 7, 0, 90)
        clamp_shark(s)
        s.add(
            "looks_switchcostumeto",
            fields=costume_ref(s.target, "shark-closed", assets["shark_closed"]["md5ext"]),
        )

    start.nested(loop, "SUBSTACK", movement)

    eat = Stack(
        shark,
        hat="event_whenbroadcastreceived",
        fields={"BROADCAST_OPTION": ["eat", BC_EAT]},
        x=300,
        y=900,
    )
    eat.add("sound_play", fields=sound_ref("chomp", assets["chomp"]["assetId"]))
    eat.add(
        "looks_switchcostumeto",
        fields=costume_ref(shark, "shark-open", assets["shark_open"]["md5ext"]),
    )
    eat.add("control_wait", inputs={"DURATION": Target.num(0.18)})
    eat.add(
        "looks_switchcostumeto",
        fields=costume_ref(shark, "shark-closed", assets["shark_closed"]["md5ext"]),
    )

    hit = Stack(
        shark,
        hat="event_whenbroadcastreceived",
        fields={"BROADCAST_OPTION": ["hit", BC_HIT]},
        x=300,
        y=1090,
    )
    hit.add("looks_hide")
    hit.add("control_wait", inputs={"DURATION": Target.num(0.22)})

    def show_if_alive(inner: Stack) -> None:
        inner.add("looks_show")

    if_var_greater(hit, "lives", VAR_LIVES, 0, show_if_alive)

    over = Stack(
        shark,
        hat="event_whenbroadcastreceived",
        fields={"BROADCAST_OPTION": ["game-over", BC_GAMEOVER]},
        x=300,
        y=1250,
    )
    over.add("looks_hide")
    over.add("control_stop", fields={"STOP_OPTION": ["this script"]})

    restart = Stack(
        shark,
        hat="event_whenbroadcastreceived",
        fields={"BROADCAST_OPTION": ["restart", BC_RESTART]},
        x=300,
        y=1410,
    )
    broadcast(restart, "start", BC_START)
    return shark


def build_fish(
    ids: IdGen,
    assets: dict[str, dict[str, Any]],
    name: str,
    target_id: str,
    costume_name: str,
    asset_key: str,
    start_x: int,
    start_y: int,
    direction: int,
    step: int,
    layer: int,
    x: int,
) -> Target:
    asset = assets[asset_key]
    fish = Target(
        ids,
        name,
        target_id=target_id,
        layer_order=layer,
        costumes=[costume(costume_name, asset, 64 if asset_key == "predator" else 44, 36 if asset_key == "predator" else 24)],
        sounds=[sound("chomp", assets["chomp"])],
    )

    flag = Stack(fish, hat="event_whenflagclicked", x=x, y=60)
    flag.add("looks_hide")

    start = Stack(
        fish,
        hat="event_whenbroadcastreceived",
        fields={"BROADCAST_OPTION": ["start", BC_START]},
        x=x,
        y=220,
    )
    start.add("motion_gotoxy", inputs={"X": Target.num(start_x), "Y": Target.num(start_y)})
    start.add("motion_pointindirection", inputs={"DIRECTION": Target.num(direction)})
    start.add("looks_show")
    loop = start.add("control_forever")

    def behaviour(s: Stack) -> None:
        s.add("motion_movesteps", inputs={"STEPS": Target.num(step)})
        s.add("motion_ifonedgebounce")

        def on_eat(inner: Stack) -> None:
            inner.add(
                "data_changevariableby",
                inputs={"VALUE": Target.num(1)},
                fields={"VARIABLE": ["score", VAR_SCORE]},
            )
            inner.add("sound_play", fields=sound_ref("chomp", assets["chomp"]["assetId"]))
            broadcast(inner, "eat", BC_EAT)
            inner.add("looks_hide")
            inner.add("control_wait", inputs={"DURATION": Target.num(0.9)})
            random_goto(inner, -200, 200, -130, 130)
            inner.add("looks_show")

        if_touching(s, "Shark", SHARK_ID, on_eat)

        def on_dead(inner: Stack) -> None:
            inner.add("looks_hide")
            inner.add("control_stop", fields={"STOP_OPTION": ["this script"]})

        if_var_equals(s, "lives", VAR_LIVES, 0, on_dead)

    start.nested(loop, "SUBSTACK", behaviour)

    over = Stack(
        fish,
        hat="event_whenbroadcastreceived",
        fields={"BROADCAST_OPTION": ["game-over", BC_GAMEOVER]},
        x=x,
        y=900,
    )
    over.add("looks_hide")
    over.add("control_stop", fields={"STOP_OPTION": ["this script"]})

    restart = Stack(
        fish,
        hat="event_whenbroadcastreceived",
        fields={"BROADCAST_OPTION": ["restart", BC_RESTART]},
        x=x,
        y=1060,
    )
    broadcast(restart, "start", BC_START)
    return fish


def build_predator(ids: IdGen, assets: dict[str, dict[str, Any]]) -> Target:
    predator = Target(
        ids,
        "Predator",
        target_id=PREDATOR_ID,
        layer_order=3,
        costumes=[costume("predator", assets["predator"], 64, 36)],
        sounds=[sound("hit", assets["hit"])],
    )

    flag = Stack(predator, hat="event_whenflagclicked", x=900, y=60)
    flag.add("looks_hide")

    start = Stack(
        predator,
        hat="event_whenbroadcastreceived",
        fields={"BROADCAST_OPTION": ["start", BC_START]},
        x=900,
        y=220,
    )
    start.add("motion_gotoxy", inputs={"X": Target.num(-190), "Y": Target.num(110)})
    start.add("motion_pointindirection", inputs={"DIRECTION": Target.num(25)})
    start.add("looks_show")
    loop = start.add("control_forever")

    def behaviour(s: Stack) -> None:
        s.add("motion_movesteps", inputs={"STEPS": Target.num(4)})
        s.add("motion_ifonedgebounce")

        def on_hit(inner: Stack) -> None:
            inner.add(
                "data_changevariableby",
                inputs={"VALUE": Target.num(-1)},
                fields={"VARIABLE": ["lives", VAR_LIVES]},
            )
            inner.add("sound_play", fields=sound_ref("hit", assets["hit"]["assetId"]))
            broadcast(inner, "hit", BC_HIT)
            random_goto(inner, -190, -150, -120, 120)
            inner.add("control_wait", inputs={"DURATION": Target.num(0.7)})

        if_touching(s, "Shark", SHARK_ID, on_hit)

        def on_dead(inner: Stack) -> None:
            inner.add("looks_hide")
            inner.add("control_stop", fields={"STOP_OPTION": ["this script"]})

        if_var_equals(s, "lives", VAR_LIVES, 0, on_dead)

    start.nested(loop, "SUBSTACK", behaviour)

    over = Stack(
        predator,
        hat="event_whenbroadcastreceived",
        fields={"BROADCAST_OPTION": ["game-over", BC_GAMEOVER]},
        x=900,
        y=900,
    )
    over.add("looks_hide")
    over.add("control_stop", fields={"STOP_OPTION": ["this script"]})

    restart = Stack(
        predator,
        hat="event_whenbroadcastreceived",
        fields={"BROADCAST_OPTION": ["restart", BC_RESTART]},
        x=900,
        y=1060,
    )
    broadcast(restart, "start", BC_START)
    return predator


def monitor(var_name: str, var_id: str, y: int) -> dict[str, Any]:
    return {
        "id": var_id,
        "mode": "default",
        "opcode": "data_variable",
        "params": {"VARIABLE": var_name},
        "spriteName": None,
        "value": 0,
        "width": 0,
        "height": 0,
        "x": 8,
        "y": y,
        "visible": True,
        "sliderMin": 0,
        "sliderMax": 100,
        "isDiscrete": True,
        "min": 0,
        "max": 100,
    }


def build_project() -> dict[str, Any]:
    assets = build_assets()
    ids = IdGen()

    stage = build_stage(ids, assets)
    shark = build_shark(ids, assets)
    fish_a = build_fish(
        ids, assets, "Fish A", FISH_A_ID, "fish-a", "fish_a", -150, 80, 90, 3, 2, 600
    )
    fish_b = build_fish(
        ids, assets, "Fish B", FISH_B_ID, "fish-b", "fish_b", 150, -90, -90, 4, 1, 900
    )
    predator = build_predator(ids, assets)

    return {
        "targets": [t.to_json() for t in (stage, predator, fish_a, fish_b, shark)],
        "monitors": [monitor("score", VAR_SCORE, 8), monitor("lives", VAR_LIVES, 34)],
        "extensions": [],
        "meta": {"semver": "3.0.0", "vm": "0.2.0", "agent": "opencode build_sb3.py"},
    }


def write_sb3(project: dict[str, Any]) -> None:
    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    payload = json.dumps(project, ensure_ascii=False, separators=(",", ":")).encode("utf-8")
    with zipfile.ZipFile(OUTPUT, "w", compression=zipfile.ZIP_DEFLATED) as zf:
        zf.writestr("project.json", payload)
        for name, path in ASSET_FILES.items():
            zf.write(path, arcname=name)


if __name__ == "__main__":
    generated = build_project()
    write_sb3(generated)
    print(f"Wrote {OUTPUT} ({OUTPUT.stat().st_size} bytes)")
    print(f"Targets: {len(generated['targets'])}, assets: {len(ASSET_FILES)}")
