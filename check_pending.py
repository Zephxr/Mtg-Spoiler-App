"""
Report which tracked sets still have cards the bot would send to Discord.

Uses the same rules as mtg.py / process_sets:
  - Active sets = entries in all_sets.txt that are not listed in old_sets.txt
  - Pending cards = cards on the spoiler page not yet recorded in sets/<set>.txt

Usage:
  python check_pending.py
  python check_pending.py --refresh   # also refresh set list from magicspoiler.com
  python check_pending.py --cards     # print pending card names
"""

import argparse
import os
import time
from bs4 import BeautifulSoup
from scrape_utils import fetch_url

SPOILERS_URL = "https://www.magicspoiler.com/mtg-spoilers/"


def load_lines(path):
    if not os.path.exists(path):
        return []
    with open(path, "r", encoding="utf-8") as f:
        return [line.strip() for line in f if line.strip()]


def refresh_all_sets(script_dir, old_sets):
    print(f"Refreshing set list from {SPOILERS_URL} ...")
    response = fetch_url(SPOILERS_URL)
    soup = BeautifulSoup(response.content, "html.parser")

    all_sets = set(load_lines(os.path.join(script_dir, "all_sets.txt")))
    for a_tag in soup.find_all("a", href=True):
        if a_tag.find("div", class_="upcoming-set"):
            set_id = a_tag["href"].strip("/").split("/")[-1]
            if set_id not in old_sets:
                all_sets.add(set_id)

    all_sets_path = os.path.join(script_dir, "all_sets.txt")
    with open(all_sets_path, "w", encoding="utf-8") as f:
        for item in sorted(all_sets):
            f.write(item + "\n")
    print(f"Updated {all_sets_path} ({len(all_sets)} sets)")
    return all_sets


def get_site_cards(set_id):
    set_url = f"https://www.magicspoiler.com/mtg-set/{set_id}/"
    response = fetch_url(set_url)
    soup = BeautifulSoup(response.content, "html.parser")
    cards = []
    for card in soup.find_all("article", class_="set-card-2"):
        title_tag = card.find("a", title=True)
        if title_tag:
            cards.append(title_tag["title"])
    return cards


def main():
    parser = argparse.ArgumentParser(
        description="Show sets that still have cards the bot would send."
    )
    parser.add_argument(
        "--refresh",
        action="store_true",
        help="Refresh all_sets.txt from magicspoiler.com before checking",
    )
    parser.add_argument(
        "--cards",
        action="store_true",
        help="List pending card names for each set",
    )
    parser.add_argument(
        "--delay",
        type=float,
        default=1.0,
        help="Seconds to wait between set page requests (default: 1)",
    )
    args = parser.parse_args()

    script_dir = os.path.dirname(os.path.abspath(__file__))
    old_sets = set(load_lines(os.path.join(script_dir, "old_sets.txt")))

    if args.refresh:
        all_sets = refresh_all_sets(script_dir, old_sets)
    else:
        all_sets = set(load_lines(os.path.join(script_dir, "all_sets.txt")))

    active_sets = sorted(s for s in all_sets if s not in old_sets)
    if not active_sets:
        print("No active sets (everything in all_sets.txt is also in old_sets.txt).")
        return

    print(f"Checking {len(active_sets)} active set(s)...\n")

    pending_by_set = {}
    errors = []

    for i, set_id in enumerate(active_sets):
        set_file = os.path.join(script_dir, "sets", f"{set_id}.txt")
        seen = set(load_lines(set_file))

        try:
            site_cards = get_site_cards(set_id)
        except Exception as e:
            errors.append((set_id, str(e)))
            print(f"[ERROR] {set_id}: {e}")
            if i < len(active_sets) - 1:
                time.sleep(args.delay)
            continue

        # Preserve site order, unique pending titles
        pending = []
        seen_pending = set()
        for title in site_cards:
            if title not in seen and title not in seen_pending:
                pending.append(title)
                seen_pending.add(title)

        status = "PENDING" if pending else "caught up"
        print(
            f"[{status}] {set_id}: "
            f"{len(pending)} pending / {len(site_cards)} on site "
            f"({len(seen)} already recorded)"
        )
        if pending:
            pending_by_set[set_id] = pending
            if args.cards:
                for title in pending:
                    print(f"    - {title}")

        if i < len(active_sets) - 1:
            time.sleep(args.delay)

    print("\n" + "=" * 60)
    if pending_by_set:
        print(f"Sets that would still send cards: {len(pending_by_set)}")
        for set_id, cards in pending_by_set.items():
            print(f"  {set_id}: {len(cards)} card(s)")
            if args.cards:
                for title in cards:
                    print(f"    - {title}")
    else:
        print("No pending cards — active sets are fully caught up.")

    if errors:
        print(f"\nFailed to check {len(errors)} set(s):")
        for set_id, err in errors:
            print(f"  {set_id}: {err}")


if __name__ == "__main__":
    main()
