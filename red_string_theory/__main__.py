import argparse
import json

from . import matches, encounters, parse_google


def load(path):
    """Load and parse a Google Timeline export."""

    with open(path, encoding="utf-8-sig") as file:
        data = json.load(file)

    return parse_google(data)


def main():

    parser = argparse.ArgumentParser(
        description="Find historical encounters between two people"
    )

    parser.add_argument(
        "left",
        help="First person's location history"
    )

    parser.add_argument(
        "right",
        help="Second person's location history"
    )

    parser.add_argument(
        "--radius-m",
        type=float,
        default=50,
        help="Local matching radius in metres"
    )

    parser.add_argument(
        "--travel-radius-m",
        type=float,
        default=25_000,
        help="Travel matching radius in metres"
    )

    parser.add_argument(
        "--merge-gap-s",
        type=float,
        default=300,
        help="Maximum time between consecutive matches"
    )

    parser.add_argument(
        "--merge-radius-m",
        type=float,
        default=100,
        help="Maximum distance between merged local matches"
    )

    parser.add_argument(
        "--travel-bonus",
        type=float,
        default=25,
        help="Additional points for travel encounters"
    )

    parser.add_argument(
        "--gap-s",
        type=float,
        default=0,
        help="Time tolerance for raw matches"
    )

    parser.add_argument(
        "--raw",
        action="store_true",
        help="Return individual matches without merging or scoring"
    )

    parser.add_argument(
        "--coordinates",
        action="store_true",
        help="Include coordinates in the output"
    )

    args = parser.parse_args()

    try:
        person_a = load(args.left)
        person_b = load(args.right)

        if args.raw:

            results = matches(
                person_a,
                person_b,
                radius_m=args.radius_m,
                gap_s=args.gap_s
            )

        else:

            results = encounters(
                person_a,
                person_b,
                radius_m=args.radius_m,
                travel_radius_m=args.travel_radius_m,
                merge_gap_s=args.merge_gap_s,
                merge_radius_m=args.merge_radius_m,
                travel_bonus=args.travel_bonus
            )

        for result in results:

            if not args.coordinates:
                result.pop("location", None)

            print(json.dumps(result, indent=4))

    except (OSError, ValueError, OverflowError) as error:
        parser.error(str(error))


if __name__ == "__main__":
    main()