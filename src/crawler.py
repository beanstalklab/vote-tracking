import time
from datetime import datetime
from src.api import fetch_html, fetch_candidates_from_api
from src.parser import extract_categories, filter_candidates
from src.storage import load_state, save_state, update_google_sheet_matrix


def run_crawler(config, args):
    url = "https://srfashionawards2026.1vote.vn/bang-xep-hang"
    targets = config.get("targets", [])
    category_targets = config.get("categories", [])
    interval = config.get("interval", 60)

    state = load_state()

    print(f"Starting crawler for {url}")
    print(f"Targets: {targets if targets else 'None'}")
    print(f"Categories: {category_targets if category_targets else 'All (Default)'}")
    print(f"Interval: {interval}s")

    while True:
        print(f"\n--- Update: {datetime.now().strftime('%H:%M:%S')} ---")
        html_content = fetch_html(url)

        if html_content:
            categories = extract_categories(html_content)

            all_candidates = []

            # Determine which categories to fetch
            events_to_fetch = []

            if category_targets:
                for cat_name in category_targets:
                    if cat_name in categories:
                        events_to_fetch.append((cat_name, categories[cat_name]))
                    else:
                        print(f"Warning: Category '{cat_name}' not found.")

            if targets and not category_targets:
                for name, eid in categories.items():
                    events_to_fetch.append((name, eid))

            if not events_to_fetch and not targets:
                default_cat = "THƯƠNG HIỆU THỜI TRANG NỮ CỦA NĂM"
                if default_cat in categories:
                    events_to_fetch.append((default_cat, categories[default_cat]))

            events_to_fetch = list(set(events_to_fetch))

            print(f"Fetching data for {len(events_to_fetch)} categories...")

            # Fetch and process per category to calculate Gaps accurately
            candidates_for_sheet = []

            for cat_name, event_id in events_to_fetch:
                cands = fetch_candidates_from_api(event_id)

                # Find Max Votes in this category
                max_votes = 0
                if cands:
                    max_votes = max([c.get("points", 0) for c in cands])

                for c in cands:
                    keep = False
                    if targets:
                        if c.get("name") in targets or c.get("id") in targets:
                            keep = True
                    elif category_targets:
                        # If filtering only by category, we keep everyone in this category
                        keep = True
                    else:
                        pass

                    if keep:
                        c_id = c.get("id")
                        c_points = c.get("points", 0)

                        # Calculate Gap
                        gap = max_votes - c_points

                        # Calculate Growth
                        prev_points = state.get(c_id, {}).get(
                            "points", c_points
                        )  # Default to current if new
                        if c_id not in state:
                            # First time verify, growth 0
                            growth = 0
                        else:
                            growth = c_points - prev_points

                        # Update State
                        state[c_id] = {
                            "points": c_points,
                            "timestamp": datetime.now().isoformat(),
                        }

                        candidates_for_sheet.append(
                            {
                                "name": c.get("name"),
                                "points": c_points,
                                "growth": growth,
                                "gap": gap,
                            }
                        )

            # Print status
            for c in candidates_for_sheet:
                print(f"{c['name']}: {c['points']} votes (Growth: {c['growth']}, Gap: {c['gap']})")

            update_google_sheet_matrix(candidates_for_sheet, config)
            save_state(state)

        else:
            print("Failed to fetch HTML.")

        if args.once:
            break

        time.sleep(interval)
