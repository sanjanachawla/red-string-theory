"""
allows you to run the package independently from the command line
"""

import argparse
import json

from . import matches, parse_google


def load(path: str) -> list:
    """Load a JSON file and parse it into observations."""

    with open(path, "r", encoding="utf-8-sig") as file:
        data = json.load(file)  

    return parse_google(data)


def main():
    parser = argparse.ArgumentParser(
        description="Find all qualifying observation pairs between two people."
    )

    parser.add_argument(
        "left",
        type=str,
        help="Path to the first person's Google Timeline JSON file"
    )

    parser.add_argument(
        "right",
        type=str,
        help="Path to the second person's Google Timeline JSON file"
    )

    parser.add_argument(
        "--radius",
        type=float,
        default=50,
        help="Maximum distance in meters for a match (default: 50)"
    )

    parser.add_argument(
        "--gap",
        type=float,
        default=0,
        help="Maximum time gap in seconds for a match (default: 0)"
    )

    parser.add_argument(
        "--coordinates",
        action="store_true",
        help="Include coordinates in the output"
    )

    args = parser.parse_args()

    left_observations = load(args.left)
    right_observations = load(args.right)

    matches_list = matches(
        left_observations,
        right_observations,
        radius_m=args.radius,
        gap_s=args.gap,
    )

    for match in matches_list:
        print(json.dumps(match))

if __name__ == "__main__":
    main()
