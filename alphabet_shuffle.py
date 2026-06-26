#!/usr/bin/env python3
import argparse
import json
import os
import random
import string
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Optional, TypedDict

ALPHABET = string.ascii_uppercase
TOTAL_RECORDS = len(ALPHABET) * (len(ALPHABET) - 1)  # 650

MARKER_FILENAME = ".alphabet-shuffle-marker"
MARKER_MAGIC = b"ALPHABET-SHUFFLE-STATE-DIR-MARKER-v1\n"
LAST_STATE_FILENAME = ".last-state"
NEXT_STATE_FILENAME = ".next-state"


class StateDict(TypedDict):
    seed: int
    next_dir_letter: str
    next_file_letter: str
    p_test: int
    p_continue: int


class RecordDict(TypedDict):
    dir_letter: str
    file_letter: str
    first_sequence: str
    first_sequence_progress: int
    creation_order: int
    last_sequence: str
    last_sequence_progress: int
    hit_count: int

# 1976-09-05 02:30:00, Eastern Standard Time (fixed UTC-5, no DST adjustment).
SEED_EPOCH = datetime(1976, 9, 5, 2, 30, 0, tzinfo=timezone(timedelta(hours=-5)))


def default_seed() -> int:
    return int((datetime.now(timezone.utc) - SEED_EPOCH).total_seconds())


def atomic_replace(path: Path, data: bytes) -> None:
    tmp = path.with_name(f".tmp-{path.name}")
    tmp.write_bytes(data)
    os.replace(tmp, path)


def setup_state_dir(dir_path: Path) -> None:
    if not dir_path.exists():
        dir_path.mkdir(parents=True)
        atomic_replace(dir_path / MARKER_FILENAME, MARKER_MAGIC)
        return
    if not dir_path.is_dir():
        raise SystemExit(f"error: {dir_path} exists and is not a directory")
    if not any(dir_path.iterdir()):
        atomic_replace(dir_path / MARKER_FILENAME, MARKER_MAGIC)
        return
    marker = dir_path / MARKER_FILENAME
    if not marker.is_file() or marker.read_bytes() != MARKER_MAGIC:
        raise SystemExit(
            f"error: {dir_path} is non-empty and is not a recognized "
            f"alphabet-shuffle state directory (missing or invalid {MARKER_FILENAME})"
        )


def load_last_state(dir_path: Path) -> Optional[StateDict]:
    path = dir_path / LAST_STATE_FILENAME
    if not path.exists():
        return None
    return json.loads(path.read_text())


def save_last_state(dir_path: Path, state: StateDict) -> None:
    next_path = dir_path / NEXT_STATE_FILENAME
    next_path.write_text(json.dumps(state))
    os.replace(next_path, dir_path / LAST_STATE_FILENAME)


def record_path(dir_path: Path, dir_letter: str, file_letter: str) -> Path:
    return dir_path / dir_letter / file_letter


def count_existing_records(dir_path: Path) -> int:
    count = 0
    for dir_letter in ALPHABET:
        letter_dir = dir_path / dir_letter
        if not letter_dir.is_dir():
            continue
        for file_letter in ALPHABET:
            if file_letter == dir_letter:
                continue
            if (letter_dir / file_letter).is_file():
                count += 1
    return count


def write_record(path: Path, data: RecordDict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    atomic_replace(path, json.dumps(data, indent=2).encode())


def shuffle_at(seed: int, progress: int) -> str:
    rng = random.Random(f"{seed}:{progress}".encode())
    letters = list(ALPHABET)
    rng.shuffle(letters)
    return "".join(letters)


def run(dir_path: Path, seed_arg: Optional[int]) -> None:
    setup_state_dir(dir_path)
    state = load_last_state(dir_path)
    count = count_existing_records(dir_path)

    if state is None:
        if count:
            raise SystemExit(
                f"error: {dir_path} has committed records but no {LAST_STATE_FILENAME}; "
                "state directory is corrupt"
            )
        seed = seed_arg if seed_arg is not None else default_seed()
        progress = 0
    else:
        stored_seed = state["seed"]
        if seed_arg is not None and seed_arg != stored_seed:
            raise SystemExit(
                f"error: {dir_path} was started with seed {stored_seed}; "
                f"cannot resume with a different seed ({seed_arg})"
            )
        seed = stored_seed
        pending = record_path(dir_path, state["next_dir_letter"], state["next_file_letter"])
        progress = state["p_continue"] if pending.exists() else state["p_test"]

    print(f"Seed: {seed}", flush=True)

    while count < TOTAL_RECORDS:
        seq = shuffle_at(seed, progress)
        file_letter, dir_letter = seq[0], seq[-1]
        progress_after = progress + 1
        path = record_path(dir_path, dir_letter, file_letter)

        if not path.exists():
            save_last_state(dir_path, {
                "seed": seed,
                "next_dir_letter": dir_letter,
                "next_file_letter": file_letter,
                "p_test": progress,
                "p_continue": progress_after,
            })
            count += 1
            write_record(path, {
                "dir_letter": dir_letter,
                "file_letter": file_letter,
                "first_sequence": seq,
                "first_sequence_progress": progress,
                "creation_order": count,
                "last_sequence": seq,
                "last_sequence_progress": progress,
                "hit_count": 1,
            })
        else:
            record: RecordDict = json.loads(path.read_text())
            if progress > record["last_sequence_progress"]:
                record["last_sequence"] = seq
                record["last_sequence_progress"] = progress
                record["hit_count"] += 1
                write_record(path, record)

        progress = progress_after

    print(f"Done: {count}/{TOTAL_RECORDS} records created.")


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Deterministic, resumable alphabet-shuffle generator."
    )
    parser.add_argument(
        "state_dir",
        type=Path,
        help="Directory to hold progress state and the 650 generated records. "
             "Must not exist, be empty, or already be a recognized state directory.",
    )
    parser.add_argument(
        "--seed",
        type=int,
        default=None,
        help="PRNG seed. Required to match the stored seed if the state directory "
             "is being resumed. Defaults to elapsed seconds since 1976-09-05 02:30:00 "
             "Eastern Standard Time on a fresh run.",
    )
    args = parser.parse_args()
    run(args.state_dir, args.seed)


if __name__ == "__main__":
    main()
