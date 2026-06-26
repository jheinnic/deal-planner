#!/usr/bin/env python3
import argparse
import json
from pathlib import Path

from alphabet_shuffle import (
    ALPHABET,
    LAST_STATE_FILENAME,
    MARKER_FILENAME,
    MARKER_MAGIC,
    RecordDict,
    StateDict,
)


def validate_state_dir(dir_path: Path) -> None:
    if not dir_path.is_dir():
        raise SystemExit(f"error: {dir_path} is not a directory")
    marker = dir_path / MARKER_FILENAME
    if not marker.is_file() or marker.read_bytes() != MARKER_MAGIC:
        raise SystemExit(
            f"error: {dir_path} is not a recognized alphabet-shuffle state "
            f"directory (missing or invalid {MARKER_FILENAME})"
        )


def load_seed(dir_path: Path) -> int:
    path = dir_path / LAST_STATE_FILENAME
    if not path.exists():
        raise SystemExit(
            f"error: {dir_path} has committed records but no {LAST_STATE_FILENAME}; "
            "state directory is corrupt"
        )
    state: StateDict = json.loads(path.read_text())
    return state["seed"]


def complete_directories(dir_path: Path) -> dict[str, list[RecordDict]]:
    complete = {}
    for dir_letter in ALPHABET:
        letter_dir = dir_path / dir_letter
        file_letters = [fl for fl in ALPHABET if fl != dir_letter]
        record_paths = [letter_dir / fl for fl in file_letters]
        if all(p.is_file() for p in record_paths):
            complete[dir_letter] = [json.loads(p.read_text()) for p in record_paths]
    return complete


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Inspect an alphabet_shuffle.py state directory and report the "
                     "first-discovered sequence for a seed-derived file within "
                     "whichever directory was first to collect all 25 starting letters."
    )
    parser.add_argument("state_dir", type=Path)
    args = parser.parse_args()

    validate_state_dir(args.state_dir)
    complete = complete_directories(args.state_dir)

    if not complete:
        raise SystemExit(
            "alphabet_shuffle.py needs more time to accumulate content: no "
            "directory has yet found a match for all 25 starting letters."
        )

    seed = load_seed(args.state_dir)

    winner_letter, winner_records = min(
        complete.items(),
        key=lambda item: max(record["creation_order"] for record in item[1]),
    )
    winner_records.sort(key=lambda record: record["creation_order"])

    index = seed % 25
    chosen = winner_records[index]

    print(f"Seed: {seed}")
    print(f"First directory to complete: {winner_letter}")
    print(f"Index (seed % 25): {index} -> file {winner_letter}/{chosen['file_letter']}")
    print(chosen["first_sequence"])


if __name__ == "__main__":
    main()
