#!/usr/bin/env python3
"""山徑通 Trailbook：全台步道與山岳地點資料（iOS／Android 共用，只維護這支程式）

資料來源：OpenStreetMap（© OpenStreetMap contributors，ODbL），經 Overpass API 下載。
魯地圖等台灣登山地圖的步道也是來自 OpenStreetMap，所以 App 依這份資料「貼齊步道」算路線，會跟地圖上的紅線重疊。

產出（trail/）：
  index.json            版本、產生時間、每個步道格子的 sha 與大小、poi.json 的 sha、授權聲明
  poi.json              山峰（含百岳、小百岳編號）、三角點、山屋、登山口、水源、避難處，供 App 離線搜尋
  tiles/{la}_{lo}.json  步道格子：0.1° × 0.1°，檔名是格子西南角 ×10 的整數（例 241_1212 = 北緯 24.1、東經 121.2）
                        {"n": [[osm_node_id, lat, lon], ...], "w": [[名稱, 種類, [node_id, ...]], ...]}
                        跨格子的步道會放進每一個經過的格子；App 用 OSM node id 把相鄰格子接起來
  baiyue.json           百岳 100 座（名稱、標高；人工整理，名稱比對 OSM 山峰取座標）
  xiaobaiyue.json       小百岳 100 座（建置時從維基百科「台灣小百岳列表」抓，失敗就沿用上一版）

只要改這支程式重跑（.github/workflows/trail.yml，每月 1 日自動跑），iOS 與 Android 同時更新。
"""
import hashlib, json, math, os, re, sys, time, urllib.parse, urllib.request

OUT = "trail"
TILE = 0.1
# 台灣本島＋離島（澎湖、金門、馬祖、綠島、蘭嶼）
AREAS = [(21.85, 120.0, 25.35, 122.05), (23.1, 119.3, 23.8, 119.75), (24.35, 118.15, 24.55, 118.5), (25.9, 119.85, 26.4, 120.55),
         (22.0, 121.4, 22.7, 121.65)]
CHUNK = 0.5
OVERPASS = ["https://overpass-api.de/api/interpreter", "https://overpass.kumi.systems/api/interpreter"]
HW = "path|footway|track|steps|bridleway"
UA = {"User-Agent": "ldigi-trailbook/1.0 (https://ldigi-tw.github.io/)"}


def overpass(q):
    last = None
    for attempt in range(6):
        url = OVERPASS[attempt % len(OVERPASS)]
        try:
            req = urllib.request.Request(url, data=urllib.parse.urlencode({"data": q}).encode(), headers=UA)
            with urllib.request.urlopen(req, timeout=300) as r:
                return json.loads(r.read())
        except Exception as e:
            last = e
            print("  overpass retry", attempt, type(e).__name__, str(e)[:120], flush=True)
            time.sleep(20 * (attempt + 1))
    raise SystemExit(f"Overpass 失敗：{last}")


def chunks():
    for s, w, n, e in AREAS:
        la = s
        while la < n:
            lo = w
            while lo < e:
                yield (round(la, 4), round(lo, 4), round(min(la + CHUNK, n), 4), round(min(lo + CHUNK, e), 4))
                lo += CHUNK
            la += CHUNK


def tile_key(lat, lon):
    return f"{math.floor(lat / TILE + 1e-9)}_{math.floor(lon / TILE + 1e-9)}"


def build_trails():
    tiles = {}   # key -> {"n": {id: (lat, lon)}, "w": {way_id: [name, hw, ids]}}
    for (s, w, n, e) in chunks():
        q = f'[out:json][timeout:240];way["highway"~"^({HW})$"]({s},{w},{n},{e});out geom;'
        d = overpass(q)
        ways = [x for x in d.get("elements", []) if x.get("type") == "way" and x.get("geometry")]
        print(f"chunk {s},{w}: {len(ways)} ways", flush=True)
        for way in ways:
            ids, geom = way.get("nodes", []), way["geometry"]
            if len(ids) != len(geom) or len(ids) < 2:
                continue
            tags = way.get("tags", {})
            name = tags.get("name:zh") or tags.get("name") or ""
            hw = tags.get("highway", "")
            for nid, g in zip(ids, geom):
                k = tile_key(g["lat"], g["lon"])
                t = tiles.setdefault(k, {"n": {}, "w": {}})
                t["w"][way["id"]] = [name, hw, ids]
            # 這條路經過的格子都要有完整節點，App 才能在格子邊界接起來
            for k in {tile_key(g["lat"], g["lon"]) for g in geom}:
                t = tiles[k]
                for nid, g in zip(ids, geom):
                    t["n"][nid] = (round(g["lat"], 6), round(g["lon"], 6))
        time.sleep(3)
    return tiles


POI_Q = """[out:json][timeout:300];
(
  node["natural"~"^(peak|volcano|saddle|spring)$"]({b});
  node["tourism"~"^(alpine_hut|wilderness_hut)$"]({b});
  way["tourism"~"^(alpine_hut|wilderness_hut)$"]({b});
  node["amenity"="shelter"]["name"]({b});
  node["highway"="trailhead"]({b});
  node["man_made"="survey_point"]["name"]({b});
);
out center tags;"""


def kind(tags):
    if tags.get("natural") in ("peak", "volcano"): return "peak"
    if tags.get("natural") == "saddle": return "saddle"
    if tags.get("natural") == "spring": return "water"
    if tags.get("tourism") in ("alpine_hut", "wilderness_hut"): return "hut"
    if tags.get("amenity") == "shelter": return "shelter"
    if tags.get("highway") == "trailhead": return "trailhead"
    if tags.get("man_made") == "survey_point": return "survey"
    return "other"


def ele(tags):
    m = re.search(r"-?\d+(\.\d+)?", tags.get("ele", "") or "")
    return round(float(m.group(0))) if m else None


def build_poi():
    out = []
    seen = set()
    for (s, w, n, e) in AREAS:
        d = overpass(POI_Q.format(b=f"{s},{w},{n},{e}"))
        for x in d.get("elements", []):
            if (x["type"], x["id"]) in seen:
                continue
            seen.add((x["type"], x["id"]))
            tags = x.get("tags", {})
            name = tags.get("name:zh") or tags.get("name") or ""
            k = kind(tags)
            if not name and k not in ("hut", "trailhead"):
                continue
            lat = x.get("lat") or (x.get("center") or {}).get("lat")
            lon = x.get("lon") or (x.get("center") or {}).get("lon")
            if lat is None:
                continue
            p = {"n": name, "t": k, "la": round(lat, 6), "lo": round(lon, 6)}
            if tags.get("name:en"): p["en"] = tags["name:en"]
            el = ele(tags)
            if el is not None: p["e"] = el
            out.append(p)
        time.sleep(3)
    return out


def variants(name):
    v = {name}
    for a, b in (("堀", "窟"), ("綠", "祿"), ("桌社", "卓社"), ("前鋒", "前峰"), ("臺", "台")):
        v |= {x.replace(a, b) for x in v} | {x.replace(b, a) for x in v}
    more = set()
    for x in v:
        more |= {x + "主峰", x.replace("主山", "山"), x.replace("山北峰", "北峰"), x.replace("山南峰", "南峰"), x.replace("山東峰", "東峰"),
                 x.replace("北峰", "山北峰"), x.replace("南峰", "山南峰"), x.replace("主山北峰", "北峰"), x.replace("主山", "主峰")}
        if x.endswith("山"):
            more.add(x[:-1] + "主峰")
    return v | more


def match_list(lst, peaks, tag):
    """依名稱（含常見異寫）找 OSM 山峰，同名多個就取標高最接近的"""
    by = {}
    for p in peaks:
        by.setdefault(p["n"], []).append(p)
    missing = []
    for i, (name, h) in enumerate(lst, 1):
        cands = [p for v in variants(name) for p in by.get(v, [])]
        if not cands:
            missing.append(name)
            continue
        best = min(cands, key=lambda p: abs((p.get("e") or h) - h))
        best[tag] = i
        best.setdefault("e", h)
        best["dn"] = name   # 顯示用的標準名稱
    return missing


def fetch_xiaobaiyue(prev):
    for title in ("台灣小百岳列表", "台灣小百岳", "臺灣小百岳"):
        try:
            u = "https://zh.wikipedia.org/w/api.php?" + urllib.parse.urlencode(
                {"action": "parse", "page": title, "prop": "wikitext", "format": "json", "redirects": 1, "formatversion": 2})
            with urllib.request.urlopen(urllib.request.Request(u, headers=UA), timeout=60) as r:
                wt = json.loads(r.read())["parse"]["wikitext"]
        except Exception as e:
            print("  wiki", title, e)
            continue
        rows, cur = [], []
        for line in wt.splitlines():
            line = line.strip()
            if line.startswith("|-") or line.startswith("|}"):
                if cur: rows.append(cur)
                cur = []
            elif line.startswith("|") and not line.startswith("|+"):
                cur += [c.strip() for c in line[1:].split("||")]
        out = {}
        for r in rows:
            if len(r) < 3 or not re.fullmatch(r"\d{1,3}", re.sub(r"<.*?>", "", r[0]).strip()):
                continue
            no = int(re.sub(r"<.*?>", "", r[0]).strip())
            name = re.sub(r"\[\[(?:[^|\]]*\|)?([^\]]*)\]\]", r"\1", r[1])
            name = re.sub(r"<.*?>|（.*?）|\(.*?\)|'''", "", name).strip()
            h = None
            for c in r[2:]:
                m = re.fullmatch(r"[\d,]{2,6}", re.sub(r"<.*?>", "", c).strip())
                if m:
                    h = int(m.group(0).replace(",", "")); break
            if 1 <= no <= 100 and name and h:
                out[no] = [name, h]
        if len(out) >= 95:
            print(f"  小百岳：{len(out)} 座（{title}）")
            return [out[i] for i in sorted(out)]
    print("  小百岳：抓不到，沿用上一版")
    return prev


def main():
    os.makedirs(os.path.join(OUT, "tiles"), exist_ok=True)
    baiyue = json.load(open(os.path.join(OUT, "baiyue.json"), encoding="utf-8"))
    xp = os.path.join(OUT, "xiaobaiyue.json")
    prev_x = json.load(open(xp, encoding="utf-8")) if os.path.exists(xp) else []
    xiao = fetch_xiaobaiyue(prev_x)
    if xiao:
        open(xp, "w", encoding="utf-8").write(json.dumps(xiao, ensure_ascii=False))

    poi = build_poi()
    peaks = [p for p in poi if p["t"] == "peak"]
    miss_b = match_list(baiyue, peaks, "b")
    miss_s = match_list(xiao, peaks, "s") if xiao else []
    print(f"POI {len(poi)}；百岳找不到 {len(miss_b)}：{miss_b}；小百岳找不到 {len(miss_s)}：{miss_s}")
    poi.sort(key=lambda p: (0 if p.get("b") else 1 if p.get("s") else 2, -(p.get("e") or 0)))
    praw = json.dumps({"v": 1, "items": poi, "baiyue_missing": miss_b, "xiaobaiyue_missing": miss_s}, ensure_ascii=False, separators=(",", ":"))
    open(os.path.join(OUT, "poi.json"), "w", encoding="utf-8").write(praw)

    tiles = build_trails()
    old = set(os.listdir(os.path.join(OUT, "tiles")))
    files = {}
    for k, t in sorted(tiles.items()):
        body = {"n": [[i, la, lo] for i, (la, lo) in t["n"].items()], "w": list(t["w"].values())}
        raw = json.dumps(body, ensure_ascii=False, separators=(",", ":"))
        fn = f"{k}.json"
        open(os.path.join(OUT, "tiles", fn), "w", encoding="utf-8").write(raw)
        files[k] = {"sha": hashlib.sha1(raw.encode()).hexdigest()[:12], "bytes": len(raw.encode()), "w": len(body["w"])}
        old.discard(fn)
    for fn in old:
        os.remove(os.path.join(OUT, "tiles", fn))
    idx = {
        "v": 1,
        "generated": time.strftime("%Y-%m-%d", time.gmtime()),
        "tile_deg": TILE,
        "tiles": files,
        "poi": {"sha": hashlib.sha1(praw.encode()).hexdigest()[:12], "bytes": len(praw.encode()), "count": len(poi)},
        "highway": HW.split("|"),
        "license": "步道與地點資料 © OpenStreetMap contributors（ODbL 1.0），https://www.openstreetmap.org/copyright",
    }
    open(os.path.join(OUT, "index.json"), "w", encoding="utf-8").write(json.dumps(idx, ensure_ascii=False, indent=1))
    print("tiles", len(files), "bytes", sum(f["bytes"] for f in files.values()))


if __name__ == "__main__":
    main()
