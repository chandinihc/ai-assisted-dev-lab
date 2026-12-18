import argparse
import csv
from collections import Counter, defaultdict
from pathlib import Path


SINGER_COLUMN = "Favourite singer"


def canonical_name(name):
    """Normalize a singer name for consistent counting."""
    return " ".join(name.split()).casefold()


def display_name(name):
    return " ".join(name.split()).title()


def read_votes(csv_path):
    section_votes = defaultdict(Counter)
    section_names = defaultdict(dict)
    all_votes = Counter()
    all_names = {}

    with csv_path.open("r", encoding="utf-8-sig", newline="") as csv_file:
        reader = csv.DictReader(csv_file)
        if SINGER_COLUMN not in reader.fieldnames:
            raise ValueError(
                f"Could not find '{SINGER_COLUMN}' in {csv_path.name}"
            )
        if "Section" not in reader.fieldnames:
            raise ValueError(
                f"Could not find 'Section' in {csv_path.name}"
            )

        for row in reader:
            section = " ".join((row.get("Section") or "").split())
            raw_singers = (row.get(SINGER_COLUMN) or "").strip()
            if not section or not raw_singers:
                continue

            # A few responses contain multiple singers separated by commas.
            for raw_singer in raw_singers.split(","):
                singer = " ".join(raw_singer.split())
                if not singer:
                    continue

                key = canonical_name(singer)
                section_votes[section][key] += 1
                all_votes[key] += 1

                section_names[section].setdefault(
                    key, display_name(singer)
                )
                all_names.setdefault(key, display_name(singer))

    return section_votes, section_names, all_votes, all_names


def winners(votes):
    if not votes:
        return [], 0
    highest = max(votes.values())
    return [key for key, count in votes.items() if count == highest], highest


def print_results(section_votes, section_names, all_votes, all_names):
    for section in sorted(section_votes, key=lambda value: (value.isdigit(), int(value) if value.isdigit() else value)):
        votes = section_votes[section]
        top_keys, top_count = winners(votes)
        total = sum(votes.values())
        top_names = [section_names[section][key] for key in top_keys]
        is_majority = top_count * 2 > total

        print(
            f"Section {section}: {', '.join(top_names)} "
            f"(majority)" if is_majority else
            f"Section {section}: {', '.join(top_names)} "
            f"(plurality)"
        )
        print(
            f"  Votes: {top_count}/{total}; "
            f"favorite singer(s): {', '.join(top_names)}"
        )

    top_keys, top_count = winners(all_votes)
    total = sum(all_votes.values())
    top_names = [all_names[key] for key in top_keys]
    if top_keys:
        label = "majority" if top_count * 2 > total else "plurality"
        print(
            f"Overall: {', '.join(top_names)} ({label})"
        )
        print(f"  Votes: {top_count}/{total}")


def main():
    default_csv = Path(__file__).with_name("Class survey.csv")
    parser = argparse.ArgumentParser(
        description="Find the favorite singer in each class section."
    )
    parser.add_argument(
        "csv_path",
        nargs="?",
        type=Path,
        default=default_csv,
        help="Path to the survey CSV",
    )
    args = parser.parse_args()

    try:
        results = read_votes(args.csv_path)
        print_results(*results)
    except (OSError, csv.Error, ValueError) as error:
        parser.error(str(error))


if __name__ == "__main__":
    main()
