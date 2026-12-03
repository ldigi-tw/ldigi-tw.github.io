#!/usr/bin/env python3
"""全台垃圾車班表：從各縣市政府開放資料抓取 → 整理成 App 用的 trash/*.json（Android／iOS 共用）
做法比照 tools/speedcam_build.py（測速照相）。授權：政府資料開放授權條款-第1版。

輸出
  trash/index.json      縣市清單、更新時間、各縣市檔案大小與筆數、即時位置 API 網址（App 直接讀政府 API）
  trash/{city}.json     {"v","city","name","routes":[[區, 路線名, 車號, 即時對應鍵]], "stops":[[路線索引, 順序, 清運點, 里, 緯度, 經度, "HH:MM", 一般, 回收, 廚餘]]}
                        收運日是 7 個字元的字串，依序 日一二三四五六，"1"＝有收、"0"＝不收、""＝資料未提供

防呆：某縣市抓取失敗或筆數比上一版少 50% 以上 → 保留舊檔、不覆蓋（並在 Actions 記錄裡標示 WARN）。
"""
import csv, io, json, os, re, sys, time, urllib.parse, urllib.request, hashlib, datetime, zipfile

OUT = "trash"
UA = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/130.0 Safari/537.36", "Accept": "*/*", "Accept-Language": "zh-TW,zh;q=0.9"}
STD = "0110111"   # 多數縣市：週三、週日停收（日一二三四五六）

def get(url, tries=3):
    for i in range(tries):
        try:
            req = urllib.request.Request(url, headers=UA)
            with urllib.request.urlopen(req, timeout=90) as r:
                return r.read()
        except Exception as e:
            print("retry", url, e, file=sys.stderr); time.sleep(5 * (i + 1))
    raise RuntimeError("download failed: " + url)

def text(b):
    if b[:2] == b"PK":
        z = zipfile.ZipFile(io.BytesIO(b)); b = z.read(z.namelist()[0])
    for enc in ("utf-8-sig", "big5", "cp950"):
        try: return b.decode(enc)
        except Exception: pass
    return b.decode("utf-8", "ignore")

def csv_rows(url):
    return list(csv.DictReader(io.StringIO(text(get(url)))))

def json_rows(url):
    j = json.loads(text(get(url)))
    if isinstance(j, dict):
        for k in ("result", "records", "data", "Data"):
            if k in j: j = j[k]; break
    return j

def hhmm(t):
    t = (t or "").strip()
    m = re.match(r"^(\d{1,2}):(\d{2})", t)
    if m: return f"{int(m.group(1)):02d}:{m.group(2)}"
    m = re.match(r"^(\d{3,4})$", t)
    if m: t = t.zfill(4); return f"{t[:2]}:{t[2:]}"
    return ""

def fnum(x):
    try:
        v = round(float(x), 6)
        return v if v else None
    except Exception: return None

def days_from_list(s):
    """ '2,4,6' / '2，4，6' / '1、3、5'（1=週一…7=週日；0 也視為週日）→ 日一二三四五六 """
    d = ["0"] * 7
    found = False
    for n in re.findall(r"\d", s or ""):
        n = int(n); found = True
        d[0 if n in (0, 7) else n] = "1"
    return "".join(d) if found else ""

class City:
    def __init__(self, cid, name, en):
        self.cid, self.name, self.en = cid, name, en
        self.routes, self.rindex, self.stops, self.cnt = [], {}, [], {}
    def route(self, dist, rname, car="", live=""):
        k = (dist, rname, car)
        if k not in self.rindex:
            self.rindex[k] = len(self.routes); self.routes.append([dist, rname, car, live])
        return self.rindex[k]
    def next_seq(self, ri):
        self.cnt[ri] = self.cnt.get(ri, 0) + 1
        return self.cnt[ri]
    def stop(self, ri, seq, name, village, lat, lng, t, g, r, f):
        self.stops.append([ri, seq, name.strip(), (village or "").strip(), lat, lng, t, g, r, f])

# ---------------- 各縣市轉換 ----------------
def taipei():
    c = City("taipei", "臺北市", "Taipei")
    for x in csv_rows("https://data.taipei/api/dataset/6bb3304b-4f46-4bb0-8cd1-60c66dcd1cae/resource/a6e90031-7ec4-4089-afb5-361a4efe7202/download"):
        ri = c.route(x.get("行政區", ""), (x.get("路線", "") + " " + x.get("車次", "")).strip(), x.get("車號", ""))
        seq = c.next_seq(ri)
        # 臺北市：一般垃圾、資源回收、廚餘週一二四五六收，週三、週日停收（市府公告）
        c.stop(ri, seq, x.get("地點", ""), x.get("里別", ""), fnum(x.get("緯度")), fnum(x.get("經度")), hhmm(x.get("抵達時間")), STD, STD, STD)
    return c

def ntpc():
    c = City("ntpc", "新北市", "New Taipei")
    W = ["sunday", "monday", "tuesday", "wednesday", "thursday", "friday", "saturday"]
    yn = lambda x, p: "".join("1" if (x.get(p + w) or "").strip().upper() == "Y" else "0" for w in W)
    for x in csv_rows("https://data.ntpc.gov.tw/api/datasets/edc3ad26-8ae7-4916-a00b-bc6048d19bf8/csv/file"):
        ri = c.route(x.get("city", ""), x.get("linename", ""), "", x.get("lineid", ""))
        try: seq = int(x.get("rank") or 0)
        except Exception: seq = 0
        c.stop(ri, seq, x.get("name", ""), x.get("village", ""), fnum(x.get("latitude")), fnum(x.get("longitude")), hhmm(x.get("time")), yn(x, "garbage"), yn(x, "recycling"), yn(x, "foodscraps"))
    return c

def taichung():
    c = City("taichung", "臺中市", "Taichung")
    rows = json_rows("https://newdatacenter.taichung.gov.tw/api/v1/no-auth/resource.download?rid=68d1a87f-7baa-4b50-8408-c36a3a7eda68")
    order = [7, 1, 2, 3, 4, 5, 6]   # 資料 d1=週一…d7=週日 → 日一二三四五六
    for x in rows:
        g = "".join("1" if (x.get(f"g_d{d}_time_s") or "").strip() else "0" for d in order)
        r = "".join("1" if (x.get(f"r_d{d}_time_s") or "").strip() else "0" for d in order)
        times = [hhmm(x.get(f"g_d{d}_time_s")) for d in order] + [hhmm(x.get(f"r_d{d}_time_s")) for d in order]
        times = [t for t in times if t]
        t = max(set(times), key=times.count) if times else ""
        car = (x.get("car_licence") or "").strip()
        ri = c.route(x.get("area", ""), car or "未標示路線", car, car)
        seq = c.next_seq(ri)
        c.stop(ri, seq, x.get("caption", ""), x.get("village", ""), fnum(x.get("lat") or x.get("Y")), fnum(x.get("lng") or x.get("X")), t, g, r, g)
    return c

def hsinchu():
    c = City("hsinchu_city", "新竹市", "Hsinchu City")
    for x in csv_rows("https://7966.hccg.gov.tw/WEB/_IMP/API/CleanWeb/SummaryCsvForOpenData/City/hcc"):
        ri = c.route(x.get("班別", ""), x.get("清運路線名稱", ""), x.get("車號", ""))
        try: seq = int(x.get("順序") or 0)
        except Exception: seq = 0
        rec = days_from_list(x.get("回收日_星期幾", ""))
        c.stop(ri, seq, x.get("清潔公車停置地點", ""), "", None, None, hhmm(x.get("預估到達時間")), STD, rec, STD)
    return c

def keelung():
    c = City("keelung", "基隆市", "Keelung")
    for x in csv_rows("https://opendata-kl.askeycloud.com/route_klepb.csv"):
        rn = x.get("清運路線名稱", "")
        m = re.search(r"([一-鿿]{1,3}區)", rn)
        ri = c.route(m.group(1) if m else x.get("班別", ""), rn)
        try: seq = int(x.get("順序") or 0)
        except Exception: seq = 0
        rec = days_from_list(x.get("回收日(星期幾)", ""))
        c.stop(ri, seq, x.get("清運點", ""), "", fnum(x.get("緯度")), fnum(x.get("經度")), hhmm(x.get("預估到達時間")), STD, rec, STD)
    return c

def yilan():
    c = City("yilan", "宜蘭縣", "Yilan")
    rows = json_rows("https://opendata.ilepb.gov.tw/ILEPB04004?media=file")
    merged = {}
    for x in rows:
        town = (x.get("鄉鎮市") or "").replace("清潔隊", "").strip()
        rn = re.sub(r"[（(](周|週)[一二三四五六日天][)）]", "", x.get("路線名稱") or "").strip()
        k = (town, rn, x.get("清運點名稱", ""), hhmm(x.get("表定時間")))
        try: d = int(x.get("星期") or 0)
        except Exception: d = -1
        m = merged.setdefault(k, {"x": x, "days": ["0"] * 7, "seq": 9999})
        if 0 <= d <= 7: m["days"][0 if d in (0, 7) else d] = "1"
        try: m["seq"] = min(m["seq"], int(x.get("站序") or 9999))
        except Exception: pass
    for (town, rn, name, t), m in merged.items():
        ri = c.route(town, rn, m["x"].get("車號", ""))
        dd = "".join(m["days"])
        c.stop(ri, m["seq"], name, "", fnum(m["x"].get("緯度")), fnum(m["x"].get("經度")), t, dd, dd, dd)
    return c

CITIES = [("taipei", taipei), ("ntpc", ntpc), ("taichung", taichung), ("hsinchu_city", hsinchu), ("keelung", keelung), ("yilan", yilan)]

# App 直接讀的即時位置 API（不經過我們的伺服器；改網址只要改這裡，App 不用發新版）
LIVE = {
    "ntpc": {"name": "新北市", "url": "https://data.ntpc.gov.tw/api/datasets/28ab4122-60e1-4065-98e5-abccb69aaca6/csv/file", "fmt": "csv", "match": "lineid", "fields": {"key": "lineid", "car": "car", "time": "time", "lat": "latitude", "lng": "longitude"}, "every": 120},
    "taichung": {"name": "臺中市", "url": "https://newdatacenter.taichung.gov.tw/api/v1/no-auth/resource.download?rid=c923ad20-2ec6-43b9-b3ab-54527e99f7bc", "fmt": "json", "match": "car", "fields": {"key": "car", "car": "car", "time": "time", "lat": "Y", "lng": "X"}, "every": 600},
    "kaohsiung": {"name": "高雄市", "url": "https://openapi.kcg.gov.tw/Api/Service/Get/aaf4ce4b-4ca8-43de-bfaf-6dc97e89cac0", "fmt": "json", "match": "car", "note": "高雄、臺南伺服器只接受台灣網路，App 端在台灣可直接讀；格式待 App 開發時確認", "every": 120},
    "kaohsiung_eta": {"name": "高雄市（到點時間預估）", "url": "https://openapi.kcg.gov.tw/Api/Service/Get/14fe516d-ac62-4905-9325-70daae7616bd", "fmt": "json", "every": 120},
    "tainan": {"name": "臺南市", "url": "https://soa.tainan.gov.tw/Api/Service/Get/2c8a70d5-06f2-4353-9e92-c40d33bcd969", "fmt": "json", "match": "car", "every": 120},
}

def main():
    os.makedirs(OUT, exist_ok=True)
    idx_path = os.path.join(OUT, "index.json")
    old = {}
    if os.path.exists(idx_path):
        try: old = {c["id"]: c for c in json.load(open(idx_path, encoding="utf-8")).get("cities", [])}
        except Exception: pass
    today = datetime.datetime.utcnow() + datetime.timedelta(hours=8)
    cities, warn = [], []
    for cid, fn in CITIES:
        name = cid
        try:
            c = fn()
            if c.cid == "taichung":   # 臺中資料沒有順序欄，依時間排
                c.stops.sort(key=lambda s: (s[0], s[6] or "99:99"))
                cnt = {}
                for s2 in c.stops:
                    cnt[s2[0]] = cnt.get(s2[0], 0) + 1; s2[1] = cnt[s2[0]]
            else:
                c.stops.sort(key=lambda s: (s[0], s[1], s[6]))
            n = len(c.stops)
            prev = old.get(c.cid, {}).get("n", 0)
            if n == 0 or (prev and n < prev * 0.5):
                raise RuntimeError(f"筆數異常 {n}（上一版 {prev}）")
            body = {"v": today.strftime("%Y%m%d"), "city": c.cid, "name": c.name, "en": c.en, "days": "日一二三四五六", "routes": c.routes, "stops": c.stops}
            raw = json.dumps(body, ensure_ascii=False, separators=(",", ":"))
            sha = hashlib.sha1(raw.encode()).hexdigest()[:12]
            path = os.path.join(OUT, c.cid + ".json")
            if old.get(c.cid, {}).get("sha") != sha:
                open(path, "w", encoding="utf-8").write(raw)
            coords = sum(1 for s in c.stops if s[4] is not None)
            cities.append({"id": c.cid, "name": c.name, "en": c.en, "file": c.cid + ".json", "n": n, "routes": len(c.routes),
                           "coords": round(coords / n, 3), "sha": sha, "v": body["v"] if old.get(c.cid, {}).get("sha") != sha else old[c.cid].get("v", body["v"]),
                           "live": c.cid if c.cid in LIVE else ""})
            print(f"OK {c.cid}: {n} 個清運點、{len(c.routes)} 條路線、有座標 {coords}", file=sys.stderr)
        except Exception as e:
            warn.append(f"{name}: {e}")
            print(f"WARN {name}: {e} → 保留舊檔", file=sys.stderr)
            if cid in old: cities.append(old[cid])
    if not cities:
        print("全部失敗，不更新", file=sys.stderr); sys.exit(1)
    idx = {"v": today.strftime("%Y%m%d"), "updated": today.strftime("%Y-%m-%d %H:%M"), "days": "日一二三四五六",
           "cities": cities, "live": LIVE,
           "license": "政府資料開放授權條款-第1版；資料來源：各縣市政府環境保護局（政府資料開放平臺 data.gov.tw）",
           "note": "收運日依序為日一二三四五六；臺北、新竹市、基隆的一般垃圾收運日依市府公告（週三、週日停收）"}
    new = json.dumps(idx, ensure_ascii=False, indent=1)
    oldtxt = open(idx_path, encoding="utf-8").read() if os.path.exists(idx_path) else ""
    strip = lambda s: re.sub(r'"(v|updated)": "[^"]*",?', "", s)
    if strip(new) != strip(oldtxt):
        open(idx_path, "w", encoding="utf-8").write(new)
    if warn: print("::warning::" + "；".join(warn))

if __name__ == "__main__":
    main()
