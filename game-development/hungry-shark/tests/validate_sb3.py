"""Validate the generated SB3 without relying on the Scratch GUI.

Checks: valid zip, valid project.json, globally unique block IDs, valid
next/parent/input links, declared variables/broadcasts, existing assets and
matching MD5 filenames, and usable monitors.
"""

from __future__ import annotations

import hashlib
import json
import sys
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SB3 = ROOT / "output" / "Game_Final.sb3"

PRIMITIVES = {4, 5, 6, 7, 8, 9, 10, 11, 12, 13}
ID_FIELDS = {"VARIABLE", "LIST", "BROADCAST_OPTION"}


def fail(message: str, errors: list[str]) -> None:
    errors.append(message)


def validate() -> list[str]:
    errors: list[str] = []
    if not SB3.exists():
        return [f"Missing {SB3}"]

    with zipfile.ZipFile(SB3) as zf:
        names = set(zf.namelist())
        if "project.json" not in names:
            return ["project.json is missing from the SB3 archive"]
        try:
            project = json.loads(zf.read("project.json"))
        except json.JSONDecodeError as exc:
            return [f"project.json is not valid JSON: {exc}"]

        for name in sorted(names - {"project.json"}):
            digest = hashlib.md5(zf.read(name)).hexdigest()
            expected = name.split(".")[0]
            if digest != expected:
                fail(f"Asset {name} does not match its MD5 filename", errors)

        all_block_ids: set[str] = set()
        known_vars: set[str] = set()
        known_broadcasts: set[str] = set()

        for target in project.get("targets", []):
            target_name = target.get("name", "?")
            for var_id in target.get("variables", {}):
                known_vars.add(var_id)
            for list_id in target.get("lists", {}):
                known_vars.add(list_id)
            for broadcast_id in target.get("broadcasts", {}):
                known_broadcasts.add(broadcast_id)

            for asset in target.get("costumes", []) + target.get("sounds", []):
                md5ext = asset.get("md5ext")
                if not md5ext or md5ext not in names:
                    fail(f"[{target_name}] Missing asset {md5ext}", errors)
                if asset.get("assetId") != str(md5ext).split(".")[0]:
                    fail(f"[{target_name}] assetId mismatch for {md5ext}", errors)

        for target in project.get("targets", []):
            target_name = target.get("name", "?")
            blocks = target.get("blocks", {})
            for block_id, block in blocks.items():
                if block_id in all_block_ids:
                    fail(f"Duplicate block ID {block_id}", errors)
                all_block_ids.add(block_id)
                if not isinstance(block, dict):
                    fail(f"[{target_name}] Block {block_id} is not an object", errors)
                    continue

                for key in ("next", "parent"):
                    ref = block.get(key)
                    if ref is not None and ref not in blocks:
                        fail(f"[{target_name}] {block_id}.{key} points to unknown block {ref}", errors)

                for input_name, value in block.get("inputs", {}).items():
                    if not isinstance(value, list) or len(value) < 2:
                        fail(f"[{target_name}] {block_id}.{input_name} has invalid input format", errors)
                        continue
                    kind = value[0]
                    if kind not in (1, 2, 3):
                        fail(f"[{target_name}] {block_id}.{input_name} has invalid input type {kind}", errors)
                    for ref in value[1:]:
                        if isinstance(ref, str):
                            if ref not in blocks:
                                fail(f"[{target_name}] {block_id}.{input_name} references unknown block {ref}", errors)
                        elif isinstance(ref, list):
                            if not ref or ref[0] not in PRIMITIVES:
                                fail(f"[{target_name}] {block_id}.{input_name} has unknown primitive {ref[:1]}", errors)
                            if ref[0] in (11, 12, 13) and len(ref) < 3:
                                fail(f"[{target_name}] {block_id}.{input_name} primitive is missing its ID", errors)

                for field_name, value in block.get("fields", {}).items():
                    if field_name in ID_FIELDS and isinstance(value, list) and len(value) > 1:
                        ref = value[1]
                        if field_name == "BROADCAST_OPTION":
                            if ref not in known_broadcasts:
                                fail(f"[{target_name}] {block_id} uses unknown broadcast {ref}", errors)
                        elif ref not in known_vars:
                            fail(f"[{target_name}] {block_id} uses unknown variable {ref}", errors)

            expected_parents = 0
            for block in blocks.values():
                expected_parents += sum(
                    1
                    for value in block.get("inputs", {}).values()
                    if isinstance(value, list) and len(value) > 1 and isinstance(value[1], str)
                )
                expected_parents += 1 if block.get("next") else 0
            actual_parents = sum(1 for block in blocks.values() if block.get("parent"))
            if expected_parents != actual_parents:
                fail(
                    f"[{target_name}] Parent links {actual_parents} != expected {expected_parents}",
                    errors,
                )

        for mon in project.get("monitors", []):
            if mon.get("opcode") == "data_variable" and mon.get("id") not in known_vars:
                fail(f"Monitor {mon.get('id')} references an unknown variable", errors)

        target_names = [t.get("name") for t in project.get("targets", [])]
        if "Stage" not in target_names or "Shark" not in target_names:
            fail("Stage or Shark target is missing", errors)

        opcodes = {
            block.get("opcode")
            for target in project.get("targets", [])
            for block in target.get("blocks", {}).values()
            if isinstance(block, dict)
        }
        for required in (
            "event_whenflagclicked",
            "event_whenbroadcastreceived",
            "control_forever",
            "control_if",
            "sensing_keypressed",
            "sensing_touchingobject",
            "data_changevariableby",
            "sound_play",
            "looks_show",
        ):
            if required not in opcodes:
                fail(f"Required gameplay opcode missing: {required}", errors)

    return errors


if __name__ == "__main__":
    problems = validate()
    if problems:
        print("SB3 VALIDATION FAILED")
        for problem in problems:
            print(f" - {problem}")
        sys.exit(1)
    with zipfile.ZipFile(SB3) as zf:
        project = json.loads(zf.read("project.json"))
    print("SB3 VALIDATION PASSED")
    print(f" - targets: {len(project['targets'])}")
    print(f" - blocks: {sum(len(t['blocks']) for t in project['targets'])}")
    print(f" - assets: {len(zf.namelist()) - 1}")
    print(f" - monitors: {len(project['monitors'])}")
