import argparse
import json
from pathlib import Path
import sys
from .core import DISCLAIMER, build_handoff
from .json_input import load_json


def main(argv=None):
    parser = argparse.ArgumentParser(description="Research-only veterinary handoff")
    parser.add_argument("case", type=Path, help="Local structured JSON file")
    args = parser.parse_args(argv)
    try:
        case = load_json(args.case)
        print(json.dumps(build_handoff(case), indent=2, allow_nan=False, ensure_ascii=False))
    except (ValueError, OSError, UnicodeError, RecursionError):
        print(json.dumps({"error": "Input could not be processed; no assessment performed.",
                          "disclaimer": DISCLAIMER,
                          "next_step": "Contact a veterinarian. If seriously ill, seek immediate veterinary care."}), file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
