"""Small helpers for building valid Scratch 3.0 (SB3) project.json files.

Only native Scratch blocks are produced here. No JavaScript is injected into
the project: every gameplay mechanic is expressed as Scratch blocks.
"""

from __future__ import annotations

from typing import Any, Callable


class IdGen:
    """Deterministic, project-unique block ID generator."""

    def __init__(self, prefix: str = "blk") -> None:
        self.prefix = prefix
        self.counter = 0

    def new(self) -> str:
        self.counter += 1
        return f"{self.prefix}{self.counter:06d}"


class Target:
    """A Scratch target (Stage or sprite) holding blocks and metadata."""

    def __init__(
        self,
        ids: IdGen,
        name: str,
        *,
        is_stage: bool = False,
        target_id: str | None = None,
        costumes: list[dict[str, Any]] | None = None,
        sounds: list[dict[str, Any]] | None = None,
        layer_order: int = 0,
        x: int = 0,
        y: int = 0,
        size: int = 100,
        direction: int = 90,
        rotation_style: str = "all around",
    ) -> None:
        self.id = target_id or name
        self.name = name
        self.is_stage = is_stage
        self.blocks: dict[str, dict[str, Any]] = {}
        self.variables: dict[str, list[Any]] = {}
        self.lists: dict[str, list[Any]] = {}
        self.broadcasts: dict[str, str] = {}
        self.comments: dict[str, Any] = {}
        self.costumes = costumes or []
        self.sounds = sounds or []
        self.layer_order = layer_order
        self.x = x
        self.y = y
        self.size = size
        self.direction = direction
        self.rotation_style = rotation_style
        self.ids = ids

    # ---------- primitive input helpers ----------
    @staticmethod
    def num(value: Any) -> list[Any]:
        return [1, [4, value]]  # math_number

    @staticmethod
    def text(value: str) -> list[Any]:
        return [1, [10, value]]  # text

    @staticmethod
    def var_ref(name: str, var_id: str) -> list[Any]:
        return [1, [12, name, var_id]]  # data_variable

    @staticmethod
    def broadcast_ref(name: str, broadcast_id: str) -> list[Any]:
        return [1, [11, name, broadcast_id]]  # event_broadcast_menu

    # ---------- block construction ----------
    def block(
        self,
        opcode: str,
        *,
        inputs: dict[str, Any] | None = None,
        fields: dict[str, Any] | None = None,
        top_level: bool = False,
        shadow: bool = False,
        x: int = 0,
        y: int = 0,
        mutation: dict[str, Any] | None = None,
    ) -> str:
        block_id = self.ids.new()
        block: dict[str, Any] = {
            "opcode": opcode,
            "next": None,
            "parent": None,
            "inputs": inputs or {},
            "fields": fields or {},
            "shadow": shadow,
            "topLevel": top_level,
        }
        if top_level:
            block["x"] = x
            block["y"] = y
        if mutation:
            block["mutation"] = mutation
        self.blocks[block_id] = block
        return block_id

    def link(self, first: str, second: str) -> None:
        self.blocks[first]["next"] = second
        self.blocks[second]["parent"] = first

    def attach(self, parent: str, input_name: str, child: str) -> None:
        self.blocks[parent]["inputs"][input_name] = [2, child]
        self.blocks[child]["parent"] = parent

    def reporter(
        self,
        opcode: str,
        *,
        inputs: dict[str, Any] | None = None,
        fields: dict[str, Any] | None = None,
        parent: str | None = None,
    ) -> str:
        block_id = self.block(opcode, inputs=inputs, fields=fields)
        if parent:
            self.blocks[block_id]["parent"] = parent
        return block_id

    def to_json(self) -> dict[str, Any]:
        obj: dict[str, Any] = {
            "isStage": self.is_stage,
            "name": "Stage" if self.is_stage else self.name,
            "variables": self.variables,
            "lists": self.lists,
            "broadcasts": self.broadcasts,
            "blocks": self.blocks,
            "comments": self.comments,
            "currentCostume": 0,
            "costumes": self.costumes,
            "sounds": self.sounds,
            "volume": 100,
            "layerOrder": self.layer_order,
        }
        if self.is_stage:
            obj.update(
                {
                    "tempo": 60,
                    "videoTransparency": 50,
                    "videoState": "off",
                    "textToSpeechLanguage": None,
                }
            )
        else:
            obj.update(
                {
                    "visible": True,
                    "x": self.x,
                    "y": self.y,
                    "size": self.size,
                    "direction": self.direction,
                    "draggable": False,
                    "rotationStyle": self.rotation_style,
                }
            )
        return obj


class Stack:
    """Helper for assembling a top-level script stack."""

    def __init__(
        self,
        target: Target,
        *,
        hat: str | None = None,
        fields: dict[str, Any] | None = None,
        x: int = 0,
        y: int = 0,
    ) -> None:
        self.target = target
        self.head: str | None = None
        self.prev: str | None = None
        if hat:
            self.prev = target.block(hat, fields=fields, top_level=True, x=x, y=y)
            self.head = self.prev

    def add(
        self,
        opcode: str,
        *,
        inputs: dict[str, Any] | None = None,
        fields: dict[str, Any] | None = None,
    ) -> str:
        block_id = self.target.block(opcode, inputs=inputs, fields=fields)
        if self.prev:
            self.target.link(self.prev, block_id)
        else:
            self.head = block_id
        self.prev = block_id
        return block_id

    def nested(self, parent: str, input_name: str, build: Callable[["Stack"], None]) -> str | None:
        sub = Stack(self.target)
        build(sub)
        if sub.head:
            self.target.attach(parent, input_name, sub.head)
        return sub.head


# ---------- condition helpers ----------

def if_key(stack: Stack, key: str, body: Callable[[Stack], None]) -> str:
    target = stack.target
    if_id = stack.add("control_if")
    key_block = target.reporter(
        "sensing_keypressed", fields={"KEY_OPTION": [key, None]}, parent=if_id
    )
    target.blocks[if_id]["inputs"]["CONDITION"] = [2, key_block]
    stack.nested(if_id, "SUBSTACK", body)
    return if_id


def if_touching(
    stack: Stack, sprite_name: str, sprite_target_id: str, body: Callable[[Stack], None]
) -> str:
    target = stack.target
    if_id = stack.add("control_if")
    touch_block = target.reporter(
        "sensing_touchingobject",
        fields={"TOUCHINGOBJECTMENU": [sprite_name, sprite_target_id]},
        parent=if_id,
    )
    target.blocks[if_id]["inputs"]["CONDITION"] = [2, touch_block]
    stack.nested(if_id, "SUBSTACK", body)
    return if_id


def if_var_equals(
    stack: Stack,
    var_name: str,
    var_id: str,
    value: Any,
    body: Callable[[Stack], None],
) -> str:
    target = stack.target
    if_id = stack.add("control_if")
    compare = target.reporter(
        "operator_equals",
        inputs={"OPERAND1": Target.var_ref(var_name, var_id), "OPERAND2": Target.num(value)},
        parent=if_id,
    )
    target.blocks[if_id]["inputs"]["CONDITION"] = [2, compare]
    stack.nested(if_id, "SUBSTACK", body)
    return if_id


def if_var_greater(
    stack: Stack,
    var_name: str,
    var_id: str,
    value: Any,
    body: Callable[[Stack], None],
) -> str:
    target = stack.target
    if_id = stack.add("control_if")
    compare = target.reporter(
        "operator_gt",
        inputs={"OPERAND1": Target.var_ref(var_name, var_id), "OPERAND2": Target.num(value)},
        parent=if_id,
    )
    target.blocks[if_id]["inputs"]["CONDITION"] = [2, compare]
    stack.nested(if_id, "SUBSTACK", body)
    return if_id


def if_var_less(
    stack: Stack,
    var_name: str,
    var_id: str,
    value: Any,
    body: Callable[[Stack], None],
) -> str:
    target = stack.target
    if_id = stack.add("control_if")
    compare = target.reporter(
        "operator_lt",
        inputs={"OPERAND1": Target.var_ref(var_name, var_id), "OPERAND2": Target.num(value)},
        parent=if_id,
    )
    target.blocks[if_id]["inputs"]["CONDITION"] = [2, compare]
    stack.nested(if_id, "SUBSTACK", body)
    return if_id


def costume_ref(target: Target, costume_name: str, md5ext: str) -> dict[str, Any]:
    return {"COSTUME": [costume_name, md5ext.split(".")[0]]}


def sound_ref(name: str, asset_id: str) -> dict[str, Any]:
    return {"SOUND_MENU": [name, asset_id]}
