import json
import os


def load_config(config_path="config.json"):
    if not os.path.exists(config_path):
        print(f"Config file {config_path} not found.")
        return None
    with open(config_path, "r", encoding="utf-8") as f:
        return json.load(f)
