from bs4 import BeautifulSoup
from scrape_utils import fetch_url
import sys
import os


def print_cards_from_set(set_id, output_path=None):
    """
    Args:
        set_id: The set identifier (e.g., 'aetherdrift', 'spider-man')
        output_path: Optional file path to dump the printed text
    """
    lines = []

    def out(msg=""):
        print(msg)
        lines.append(msg)

    out(f"\nFetching cards from set: {set_id}")
    out("=" * 60)

    set_url = f"https://www.magicspoiler.com/mtg-set/{set_id}/"

    try:
        set_response = fetch_url(set_url)
        set_soup = BeautifulSoup(set_response.content, 'html.parser')

        set_name_tag = set_soup.find('h1')
        set_name = set_name_tag.get_text().strip() if set_name_tag else set_id

        out(f"Set Name: {set_name}")
        out("=" * 60)

        cards = set_soup.find_all('article', class_='set-card-2')

        if not cards:
            out(f"No cards found for set '{set_id}'.")
            if output_path:
                with open(output_path, "w", encoding="utf-8") as f:
                    f.write("\n".join(lines) + "\n")
            return

        out(f"\nFound {len(cards)} cards:\n")

        for index, card in enumerate(cards, 1):
            card_title_tag = card.find('a', title=True)

            if card_title_tag:
                card_title = card_title_tag['title']
                card_link = card_title_tag['href']
                card_image_tag = card.find('img', src=True)
                card_image = card_image_tag['src'] if card_image_tag else "No image"

                out(f"{index}. {card_title}")
                out(f"   Link: {card_link}")
                out(f"   Image: {card_image}")
                out()
            else:
                out(f"{index}. [Card title not found]")
                out()

        out("=" * 60)
        out(f"Total cards printed: {len(cards)}")

    except Exception as e:
        error_type = type(e).__name__
        if 'RequestException' in error_type or 'HTTP' in error_type or '403' in str(e) or 'Connection' in error_type:
            out(f"Error fetching set data: {e}")
            if '403' in str(e):
                out("\nNote: 403 Forbidden error detected. This usually means Cloudflare protection is active.")
                out("Try installing cloudscraper: pip install cloudscraper")
            out(f"Please check if the set ID '{set_id}' is correct.")
        else:
            out(f"An error occurred: {e}")

    if output_path:
        with open(output_path, "w", encoding="utf-8") as f:
            f.write("\n".join(lines) + "\n")
        print(f"\nWrote dump to {output_path}")


def main():
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    output_path = None
    for i, arg in enumerate(sys.argv[1:]):
        if arg == "--out" and i + 2 <= len(sys.argv[1:]):
            output_path = sys.argv[i + 2]
            break
        if arg.startswith("--out="):
            output_path = arg.split("=", 1)[1]
            break

    if args:
        set_id = args[0]
    else:
        print("MTG Card Set Printer")
        print("=" * 60)
        print("\nEnter the set ID (e.g., 'aetherdrift', 'spider-man', 'bloomburrow')")
        print("You can find set IDs in all_sets.txt file")
        print("=" * 60)
        set_id = input("\nSet ID: ").strip()

        if not set_id:
            print("Error: Set ID cannot be empty.")
            sys.exit(1)

    if not output_path:
        script_dir = os.path.dirname(os.path.abspath(__file__))
        output_path = os.path.join(script_dir, f"dump_{set_id}.txt")

    print_cards_from_set(set_id, output_path=output_path)


if __name__ == "__main__":
    main()
