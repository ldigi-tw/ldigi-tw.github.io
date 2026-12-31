#!/usr/bin/env python3
"""中央氣象署潮汐預報 → tide/（潮水幾點 iOS／Android 共用，只維護這一份）

來源：中央氣象署開放資料平台 F-A0021-001「潮汐預報-未來1個月潮汐預報」（每天凌晨更新）
授權：政府資料開放授權條款-第1版，App 內要註明「資料來源：交通部中央氣象署」
排程：.github/workflows/tide.yml
金鑰：環境變數 CWA_API_KEY（GitHub Actions 秘密設定）。本程式不印出金鑰，也不印出含金鑰的網址。
規則：
- 沒有金鑰：還沒產生過資料 → 印說明後正常結束，不建立任何檔案；已經有資料 → 當成錯誤（工作流程會顯示失敗）。
- 連不上、格式不對、地點數不足或比上一版少 10% 以上、壞掉的地點超過 5% → 整次不寫入，舊檔全部保留。
- 個別地點資料異常 → 只保留那個地點的舊檔。
- 每個地點保留昨天與前天（從舊檔接過來），讓 App 畫今天凌晨的曲線。內容沒變就不改檔。
輸出格式見 tide/README.md。
"""
import datetime as dt
import json
import os
import re
import sys
import time
import urllib.error
import urllib.parse
import urllib.request

DATASET = "F-A0021-001"
API = "https://opendata.cwa.gov.tw/api/v1/rest/datastore/" + DATASET
OUT = os.environ.get("TIDE_OUT") or os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "tide")
UA = {"User-Agent": "ldigi-tide-bot/1.0 (+https://ldigi-tw.github.io/)", "Accept": "application/json"}
TZ = dt.timezone(dt.timedelta(hours=8))
MIN_LOCATIONS = 240      # 氣象署目錄（2025-12-18）共 266 處
MIN_DAYS = 25            # 每個地點今天起至少要有幾天
KEEP_PAST_DAYS = 2
KINDS = {"A": "beach", "B": "fishing", "I": "harbor", "N": "dive", "O": "surf"}   # 純數字＝鄉鎮
RANGES = {"大": "L", "中": "M", "小": "S"}


class Bad(Exception):
    pass


def fetch(key):
    url = API + "?" + urllib.parse.urlencode({"Authorization": key, "format": "JSON"})
    last = ""
    for i in range(4):
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=120) as r:
                return json.loads(r.read().decode("utf-8-sig"))
        except urllib.error.HTTPError as e:
            last = f"HTTP {e.code}"
            if e.code in (401, 403):
                raise SystemExit(f"氣象署拒絕這把金鑰（{last}），請確認 CWA_API_KEY；舊檔不動") from None
        except Exception as e:  # noqa  只印類別，避免把含金鑰的網址印出來
            last = type(e).__name__
        print(f"抓取失敗（第 {i + 1} 次）：{last}", flush=True)
        time.sleep(15 * (i + 1))
    raise SystemExit(f"來源連不上：{last}；舊檔不動")


def find(node, name):
    """不管外面包幾層，找到名稱為 name 的欄位。"""
    if isinstance(node, dict):
        if name in node:
            return node[name]
        node = list(node.values())
    if isinstance(node, list):
        for x in node:
            r = find(x, name)
            if r is not None:
                return r
    return None


def as_list(x):
    return x if isinstance(x, list) else ([] if x is None else [x])


def cm(v):
    try:
        n = round(float(v))
    except (TypeError, ValueError, OverflowError):
        return None
    return n if -1500 <= n <= 1500 else None


def kind_of(i):
    return "town" if i.isdigit() else KINDS.get(i[:1], "other")


def parse_location(loc, today):
    lid, name = str(loc.get("LocationId") or "").strip(), str(loc.get("LocationName") or "").strip()
    if not re.fullmatch(r"[A-Za-z0-9]{2,16}", lid) or not name:
        raise Bad("地點代碼或名稱不對")
    try:
        lat, lon = round(float(loc["Latitude"]), 5), round(float(loc["Longitude"]), 5)
    except (KeyError, TypeError, ValueError):
        raise Bad("沒有座標") from None
    if not (9 <= lat <= 27 and 113 <= lon <= 124):
        raise Bad(f"座標超出台灣範圍 {lat},{lon}")
    days = {}
    for d in as_list((loc.get("TimePeriods") or {}).get("Daily")):
        date = str(d.get("Date") or "")[:10]
        dt.date.fromisoformat(date)
        ev = []
        for t in as_list(d.get("Time")):
            when = dt.datetime.fromisoformat(str(t.get("DateTime")))
            when = when.replace(tzinfo=TZ) if when.tzinfo is None else when.astimezone(TZ)
            tide = str(t.get("Tide") or "")
            typ = "H" if "滿" in tide else "L" if ("乾" in tide or "干" in tide) else None
            if typ is None or when.date().isoformat() != date:
                raise Bad(f"{date} 潮汐種類或日期不對")
            h = t.get("TideHeights") or {}
            msl, chart = cm(h.get("AboveLocalMSL")), cm(h.get("AboveChartDatum"))
            if msl is None and chart is None:
                raise Bad(f"{date} 沒有潮高")
            ev.append([when.strftime("%H:%M"), typ, msl, chart])
        ev.sort(key=lambda e: e[0])
        if len(ev) > 6 or date in days:
            raise Bad(f"{date} 筆數異常")
        if ev:
            days[date] = {"d": date, "lunar": str(d.get("LunarDate") or "")[:10],
                          "range": RANGES.get(str(d.get("TideRange") or "").strip()[:1], ""), "t": ev}
    if sum(1 for x in days if x >= today) < MIN_DAYS or min(days) > (dt.date.fromisoformat(today) + dt.timedelta(1)).isoformat():
        raise Bad(f"今天起只有 {sum(1 for x in days if x >= today)} 天")
    flat = [(x, e) for x in sorted(days) for e in days[x]["t"]]
    odd = sum(1 for a, b in zip(flat, flat[1:]) if a[1][1] == b[1][1])
    if odd > len(flat) * 0.1:
        raise Bad("滿潮乾潮順序異常")
    return {"id": lid, "name": name, "kind": kind_of(lid), "lat": lat, "lon": lon}, days


def load(path):
    try:
        with open(path, encoding="utf-8") as f:
            return json.load(f)
    except FileNotFoundError:
        return None
    except ValueError:
        print("舊檔讀不了，重建：", os.path.basename(path))
        return None


def save(path, doc):
    """先寫暫存檔再換名，中途失敗不會留下半個檔。"""
    with open(path + ".tmp", "w", encoding="utf-8") as f:
        json.dump(doc, f, ensure_ascii=False, separators=(",", ":"))
        f.write("\n")
    os.replace(path + ".tmp", path)


def build(raw, now=None):
    now = now or dt.datetime.now(TZ)
    today = now.date().isoformat()
    floor = (now.date() - dt.timedelta(KEEP_PAST_DAYS)).isoformat()
    old_index = load(os.path.join(OUT, "index.json")) or {}
    old_locs = {x["id"]: x for x in old_index.get("locations", [])}
    rows = as_list(find(raw, "TideForecasts"))
    if not rows:
        raise SystemExit("回傳內容沒有 TideForecasts，整次不寫入；舊檔不動")

    good, bad = {}, []
    for r in rows:
        loc = r.get("Location", r) if isinstance(r, dict) else {}
        try:
            info, days = parse_location(loc, today)
            if info["id"] in good:
                raise Bad("地點代碼重複")
            good[info["id"]] = (info, days)
        except (Bad, ValueError, TypeError, AttributeError) as e:
            bad.append(f"{loc.get('LocationId')} {loc.get('LocationName')}：{e}")
    for b in bad[:20]:
        print("⚠️ 略過", b)
    need = max(MIN_LOCATIONS, int(len(old_locs) * 0.9))
    if len(good) < need or len(bad) > len(rows) * 0.05:
        raise SystemExit(f"可用地點 {len(good)} 處（至少要 {need}）、異常 {len(bad)} 處，整次不寫入；舊檔不動")
    unknown = [i for i in good if kind_of(i) == "other"]
    if unknown:
        print("⚠️ 沒看過的地點類型，先標 other：", unknown[:10])

    os.makedirs(os.path.join(OUT, "loc"), exist_ok=True)
    changed, locations = 0, []
    for lid, (info, days) in sorted(good.items()):
        path = os.path.join(OUT, "loc", lid + ".json")
        old = load(path)
        for d in (old or {}).get("days", []):
            if floor <= d["d"] < today:
                days.setdefault(d["d"], d)
        doc = {"v": 1, **info, "days": [days[k] for k in sorted(days) if k >= floor]}
        if doc != old:
            save(path, doc)
            changed += 1
        locations.append({**info, "to": doc["days"][-1]["d"]})
    # 來源這次沒給、但以前有的地點：檔案不刪，還有未來資料就留在清單（App 看 to 判斷到哪一天）
    for lid, x in old_locs.items():
        if lid not in good:
            print("⚠️ 這次沒有這個地點，保留舊檔：", lid, x["name"])
            if x.get("to", "") >= today:
                locations.append(x)
    locations.sort(key=lambda x: x["id"])
    if not changed and locations == old_index.get("locations"):
        print(f"沒有變動（{len(locations)} 處）")
        return
    save(os.path.join(OUT, "index.json"), {
        "v": 1, "updated": now.astimezone(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "source": "交通部中央氣象署", "source_en": "Central Weather Administration, Taiwan",
        "dataset": DATASET, "license": "政府資料開放授權條款-第1版", "license_url": "https://data.gov.tw/license",
        "note": "只計算天文潮汐，不含天氣與風浪；僅供參考，不代表海邊安全，不可用於航行。",
        "from": today, "to": min(x["to"] for x in locations), "count": len(locations), "locations": locations})
    print(f"已更新：{len(locations)} 處（改了 {changed} 個檔），今天 {today}，全部地點都有資料到 {min(x['to'] for x in locations)}")


def main():
    key = os.environ.get("CWA_API_KEY", "").strip()
    if not key:
        if os.path.exists(os.path.join(OUT, "index.json")):
            raise SystemExit("找不到秘密設定 CWA_API_KEY，資料沒有更新；舊檔不動")
        print("::warning::還沒設定秘密設定 CWA_API_KEY，這次沒有產生資料（等董事長放入金鑰）")
        try:   # 只測這台機器連不連得到氣象署；沒帶金鑰，預期被拒絕（401）
            urllib.request.urlopen(urllib.request.Request(API, headers=UA), timeout=40)
            print("連線測試：有回應")
        except urllib.error.HTTPError as e:
            print(f"連線測試：連得到氣象署（HTTP {e.code}，沒帶金鑰被拒絕是正常的）")
        except Exception as e:  # noqa
            print(f"連線測試：連不到氣象署（{type(e).__name__}）")
        return
    build(fetch(key))


if __name__ == "__main__":
    sys.exit(main())
