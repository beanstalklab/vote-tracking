import argparse
from src.utils import load_config
from src.storage import initialize_sheet, reset_state
from src.crawler import run_crawler


def main():
    parser = argparse.ArgumentParser(description="SR Fashion Awards Crawler")
    parser.add_argument("--once", action="store_true", help="Run only once")
    parser.add_argument("--config", default="config.json", help="Path to config file")
    parser.add_argument("--reset", action="store_true", help="Clear and initialize Google Sheet")
    parser.add_argument("--force", action="store_true", help="Force reset without confirmation")
    args = parser.parse_args()

    config = load_config(args.config)
    if not config:
        return

    if args.reset:
        if args.force:
            initialize_sheet(config)
            reset_state()
        else:
            print("Use --reset --force to confirm deletion.")
        return

    run_crawler(config, args)


if __name__ == "__main__":
    main()
