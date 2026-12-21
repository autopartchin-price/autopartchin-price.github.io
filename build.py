# Reads the public product list of autopartchin.com once and writes data.json + meta.json
# Runs on GitHub every day at 14:00 Tehran time. Only reads public pages; changes nothing on the site.
import json, time, urllib.request, datetime

BASE = "https://autopartchin.com/wp-json/wc/store/v1/products?per_page=100&page={}"
UA = {"User-Agent": "Mozilla/5.0 (price-list reader)"}


def get(page):
    for t in range(6):
        try:
            req = urllib.request.Request(BASE.format(page), headers=UA)
            with urllib.request.urlopen(req, timeout=90) as r:
                return json.loads(r.read().decode("utf-8")), int(r.headers.get("X-WP-TotalPages") or 1)
        except Exception as e:  # the host sometimes answers 500; wait and retry
            print("page", page, "try", t + 1, e)
            time.sleep(15 * (t + 1))
    raise SystemExit("page %d failed" % page)


rows, page, pages = [], 1, 1
while page <= pages:
    items, pages = get(page)
    for p in items:
        alt = []
        for a in p.get("attributes") or []:
            if "جایگزین" in a.get("name", "") or "کد کامل" in a.get("name", ""):
                alt += [t.get("name", "") for t in a.get("terms") or []]
        price = (p.get("prices") or {}).get("price") or "0"
        cats = [c.get("name", "") for c in p.get("categories") or []]
        rows.append({
            "i": p["id"], "n": p.get("name", ""), "s": p.get("sku", ""), "a": " ".join(alt),
            "p": int("".join(ch for ch in price if ch.isdigit()) or 0),
            "q": (p.get("low_stock_remaining") or 1) if p.get("is_in_stock") else 0,
            "c": "، ".join(cats), "u": p.get("permalink", ""),
        })
    page += 1
    time.sleep(2)

if len(rows) < 500:
    raise SystemExit("too few products (%d); keeping yesterday's list" % len(rows))

tehran = datetime.datetime.now(datetime.timezone.utc) + datetime.timedelta(hours=3, minutes=30)
with open("data.json", "w", encoding="utf-8") as f:
    f.write("[" + ",\n".join(json.dumps(r, ensure_ascii=False) for r in rows) + "]")
with open("meta.json", "w", encoding="utf-8") as f:
    json.dump({"at": tehran.strftime("%Y-%m-%d %H:%M"), "count": len(rows)}, f)
print("products:", len(rows))
