import json
import urllib.request
from datetime import datetime, timezone

GREENHOUSE_BOARDS = [
    ("Deliveroo", "deliveroo"),
    ("Wise", "transferwise"),
    ("Revolut", "revolut"),
    ("Stripe", "stripe"),
    ("Datadog", "datadog"),
    ("Cloudflare", "cloudflare"),
    ("MongoDB", "mongodb"),
    ("HubSpot", "hubspot"),
    ("Aiven", "aiven"),
    ("Contentsquare", "contentsquare"),
]

LEVER_BOARDS = [
    ("Klarna", "klarna"),
    ("Scalapay", "scalapay"),
    ("Bending Spoons", "bendingspoons"),
    ("Satispay", "satispay"),
    ("Factorial", "factorial"),
    ("Teamtailor", "teamtailor"),
    ("Dockwa", "dockwa"),
    ("Pennylane", "pennylane"),
]

LOCATION_KEYWORDS = [
    "italy",
    "italia",
    "milan",
    "milano",
    "rome",
    "roma",
    "turin",
    "torino",
    "bologna",
    "florence",
    "firenze",
    "naples",
    "napoli",
    "remote - italy",
    "remote, italy",
    "emea",
    "europe",
    "eu remote",
    "remote (eu)",
]


def fetch_json(url: str):
    req = urllib.request.Request(
        url,
        headers={"User-Agent": "Mozilla/5.0 (compatible; JobJetItaliaBot/1.0)"},
    )
    with urllib.request.urlopen(req, timeout=20) as resp:
        return json.loads(resp.read().decode("utf-8"))


def matches_location(loc: str) -> bool:
    text = (loc or "").lower()
    return any(k in text for k in LOCATION_KEYWORDS)


def fetch_greenhouse():
    results = []
    for company, slug in GREENHOUSE_BOARDS:
        url = f"https://boards-api.greenhouse.io/v1/boards/{slug}/jobs"
        try:
            data = fetch_json(url)
            for item in data.get("jobs", []):
                location = (item.get("location") or {}).get("name", "")
                if matches_location(location):
                    results.append(
                        {
                            "title": item.get("title", "").strip(),
                            "company": company,
                            "location": location.strip() or "Italia / Remote",
                            "source": "Greenhouse",
                            "url": item.get("absolute_url", ""),
                        }
                    )
        except Exception as exc:
            print(f"[Greenhouse] Errore su {company} ({slug}): {exc}")
    return results


def fetch_lever():
    results = []
    for company, slug in LEVER_BOARDS:
        url = f"https://api.lever.co/v0/postings/{slug}?mode=json"
        try:
            data = fetch_json(url)
            if not isinstance(data, list):
                continue
            for item in data:
                categories = item.get("categories") or {}
                location = categories.get("location", "")
                if matches_location(location):
                    results.append(
                        {
                            "title": item.get("text", "").strip(),
                            "company": company,
                            "location": location.strip() or "Italia / Remote",
                            "source": "Lever",
                            "url": item.get("hostedUrl", ""),
                        }
                    )
        except Exception as exc:
            print(f"[Lever] Errore su {company} ({slug}): {exc}")
    return results


def main():
    jobs = []
    jobs.extend(fetch_greenhouse())
    jobs.extend(fetch_lever())

    seen = set()
    unique_jobs = []
    for job in jobs:
        key = (job["title"].lower(), job["company"].lower(), job["url"].lower())
        if job["title"] and job["url"] and key not in seen:
            seen.add(key)
            unique_jobs.append(job)

    unique_jobs.sort(key=lambda x: (x["company"].lower(), x["title"].lower()))

    payload = {
        "last_updated": datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC"),
        "count": len(unique_jobs),
        "jobs": unique_jobs,
    }

    with open("offerte.json", "w", encoding="utf-8") as f:
        json.dump(payload, f, ensure_ascii=False, indent=2)

    print(f"Salvati {len(unique_jobs)} annunci in offerte.json")


if __name__ == "__main__":
    main()