#!/usr/bin/env python3
"""Validate public/data/dataset.json structure, links, and Ahnentafel slots."""

from __future__ import annotations

import json
import sys
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DATASET = ROOT / "public" / "data" / "dataset.json"


def fail(errors: list[str], message: str) -> None:
    errors.append(message)


def main() -> int:
    errors: list[str] = []
    try:
        data = json.loads(DATASET.read_text())
    except json.JSONDecodeError as exc:
        print(f"Invalid JSON: {exc}")
        return 1

    people = data.get("people")
    sources = data.get("sources")
    if not isinstance(people, list) or not isinstance(sources, list):
        print("dataset.json is missing people or sources arrays")
        return 1

    person_ids = [person.get("id") for person in people]
    if len(person_ids) != len(set(person_ids)):
        dupes = sorted({pid for pid in person_ids if person_ids.count(pid) > 1})
        fail(errors, f"Duplicate person IDs: {dupes}")

    source_ids = [source.get("id") for source in sources]
    if len(source_ids) != len(set(source_ids)):
        fail(errors, "Duplicate source IDs")

    by_id = {person["id"]: person for person in people if person.get("id")}
    source_set = set(source_ids)
    root_id = data.get("rootPersonId")
    if root_id not in by_id:
        fail(errors, f"rootPersonId {root_id!r} is missing")

    ahnen_owners: dict[int, str] = {}
    required = [
        "id",
        "name",
        "generation",
        "ahnenNumber",
        "ahnenNumbers",
        "parentIds",
        "spouseIds",
        "branch",
        "confidence",
        "living",
        "bio",
        "lifeEvents",
        "sourceIds",
        "artifactIds",
        "notes",
    ]

    for person in people:
        pid = person.get("id", "<missing>")
        for key in required:
            if key not in person:
                fail(errors, f"{pid} missing field {key}")
        if person.get("confidence") not in {"verified", "probable", "uncertain", "family-added"}:
            fail(errors, f"{pid} has unexpected confidence {person.get('confidence')!r}")
        if "mustRead" in person and not isinstance(person.get("mustRead"), bool):
            fail(errors, f"{pid} mustRead must be a boolean")
        if "mustReadReason" in person and person.get("mustReadReason") is not None:
            if not isinstance(person.get("mustReadReason"), str) or not person.get("mustReadReason").strip():
                fail(errors, f"{pid} mustReadReason must be a non-empty string")
            if person.get("mustRead") is not True:
                fail(errors, f"{pid} has mustReadReason without mustRead true")
        if person.get("confidence") != "verified" and not (
            (person.get("confidenceNote") or "").strip() or (person.get("notes") or "").strip()
        ):
            fail(errors, f"{pid} is {person.get('confidence')} but has no confidenceNote/notes")
        for parent_id in person.get("parentIds") or []:
            if parent_id not in by_id:
                fail(errors, f"{pid} parent {parent_id} does not exist")
            if parent_id == pid:
                fail(errors, f"{pid} lists itself as a parent")
        for spouse_id in person.get("spouseIds") or []:
            if spouse_id not in by_id:
                fail(errors, f"{pid} spouse {spouse_id} does not exist")
            elif pid not in (by_id[spouse_id].get("spouseIds") or []):
                fail(errors, f"{pid} spouse link to {spouse_id} is not reciprocal")
        for source_id in person.get("sourceIds") or []:
            if source_id not in source_set:
                fail(errors, f"{pid} source {source_id} does not exist")
        numbers = person.get("ahnenNumbers") or []
        if person.get("ahnenNumber") and person.get("ahnenNumber") not in numbers:
            fail(errors, f"{pid} ahnenNumber is not listed in ahnenNumbers")
        if numbers and person.get("ahnenNumber") != min(numbers):
            fail(errors, f"{pid} ahnenNumber should be the lowest Ahnentafel number")
        for number in numbers:
            if number in ahnen_owners and ahnen_owners[number] != pid:
                fail(errors, f"Ahnentafel {number} claimed by {ahnen_owners[number]} and {pid}")
            ahnen_owners[number] = pid

    # Walk the tree from the root and confirm Ahnentafel assignment, with cycle protection.
    if root_id in by_id:
        seen_walk: set[tuple[str, int]] = set()
        stack: list[tuple[str, int, tuple[str, ...]]] = [(root_id, 1, tuple())]
        reached: set[str] = set()
        while stack:
            pid, number, path = stack.pop()
            if pid in path:
                fail(errors, f"Cycle detected at {pid} via {' -> '.join(path)}")
                continue
            key = (pid, number)
            if key in seen_walk:
                continue
            seen_walk.add(key)
            reached.add(pid)
            person = by_id[pid]
            if number not in (person.get("ahnenNumbers") or []):
                fail(errors, f"{pid} is missing Ahnentafel {number} from tree walk")
            parents = person.get("parentIds") or []
            if len(parents) >= 1:
                stack.append((parents[0], number * 2, path + (pid,)))
            if len(parents) >= 2:
                stack.append((parents[1], number * 2 + 1, path + (pid,)))
        unreachable = [person["id"] for person in people if person["id"] not in reached]
        if unreachable:
            fail(errors, f"People not reachable from root: {unreachable}")

    children = defaultdict(list)
    for person in people:
        for parent_id in person.get("parentIds") or []:
            children[parent_id].append(person["id"])

    print(f"people: {len(people)}")
    print(f"sources: {len(sources)}")
    print(f"shared ancestors: {sum(1 for person in people if len(person.get('ahnenNumbers') or []) > 1)}")
    print(f"must-read stories: {sum(1 for person in people if person.get('mustRead') is True)}")
    print(f"max generation: {max((person.get('generation') or 0) for person in people)}")
    print(f"max Ahnentafel: {max(ahnen_owners) if ahnen_owners else 0}")
    if errors:
        print(f"{len(errors)} error(s):")
        for error in errors:
            print(f" - {error}")
        return 1
    print("dataset validation passed")
    return 0


if __name__ == "__main__":
    sys.exit(main())
