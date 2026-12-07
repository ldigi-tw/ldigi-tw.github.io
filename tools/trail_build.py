#!/usr/bin/env python3
"""山徑通 Trailbook：全台步道與山峰資料（iOS／Android 共用，只維護這支程式）

資料來源：OpenStreetMap（© OpenStreetMap 貢獻者，ODbL 授權）。魯地圖等登山地圖的步道也來自 OSM，
所以「貼齊步道」算出的路線會跟地圖上的步道線重疊。百岳／小百岳名單取自中文維基百科條目，再用名稱比對 OSM 山峰座標。

產出（trails/）：
  index.json            版本、產生時間、格子大小、所有有資料的格子清單、授權說明
  places.json           搜尋用：山峰、三角點、山屋、登山口、水源（名稱、類型、座標、高度、百岳／小百岳編號）
  t/{gx}_{gy}.json      步道格子（每格 0.05° × 0.05°，約 5 公里見方）：
                        {"w": [[way_id, "名稱", 類型代碼, [lat×1e5, lon×1e5, lat, lon, ...]], ...]}
                        類型代碼：0 path／footway／steps／bridleway、1 track、2 產業道路（unclassified／service）
                        同一條 way 跨格時每格都放完整一份，App 用 way_id 去重；共用節點座標完全相同，App 以座標接成路網。
格子編號：gx = floor((lon − 119.0) / 0.05)，gy = floor((lat − 21.0) / 0.05)

App 端用法（見 AI 知識庫 規格/山徑通-步道與山峰資料.md）：
  - 規劃路線：下載起終點範圍的格子 → 以座標建圖 → 最短路徑（可加爬升成本）→ 存成路線
  - 搜尋：places.json 內建一份＋線上更新（看 index.json 的 places_sha）
規則與資料只改這裡；workflow：.github/workflows/trails.yml（每月 1 日自動、也可手動）。
"""
import hashlib, json, math, os, re, sys, time, urllib.parse, urllib.request

OUT = "trails"
BBOX = (21.85, 119.95, 25.35, 122.05)     # 台灣本島＋近岸（不含外島）
CHUNK = 0.5                                # Overpass 每次查 0.5° 見方
CELL = 0.05                                # 輸出格子
OVERPASS = ["https://overpass-api.de/api/interpreter", "https://overpass.kumi.systems/api/interpreter"]
UA = "ldigi-trailbook-build/1.0 (https://ldigi-tw.github.io/)"
KIND = {"path": 0, "footway": 0, "steps": 0, "bridleway": 0, "track": 1, "unclassified": 2, "service": 2}


def http(url, data=None, tries=4):
    for i in range(tries):
        try:
            req = urllib.request.Request(url, data=data, headers={"User-Agent": UA})
            with urllib.request.urlopen(req, timeout=300) as r:
                return r.read()
        except Exception as e:
            print(f"  retry {i + 1}: {e}", flush=True)
            time.sleep(20 * (i + 1))
    raise SystemExit(f"下載失敗：{url}")


def overpass(q):
    body = urllib.parse.urlencode({"data": q}).encode()
    last = None
    for ep in OVERPASS:
        try:
            return json.loads(http(ep, body))
        except SystemExit as e:
            last = e
    raise last


def cell_of(lat, lon):
    return int((lon - 119.0) // CELL), int((lat - 21.0) // CELL)


# ---------------------------------------------------------------------------------
# 步道
# ---------------------------------------------------------------------------------
def build_trails():
    tiles = {}
    s, w, n, e = BBOX
    lat = s
    total = 0
    while lat < n:
        lon = w
        while lon < e:
            bb = f"{lat:.2f},{lon:.2f},{min(lat + CHUNK, n):.2f},{min(lon + CHUNK, e):.2f}"
            q = f'[out:json][timeout:240];way["highway"~"^(path|footway|steps|bridleway|track|unclassified|service)$"]({bb});out geom tags;'
            js = overpass(q)
            cnt = 0
            for el in js.get("elements", []):
                g = el.get("geometry") or []
                if len(g) < 2:
                    continue
                t = el.get("tags", {})
                hw = t.get("highway", "")
                if hw == "service" and t.get("service") in ("parking_aisle", "driveway", "drive-through"):
                    continue   # 停車場、車道不要
                if t.get("access") in ("private", "no") and hw != "path":
                    continue
                kind = KIND.get(hw, 0)
                name = t.get("name") or ""
                flat = []
                cells = set()
                for p in g:
                    flat += [round(p["lat"] * 1e5), round(p["lon"] * 1e5)]
                    cells.add(cell_of(p["lat"], p["lon"]))
                rec = [el["id"], name, kind, flat]
                for c in cells:
                    tiles.setdefault(c, {})[el["id"]] = rec
                cnt += 1
            total += cnt
            print(f"  {bb}: {cnt} ways", flush=True)
            time.sleep(3)   # 對 Overpass 客氣一點
            lon += CHUNK
        lat += CHUNK
    print(f"trails: {total} ways, {len(tiles)} cells", flush=True)
    return tiles


# ---------------------------------------------------------------------------------
# 山峰、三角點、山屋、登山口、水源
# ---------------------------------------------------------------------------------
PLACE_Q = """[out:json][timeout:300];
(
  node["natural"="peak"]["name"]({bb});
  node["man_made"="survey_point"]["name"]({bb});
  node["tourism"="alpine_hut"]({bb});
  way["tourism"="alpine_hut"]({bb});
  node["amenity"="shelter"]["name"]({bb});
  node["highway"="trailhead"]({bb});
  node["natural"="spring"]["name"]({bb});
);
out center tags;"""


def ptype(t):
    if t.get("natural") == "peak": return "peak"
    if t.get("man_made") == "survey_point": return "survey"
    if t.get("tourism") == "alpine_hut" or t.get("amenity") == "shelter": return "hut"
    if t.get("highway") == "trailhead": return "trailhead"
    if t.get("natural") == "spring": return "water"
    return "other"


def ele_of(t):
    m = re.match(r"^\s*(-?\d+(?:\.\d+)?)", t.get("ele", "") or "")
    return round(float(m.group(1))) if m else None


def build_places():
    s, w, n, e = BBOX
    js = overpass(PLACE_Q.format(bb=f"{s},{w},{n},{e}"))
    out = {}
    for el in js.get("elements", []):
        t = el.get("tags", {})
        name = (t.get("name") or t.get("name:zh") or "").strip()
        lat = el.get("lat") or (el.get("center") or {}).get("lat")
        lon = el.get("lon") or (el.get("center") or {}).get("lon")
        if not lat or not lon:
            continue
        typ = ptype(t)
        if not name:
            name = {"hut": "山屋", "trailhead": "登山口"}.get(typ, "")
            if not name:
                continue
        key = (name, round(lat, 3), round(lon, 3))
        if key in out:
            continue
        rec = {"n": name, "t": typ, "lat": round(lat, 6), "lon": round(lon, 6)}
        el_ = ele_of(t)
        if el_ is not None: rec["e"] = el_
        if t.get("name:en"): rec["en"] = t["name:en"]
        alt = [x for x in (t.get("alt_name"), t.get("old_name"), t.get("official_name")) if x]
        if alt: rec["a"] = ";".join(alt)
        out[key] = rec
    places = list(out.values())
    print(f"places: {len(places)}", flush=True)
    return places


# ---------------------------------------------------------------------------------
# 百岳、小百岳（中文維基百科條目表格 → 名稱比對 OSM 山峰）
# ---------------------------------------------------------------------------------
def wiki_names(title):
    url = "https://zh.wikipedia.org/w/api.php?" + urllib.parse.urlencode(
        {"action": "parse", "page": title, "prop": "wikitext", "format": "json", "variant": "zh-tw", "redirects": 1})
    js = json.loads(http(url))
    wt = js.get("parse", {}).get("wikitext", {}).get("*", "")
    rows = re.split(r"\n\|-", wt)
    names = []
    for r in rows:
        cells = [c.strip() for c in re.split(r"\n\||\|\|", r) if c.strip()]
        no, name, ele = None, None, None
        for c in cells:
            c2 = re.sub(r"<ref.*?(</ref>|/>)", "", c, flags=re.S)
            if no is None and re.fullmatch(r"\D*?(\d{1,3})\D*", c2) and int(re.fullmatch(r"\D*?(\d{1,3})\D*", c2).group(1)) <= 100:
                no = int(re.fullmatch(r"\D*?(\d{1,3})\D*", c2).group(1)); continue
            if name is None:
                m = re.search(r"\[\[([^\]|#]+)(?:\|([^\]]+))?\]\]", c2)
                if m:
                    name = (m.group(2) or m.group(1)).strip()
                    name = re.sub(r"[（(].*?[)）]", "", name).strip()
                    continue
            if name and ele is None:
                m = re.search(r"(\d[\d,]{2,4})", c2)
                if m:
                    v = int(m.group(1).replace(",", ""))
                    if 50 <= v <= 4000: ele = v
        if no and name and re.search(r"[山峰岳尖嶺崙岩頂]", name):
            names.append((no, name, ele))
    seen, uniq = set(), []
    for x in names:
        if x[0] not in seen:
            seen.add(x[0]); uniq.append(x)
    print(f"wiki {title}: {len(uniq)} rows", flush=True)
    return uniq


def norm(s):
    s = s.replace("臺", "台").replace(" ", "")
    return s


def match(places, lst, tag):
    peaks = [p for p in places if p["t"] in ("peak", "survey")]
    by = {}
    for p in peaks:
        for nm in [p["n"]] + (p.get("a", "").split(";") if p.get("a") else []):
            by.setdefault(norm(nm), []).append(p)
    miss = []
    for no, name, ele in lst:
        cands = []
        for k in (name, name + "主峰", name.replace("山主峰", "山"), re.sub(r"山$", "", name) + "山主峰", name.replace("主山", "山")):
            cands += by.get(norm(k), [])
        if not cands:
            miss.append(name); continue
        if ele:   # 同名多座：取高度最接近的
            cands.sort(key=lambda p: abs((p.get("e") or 0) - ele))
        best = cands[0]
        best[tag] = no
        if ele and not best.get("e"): best["e"] = ele
    print(f"{tag}: matched {len(lst) - len(miss)}/{len(lst)}; missing: {'、'.join(miss)}", flush=True)
    return miss


def main():
    os.makedirs(os.path.join(OUT, "t"), exist_ok=True)
    places = build_places()
    miss = {}
    try:
        miss["b"] = match(places, wiki_names("臺灣百岳"), "b")
    except SystemExit as e:
        print("百岳名單抓取失敗：", e)
    try:
        miss["x"] = match(places, wiki_names("臺灣小百岳"), "x")
    except SystemExit as e:
        print("小百岳名單抓取失敗：", e)
    places.sort(key=lambda p: (0 if p.get("b") else 1 if p.get("x") else 2, -(p.get("e") or 0)))
    praw = json.dumps(places, ensure_ascii=False, separators=(",", ":"))
    open(os.path.join(OUT, "places.json"), "w", encoding="utf-8").write(praw)

    tiles = build_trails()
    for f in os.listdir(os.path.join(OUT, "t")):
        os.remove(os.path.join(OUT, "t", f))
    cells = []
    total = 0
    for (gx, gy), ways in sorted(tiles.items()):
        raw = json.dumps({"w": list(ways.values())}, ensure_ascii=False, separators=(",", ":"))
        open(os.path.join(OUT, "t", f"{gx}_{gy}.json"), "w", encoding="utf-8").write(raw)
        cells.append([gx, gy, hashlib.sha1(raw.encode()).hexdigest()[:10]])
        total += len(raw)
    idx = {
        "v": 1,
        "built": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        "cell": CELL, "origin": [119.0, 21.0],
        "tile_url": "t/{gx}_{gy}.json",
        "cells": cells,
        "places": {"file": "places.json", "count": len(places), "sha": hashlib.sha1(praw.encode()).hexdigest()[:12]},
        "baiyue_missing": miss.get("b", []), "xiaobaiyue_missing": miss.get("x", []),
        "kinds": {"0": "步道", "1": "林道", "2": "產業道路"},
        "kinds_en": {"0": "Trail", "1": "Forest road", "2": "Minor road"},
        "types_en": {"peak": "Peak", "survey": "Survey point", "hut": "Cabin / shelter", "trailhead": "Trailhead", "water": "Water source"},
        "types": {"peak": "山峰", "survey": "三角點", "hut": "山屋", "trailhead": "登山口", "water": "水源"},
        "license": "步道與地點資料 © OpenStreetMap 貢獻者（ODbL）；百岳／小百岳名單取自維基百科",
    }
    open(os.path.join(OUT, "index.json"), "w", encoding="utf-8").write(json.dumps(idx, ensure_ascii=False, indent=1))
    print(f"ok: {len(cells)} cells, {total / 1e6:.1f} MB trails, {len(places)} places", flush=True)


if __name__ == "__main__":
    main()
