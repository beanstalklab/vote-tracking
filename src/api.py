import requests


def fetch_html(url):
    try:
        headers = {
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36"
        }
        response = requests.get(url, headers=headers, timeout=30)
        response.raise_for_status()
        return response.text
    except Exception as e:
        print(f"Error fetching URL: {e}")
        return None


def fetch_candidates_from_api(event_id):
    url = f"https://eventista-platform-api.1vote.vn/v1/internal/tenants/lsvBBR/products?eventId={event_id}"
    try:
        headers = {
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36",
            "Referer": "https://srfashionawards2026.1vote.vn/",
        }
        response = requests.get(url, headers=headers, timeout=30)
        if response.status_code == 200:
            data = response.json()
            products = data.get("data", {}).get("products", [])
            return products
        return []
    except Exception as e:
        print(f"Error fetching API for event {event_id}: {e}")
        return []
