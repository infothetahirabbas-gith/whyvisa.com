#!/usr/bin/env python3
"""Fetch one landmark/cityscape image per country from Wikimedia Commons.

Free-license only (public domain, CC0, CC BY, CC BY-SA). Saves optimized
WebP (720x405) to assets/images/countries/<slug>.webp and writes attribution
to docs/image-credits.md. No emojis, no em dashes in generated text.
"""
import io, json, pathlib, re, sys, time, unicodedata, urllib.parse, urllib.request
from PIL import Image

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
import data

OUT = ROOT / "assets" / "images" / "countries"
OUT.mkdir(parents=True, exist_ok=True)
UA = {"User-Agent": "WhyVisa.com image fetch (contact via whyvisa.com)"}

SEARCH = {
    "United States": "New York City skyline Manhattan",
    "Canada": "Toronto skyline CN Tower",
    "Mexico": "Mexico City skyline",
    "United Kingdom": "London skyline Thames",
    "Germany": "Berlin skyline Brandenburg Gate",
    "France": "Paris Eiffel Tower skyline",
    "Italy": "Rome Colosseum",
    "Spain": "Barcelona skyline Sagrada Familia",
    "Portugal": "Lisbon Portugal city",
    "Netherlands": "Amsterdam canals houses",
    "Switzerland": "Zurich old town lake Alps",
    "Sweden": "Stockholm old town waterfront",
    "Norway": "Oslo fjord skyline",
    "Denmark": "Copenhagen Nyhavn harbour",
    "Ireland": "Dublin Liffey bridge",
    "Poland": "Warsaw old town skyline",
    "Greece": "Athens Acropolis",
    "Austria": "Vienna skyline cathedral",
    "Saudi Arabia": "Riyadh skyline Kingdom Centre",
    "United Arab Emirates": "Dubai skyline Burj Khalifa",
    "Qatar": "Doha skyline Corniche",
    "Oman": "Muscat harbour mountains",
    "Kuwait": "Kuwait City skyline towers",
    "Bahrain": "Manama skyline Bahrain",
    "Jordan": "Petra Jordan Treasury",
    "Turkey": "Istanbul skyline Bosphorus",
    "Pakistan": "Islamabad Faisal Mosque",
    "India": "New Delhi India Gate",
    "China": "Shanghai skyline Bund",
    "Japan": "Tokyo skyline Mount Fuji",
    "South Korea": "Seoul South Korea city",
    "Singapore": "Singapore skyline Marina Bay",
    "Malaysia": "Kuala Lumpur Petronas Towers",
    "Thailand": "Bangkok skyline temple river",
    "Indonesia": "Bali temple Indonesia",
    "Philippines": "Manila skyline bay",
    "Vietnam": "Hanoi old quarter lake",
    "Australia": "Sydney Opera House harbour",
    "New Zealand": "Auckland skyline harbour",
    "Fiji": "Fiji island beach palm",
    "South Africa": "Cape Town Table Mountain",
    "Egypt": "Cairo pyramids Giza",
    "Morocco": "Marrakech medina Morocco",
    "Kenya": "Nairobi skyline Kenya",
    "Nigeria": "Lagos skyline Nigeria",
    "Ghana": "Accra Ghana skyline",
    "Tanzania": "Mount Kilimanjaro Tanzania",
}
ALLOWED = ("public domain", "cc0", "cc by", "cc by-sa")


def slugify(s):
    s = unicodedata.normalize("NFKD", s).encode("ascii", "ignore").decode()
    return re.sub(r"[^a-z0-9]+", "-", s.lower()).strip("-")


def get_json(url):
    last = None
    for attempt in range(5):
        req = urllib.request.Request(url, headers=UA)
        with urllib.request.urlopen(req, timeout=40) as r:
            data = json.loads(r.read().decode("utf-8"))
        if "error" not in data:
            return data
        last = data["error"].get("info", "api error")
        time.sleep(8 * (attempt + 1))
    raise RuntimeError(last or "api error")


def clean(html_text):
    return re.sub(r"<[^>]+>", "", html_text or "").strip()


credits = []
ok, failed = 0, []
for region, items in data.REGIONS:
    for name, iso in items:
        slug = slugify(name)
        dest = OUT / f"{slug}.webp"
        if dest.is_file() and dest.stat().st_size > 5000:
            ok += 1
            print(f"skip existing {name}")
            continue
        time.sleep(1.5)
        term = SEARCH.get(name, f"{name} skyline landmark")
        q = urllib.parse.quote(f"{term} filetype:bitmap")
        url = ("https://commons.wikimedia.org/w/api.php?action=query"
               f"&generator=search&gsrsearch={q}&gsrnamespace=6&gsrlimit=12"
               "&prop=imageinfo&iiprop=url|extmetadata|size&iiurlwidth=900&format=json")
        try:
            pages = get_json(url).get("query", {}).get("pages", {})
        except Exception as e:
            failed.append((name, str(e)))
            continue
        candidates = sorted(pages.values(), key=lambda p: p.get("index", 99))
        chosen = None
        for p in candidates:
            info = (p.get("imageinfo") or [{}])[0]
            meta = info.get("extmetadata", {})
            lic = clean(meta.get("LicenseShortName", {}).get("value", "")).lower()
            if not any(lic.startswith(a) for a in ALLOWED):
                continue
            if info.get("width", 0) < 900 or info.get("height", 0) < 450:
                continue
            if info.get("width", 0) < info.get("height", 0):
                continue
            title = p.get("title", "").lower()
            if any(bad in title for bad in ("map", "flag", "logo", "diagram", "coat of arms")):
                continue
            chosen = (p, info, lic)
            break
        if not chosen:
            failed.append((name, "no free-license landscape image found"))
            continue
        p, info, lic = chosen
        thumb = info.get("thumburl") or info.get("url")
        try:
            req = urllib.request.Request(thumb, headers=UA)
            with urllib.request.urlopen(req, timeout=60) as r:
                raw = r.read()
            im = Image.open(io.BytesIO(raw)).convert("RGB")
            # centre crop to 16:9, resize 720x405
            w, h = im.size
            target = 16 / 9
            if w / h > target:
                nw = int(h * target)
                im = im.crop(((w - nw) // 2, 0, (w - nw) // 2 + nw, h))
            else:
                nh = int(w / target)
                im = im.crop((0, (h - nh) // 2, w, (h - nh) // 2 + nh))
            im = im.resize((720, 405), Image.LANCZOS)
            im.save(dest, "WEBP", quality=66, method=6)
        except Exception as e:
            failed.append((name, str(e)))
            continue
        meta = info.get("extmetadata", {})
        artist = clean(meta.get("Artist", {}).get("value", "Unknown"))
        credits.append((name, p.get("title", "").replace("File:", ""),
                        artist, lic.upper(), info.get("descriptionurl", "")))
        cf = ROOT / "docs" / "image-credits.md"
        if not cf.is_file():
            cf.write_text("# Image Credits\n\nCountry images are from Wikimedia Commons "
                          "under the licences shown.\nHomepage section images were "
                          "generated for WhyVisa.com.\n\n", encoding="utf-8")
        with cf.open("a", encoding="utf-8") as fh:
            fh.write(f'- {name}: "{p.get("title", "").replace("File:", "")}" by {artist}, '
                     f'{lic.upper()}, {info.get("descriptionurl", "")}\n')
        ok += 1
        print(f"{ok} {name}: {dest.stat().st_size // 1024} KB, {lic}")

existing = []
credits_file = ROOT / "docs" / "image-credits.md"
if credits_file.is_file():
    have = {c[0] for c in credits}
    for line in credits_file.read_text(encoding="utf-8").splitlines():
        if line.startswith("- ") and line[2:].split(":")[0] not in have:
            existing.append(line)
lines = ["# Image Credits", "",
         "Country images are from Wikimedia Commons under the licences shown.",
         "Homepage section images were generated for WhyVisa.com.", ""]
lines.extend(existing)
for name, title, artist, lic, url in credits:
    line = f"- {name}: \"{title}\" by {artist}, {lic}, {url}"
    if line not in lines:
        lines.append(line)
(ROOT / "docs" / "image-credits.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
print(f"DONE ok={ok} failed={len(failed)}")
for name, why in failed:
    print("FAILED", name, why)
