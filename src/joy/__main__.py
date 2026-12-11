import argparse
import json
from pathlib import Path
import sqlite3
import sys
from .core import DISCLAIMER, build_handoff
from .json_input import load_json
from .timeline import SnapshotUnavailable, SyntheticTimeline


def main(argv=None):
    argv = sys.argv[1:] if argv is None else list(argv)
    action = argv[1] if len(argv) > 1 and argv[0] == "timeline" else None
    timeline = action in {"handoff", "snapshot", "export", "delete"}
    parser = argparse.ArgumentParser(description="Research-only veterinary handoff")
    if timeline:
        parser.prog = f"joy timeline {action}"
        parser.add_argument("--db", type=Path, required=True)
        parser.add_argument("--animal", required=True)
        if action == "handoff":
            parser.add_argument("--episode", required=True)
            view = parser.add_mutually_exclusive_group(required=True)
            view.add_argument("--as-of")
            view.add_argument("--snapshot")
            parser.add_argument("--cutoff-sequence", type=int)
        elif action == "snapshot":
            parser.add_argument("--episode", required=True)
            parser.add_argument("--as-of", required=True)
        elif action == "delete":
            parser.add_argument("--confirm", action="store_true")
        args = parser.parse_args(argv[2:])
    else:
        parser.add_argument("case", type=Path, help="Local structured JSON file")
        args = parser.parse_args(argv)
    try:
        if action == "delete":
            if not args.confirm:
                raise ValueError("Deletion requires --confirm")
            with SyntheticTimeline(args.db, require_current=True) as db:
                if not db.delete_animal(args.animal):
                    raise ValueError("Unknown synthetic animal")
            report = {"animal_id": args.animal, "deleted": True}
        elif action == "export":
            with SyntheticTimeline(args.db, read_only=True) as db:
                report = db.export_animal_bundle(args.animal)
        elif action == "snapshot":
            with SyntheticTimeline(args.db, require_current=True) as db:
                snapshot_id = db.capture_episode_snapshot(args.animal, args.episode, args.as_of)
            report = {"snapshot_id": snapshot_id}
        elif action == "handoff":
            with SyntheticTimeline(args.db, read_only=True) as db:
                report = db.episode_handoff(args.animal, args.episode, args.as_of,
                                            cutoff_sequence=args.cutoff_sequence,
                                            snapshot_id=args.snapshot)
        else:
            report = build_handoff(load_json(args.case))
        print(json.dumps(report, indent=2, allow_nan=False, ensure_ascii=False))
    except (ValueError, OSError, UnicodeError, RecursionError, sqlite3.Error) as exc:
        message = ("Historical snapshot unavailable for this database and episode; no assessment performed."
                   if isinstance(exc, SnapshotUnavailable)
                   else "Input could not be processed; no assessment performed.")
        print(json.dumps({"error": message,
                          "disclaimer": DISCLAIMER,
                          "next_step": "Contact a veterinarian. If seriously ill, seek immediate veterinary care."}), file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
