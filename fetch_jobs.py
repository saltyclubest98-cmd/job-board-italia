import json
import re
from datetime import datetime, timezone
from urllib.request import Request, urlopen

# Configurazione: aziende con bacheche pubbliche gratuite (nessuna chiave API richiesta)
# Puoi aggiungerne quante ne vuoi in futuro!
GREENHOUSE_BOARDS = [
    ("bending-spoons", "Bending Spoons"),
    ("satispay", "Satispay"),
    ("scalapay", "Scalapay"),
    ("casavo", "Casavo"),
    ("unobravo", "Unobravo"),
    ("deliveroo", "Deliveroo"),
    ("glovo", "Glovo"),
    ("sumup", "SumUp"),
    ("n26", "N26"),
    ("klarna", "Klarna"),
]

LEVER_BOARDS = [
    ("qonto", "Qonto"),
    ("contentful", "Contentful"),
    ("miro", "Miro"),
]

# Parole chiave per filtrare solo stage e ruoli junior / entry-level
JUNIOR_KEYWORDS = [
    r"\bstage\b",
    r"\btirocinio\b",
    r"\bintern\b",
    r"\binternship\b",
    r"\bjunior\b",
    r"\bjr\.?\b",
    r"\bentry[\s-]level\b",
    r"\bgraduate\b",
    r"\bapprendistato\b",
    r"\bneo[\s-]?laureat",
    r"\bassociate\b",
    r"\btrainee\b",
]

# Parole chiave per tenere posizioni in Italia o da remoto (EU/EMEA/Global)
ITALY_OR_REMOTE_KEYWORDS = [
    r"\bitaly\b",
    r"\bitalia\b",
    r"\bmilan\b",
    r"\bmilano\b",
    r"\brome\b",
    r"\broma\b",
    r"\bturin\b",
    r"\btorino\b",
    r"\bbologna\b",
    r"\bflorence\b",
    r"\bfirenze\b",
    r"\bnaples\b",
    r"\bnapoli\b",
    r"\bremote\b",
    r"\bremoto\b",
    r"\bemea\b",
    r"\beurope\b",
]

def matches_any(text, patterns):
    if not text:
        return False
    t = text.lower()
    return any(re.search(p, t) for p in patterns)

def fetch_json(url):
    req = Request(url, headers={"User-Agent": "JobBoardItaliaBot/1.0"})
    with urlopen(req, timeout=20) as resp:
        return json.loads(resp.read().decode("utf-8"))

def fetch_greenhouse(slug, company_name):
    url = f"https://boards-api.greenhouse.io/v1/boards/{slug}/jobs"
    jobs = []
    try:
        data = fetch_json(url)
        for j in data.get("jobs", []):
            title = j.get("title", "")
            location = (j.get("location") or {}).get("name", "")
            link = j.get("absolute_url", "")
            if matches_any(title, JUNIOR_KEYWORDS) and matches_any(location, ITALY_OR_REMOTE_KEYWORDS):
                jobs.append({
                    "title": title.strip(),
                    "company": company_name,
                    "location": location.strip() or "N/D",
                    "url": link,
                    "source": "Greenhouse",
                    "updated_at": j.get("updated_at", "")
                })
    except Exception as e:
        print(f"[Greenhouse] {company_name} ({slug}) saltato: {e}")
    return jobs

def fetch_lever(slug, company_name):
    url = f"https://api.lever.co/v0/postings/{slug}?mode=json"
    jobs = []
    try:
        data = fetch_json(url)
        for j in data:
            title = j.get("text", "")
            location = (j.get("categories") or {}).get("location", "")
            link = j.get("hostedUrl", "")
            if matches_any(title, JUNIOR_KEYWORDS) and matches_any(location, ITALY_OR_REMOTE_KEYWORDS):
                jobs.append({
                    "title": title.strip(),
                    "company": company_name,
                    "location": location.strip() or "N/D",
                    "url": link,
                    "source": "Lever",
                    "updated_at": ""
                })
    except Exception as e:
        print(f"[Lever] {company_name} ({slug}) saltato: {e}")
    return jobs

def main():
    all_jobs = []
    seen_urls = set()

    for slug, name in GREENHOUSE_BOARDS:
        for job in fetch_greenhouse(slug, name):
            if job["url"] and job["url"] not in seen_urls:
                seen_urls.add(job["url"])
                all_jobs.append(job)

    for slug, name in LEVER_BOARDS:
        for job in fetch_lever(slug, name):
            if job["url"] and job["url"] not in seen_urls:
                seen_urls.add(job["url"])
                all_jobs.append(job)

    payload = {
        "last_updated": datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC"),
        "total": len(all_jobs),
        "jobs": all_jobs,
    }

    with open("offerte.json", "w", encoding="utf-8") as f:
        json.dump(payload, f, ensure_ascii=False, indent=2)

    print(f"Fatto! Salvate {len(all_jobs)} offerte in offerte.json")

if __name__ == "__main__":
    main()