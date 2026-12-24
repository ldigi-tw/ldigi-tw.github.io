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

# 手動下載的原始檔（臺中、高雄擋國外網路，GitHub 雲端抓不到 → 董事長用台灣網路下載後放這裡）
# 有原始檔的縣市優先用原始檔，資料日＝下載日；之後改由台灣的 Mac M1 自動抓時，刪掉原始檔即可
LOCAL = os.environ.get("TRASH_LOCAL", os.path.join(os.path.dirname(os.path.abspath(__file__)), "trash_raw"))
SRC_DATE = {}

def local_raw(cid):
    p = os.path.join(LOCAL, f"trash_raw_{cid}.json") if LOCAL else ""
    if not (p and os.path.exists(p)): return None
    j = json.load(open(p, encoding="utf-8"))
    at = str(j.get("at", ""))
    try: SRC_DATE[cid] = (datetime.datetime.fromisoformat(at.replace("Z", "+00:00")) + datetime.timedelta(hours=8)).strftime("%Y%m%d")
    except Exception: pass
    return j

def taichung():
    c = City("taichung", "臺中市", "Taichung")
    raw = local_raw("taichung")
    rows = raw["rows"] if raw else json_rows("https://newdatacenter.taichung.gov.tw/api/v1/no-auth/resource.download?rid=68d1a87f-7baa-4b50-8408-c36a3a7eda68")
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

# ---------------- 通用欄位對應（桃園、高雄、臺南資料格式各異，用欄名候選自動對應） ----------------
WD = {"日": 0, "天": 0, "一": 1, "二": 2, "三": 3, "四": 4, "五": 5, "六": 6}

def pick(x, *names):
    for n in names:
        for k in x:
            if k and k.strip().lower() == n.lower() and str(x[k]).strip(): return str(x[k]).strip()
    for n in names:
        for k in x:
            if k and n.lower() in k.strip().lower() and str(x[k]).strip(): return str(x[k]).strip()
    return ""

def first_time(s):
    m = re.search(r"(\d{1,2})[:：](\d{2})", s or "")
    if m: return f"{int(m.group(1)):02d}:{m.group(2)}"
    return hhmm(s)

def days_any(s, default=""):
    """ '一、三、五' / '週二,四' / '2,4,6' / '每日' → 日一二三四五六 """
    s = s or ""
    if not s.strip(): return default
    if "每日" in s or "每天" in s: return "1111111"
    d = ["0"] * 7; found = False
    for ch in re.findall(r"[日天一二三四五六]", s):
        d[WD[ch]] = "1"; found = True
    if found: return "".join(d)
    return days_from_list(s) or default

def generic(c, rows, dist_default=""):
    for x in rows:
        if not isinstance(x, dict): continue
        name = pick(x, "清運點名稱", "停留地點", "清運點", "地點", "地址", "name", "caption")
        if not name: continue
        dist = pick(x, "行政區", "區別", "鄉鎮市區", "area", "city") or dist_default
        rname = pick(x, "清運路線名稱", "路線名稱", "路線", "責任區", "linename") or "未標示路線"
        trip = pick(x, "車次")
        if trip and trip != rname: rname = f"{rname} 車次{trip}"
        car = pick(x, "車號", "車牌", "car")
        ri = c.route(dist, rname, car, car)
        try: seq = int(float(pick(x, "清運序", "順序", "站序", "rank", "項次") or 0))
        except Exception: seq = 0
        seq = seq or c.next_seq(ri)
        gt = pick(x, "一般垃圾清運時間", "停留時間", "抵達時間", "表定時間", "清運時間", "時間", "time")
        t = first_time(gt)
        g = days_any(pick(x, "一般垃圾清運日", "垃圾清運日", "清運日"), STD)
        rt = pick(x, "資源回收清運時間", "回收日", "資源回收日")
        r = days_any(rt, STD)
        ft = pick(x, "廚餘回收清運時間", "廚餘回收日", "廚餘")
        f = days_any(ft, g)
        lat = fnum(pick(x, "緯度", "latitude", "lat", "Y"))
        lng = fnum(pick(x, "經度", "longitude", "lng", "lon", "X"))
        if lat and lng and lat > lng: lat, lng = lng, lat
        c.stop(ri, seq, name, pick(x, "村里", "里別", "里", "village"), lat, lng, t, g, r, f)
    return c

def rows_any(url):
    b = get(url); t = text(b).lstrip()
    if t[:1] in "[{":
        j = json.loads(t)
        if isinstance(j, dict):
            for k in ("result", "records", "data", "Data", "value", "Table"):
                if k in j: j = j[k]; break
            if isinstance(j, dict) and "records" in j: j = j["records"]
        return j if isinstance(j, list) else []
    return list(csv.DictReader(io.StringIO(t)))

def govtw_urls(ds):
    """ 政府資料開放平臺 API：用資料集編號查出目前的下載網址（網址改了也不用改程式） """
    j = json.loads(text(get(f"https://data.gov.tw/api/v2/rest/dataset/{ds}")))
    d = j.get("result", j)
    out = []
    for r in d.get("distribution", []) or []:
        u = r.get("resourceDownloadUrl") or r.get("resourceAccessUrl") or ""
        fmt = (r.get("resourceFormat") or "").upper()
        if u: out.append((0 if fmt == "JSON" else 1 if fmt == "CSV" else 2, u))
    return [u for _, u in sorted(out)]

def ckan_urls(base, q):
    """ 縣市 CKAN 開放資料平臺：關鍵字找全部資料集的 JSON/CSV 下載網址 """
    j = json.loads(text(get(f"{base}/api/3/action/package_search?rows=200&q=" + urllib.parse.quote(q))))
    res = []
    for p in j.get("result", {}).get("results", []):
        title = p.get("title", "")
        best = None
        for r in p.get("resources", []):
            fmt = (r.get("format") or "").upper()
            if fmt in ("JSON", "CSV") and (best is None or fmt == "JSON"): best = r.get("url")
        if best: res.append((title, best))
    return res

def first_ok(urls):
    err = None
    for u in urls:
        try:
            rows = rows_any(u)
            if rows: return rows
        except Exception as e: err = e
    raise RuntimeError(f"沒有可用的下載網址（{err}）")

def taoyuan():
    c = City("taoyuan", "桃園市", "Taoyuan")
    urls = []
    try: urls += govtw_urls(25888)
    except Exception as e: print("WARN taoyuan data.gov.tw API", e, file=sys.stderr)
    try: urls += [u for t, u in ckan_urls("https://data.tycg.gov.tw", "垃圾車清運點") if "垃圾" in t]
    except Exception as e: print("WARN taoyuan tycg", e, file=sys.stderr)
    return generic(c, first_ok(urls))

def kaohsiung():
    """ 高雄：各區各一份「XX區垃圾清運路線及時間」（含經緯度）。伺服器只接受台灣網路 → 由 Mac M1 執行 """
    c = City("kaohsiung", "高雄市", "Kaohsiung")
    raw = local_raw("kaohsiung")
    if raw:   # 手動下載：{"files": {"小港": "<CSV>", ...}}（政府資料開放平臺 37 個區的資料集）
        for d, t in raw["files"].items():
            dist = d if d.endswith("區") else d + "區"
            rows = list(csv.DictReader(io.StringIO(t.lstrip("\ufeff"))))
            for x in rows:
                x["行政區"] = dist   # 少數列地址含逗號會錯欄，行政區一律用資料集本身的區
                z = (x.get("責任區") or "").strip()
                if re.fullmatch(r"[一二三四五六七八九十]+", z): x["責任區"] = f"第{z}責任區"
            generic(c, rows, dist)
        # 車號：高雄「垃圾車到點時間預估」API 的 (區, 責任區, 車次) → 車號（tools/trash_kaohsiung_cars.txt，台灣網路手動更新）
        # 有車號 App 才能對上「垃圾車動態資訊」API 的即時位置
        cars = {}
        cp = os.path.join(os.path.dirname(os.path.abspath(__file__)), "trash_kaohsiung_cars.txt")
        if os.path.exists(cp):
            for e in open(cp, encoding="utf-8").read().strip().split(";"):
                a = e.split("|")
                if len(a) == 4: cars[(a[0], a[1], a[2])] = a[3].rstrip("*")
        norm = {"北鳳山區": "鳳山區", "南鳳山區": "鳳山區", "三民東區": "三民區", "三民西區": "三民區"}
        hit = 0
        for r in c.routes:
            m = re.fullmatch(r"(?:第(.+)責任區|(.+?)) 車次(\S+)", r[1])
            if not m: continue
            car = cars.get((norm.get(r[0], r[0]), m.group(1) or m.group(2), m.group(3)), "")
            if car: r[2] = r[3] = car; hit += 1
        print(f"kaohsiung: {hit}/{len(c.routes)} 條路線對上車號", file=sys.stderr)
        for st in c.stops:   # 座標明顯不在高雄（原始資料打錯）就不用，避免「離我最近」跑錯
            if st[4] is None or st[5] is None or not (22.3 < st[4] < 23.5 and 120.1 < st[5] < 121.1): st[4] = st[5] = None
        return c
    sets = [(t, u) for t, u in ckan_urls("https://data.kcg.gov.tw", "垃圾清運路線及時間") if "垃圾清運路線" in t]
    ok = 0
    for title, u in sets:
        m = re.search(r"高雄市(.{1,3}區)", title)
        try:
            generic(c, rows_any(u), m.group(1) if m else ""); ok += 1
        except Exception as e:
            print("WARN kaohsiung", title, e, file=sys.stderr)
        time.sleep(0.5)
    print(f"kaohsiung: {ok}/{len(sets)} 個區的資料集", file=sys.stderr)
    return c

TAINAN_URL = "https://soa.tainan.gov.tw/Api/Service/Get/84df8cd6-8741-41ed-919c-5105a28ecd6d"   # 臺南市垃圾清運點資料（只接受台灣網路）

def tainan():
    """ 臺南：市府資料開放平台「臺南市垃圾清運點資料」（含座標、收運日、回收日）。
    伺服器只接受台灣網路 → 由 Linode 主機經台灣出口抓原始檔（{"rows":[...]}），這裡只負責轉檔 """
    c = City("tainan", "臺南市", "Tainan")
    raw = local_raw("tainan")
    rows = raw["rows"] if raw else json_rows(TAINAN_URL)
    def num(v):
        try: return int(float(v))
        except Exception: return 0
    rows = sorted((x for x in rows if isinstance(x, dict)), key=lambda x: (str(x.get("AREA") or ""), num(x.get("ROUTEID")), num(x.get("ROUTEORDER"))))
    for x in rows:
        name = str(x.get("POINTNAME") or "").strip()
        if not name: continue
        rid = str(x.get("ROUTEID") or "").strip()
        ri = c.route(str(x.get("AREA") or "").strip(), f"路線 {rid}" if rid else "未標示路線")
        seq = num(x.get("ROUTEORDER")) or c.next_seq(ri)
        g = days_any(str(x.get("WORKDAY") or x.get("WORDDAY") or ""), STD)
        rs = str(x.get("RECYCLEDAY") or "").strip()
        r = "0000000" if "無" in rs else days_any(rs, "")   # 「無清運」＝這個點不收資源回收
        lat, lng = fnum(x.get("LATITUDE")), fnum(x.get("LONGITUDE"))
        if lat is None or lng is None or not (22.8 < lat < 23.5 and 120.0 < lng < 120.7): lat = lng = None   # 座標明顯不在臺南就不用
        c.stop(ri, seq, name, str(x.get("VILLAGE") or ""), lat, lng, hhmm(str(x.get("TIME") or "")), g, r, g)
    return c

# 雲端（GitHub Actions）負責的 5 個縣市
CITIES = [("taipei", taipei), ("ntpc", ntpc), ("hsinchu_city", hsinchu), ("keelung", keelung), ("yilan", yilan)]
# 備用（目前停用，董事長 2026-12-05 決定先維持 6 縣市）：桃園、高雄、臺南從 GitHub 雲端連不到，
# 需在台灣網路以 TRASH_SET=tw 執行；網址尚未實測。沒有排程會跑這組。
# 2026-12-24 起：臺中、高雄、臺南（來源只接受台灣 IP）改由 Linode 主機每天經台灣出口抓原始檔，
# 再以 TRASH_SET=local 執行本程式轉檔並推回本倉庫（主機程式 /opt/trash_tw，說明見 AI-Knowledge）。雲端不再抓這兩市。
CITIES_TW = [("taichung", taichung), ("taoyuan", taoyuan), ("kaohsiung", kaohsiung), ("tainan", tainan)]
ORDER = ["taipei", "ntpc", "taichung", "hsinchu_city", "keelung", "yilan", "taoyuan", "kaohsiung", "tainan"]   # index.json 的縣市順序

# App 直接讀的即時位置 API（不經過我們的伺服器；改網址只要改這裡，App 不用發新版）
LIVE = {
    "ntpc": {"name": "新北市", "url": "https://data.ntpc.gov.tw/api/datasets/28ab4122-60e1-4065-98e5-abccb69aaca6/csv/file", "fmt": "csv", "match": "lineid", "fields": {"key": "lineid", "car": "car", "time": "time", "lat": "latitude", "lng": "longitude"}, "every": 120},
    "taichung": {"name": "臺中市", "url": "https://newdatacenter.taichung.gov.tw/api/v1/no-auth/resource.download?rid=c923ad20-2ec6-43b9-b3ab-54527e99f7bc", "fmt": "json", "match": "car", "fields": {"key": "car", "car": "car", "time": "time", "lat": "Y", "lng": "X"}, "every": 600},
    "kaohsiung": {"name": "高雄市", "url": "https://openapi.kcg.gov.tw/Api/Service/Get/aaf4ce4b-4ca8-43de-bfaf-6dc97e89cac0", "fmt": "json", "match": "car", "fields": {"key": "car", "car": "car", "time": "time", "lat": "y", "lng": "x"}, "note": "伺服器只接受台灣網路（App 在台灣可直接讀）；2026-12-21 實測 {data:[{linid,car,time,location,x,y}]}", "every": 120},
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
    ts = os.environ.get("TRASH_SET", "")
    if ts == "tw": run = CITIES_TW
    elif ts == "local": run = [(cid, fn) for cid, fn in CITIES + CITIES_TW if local_raw(cid) is not None]
    else: run = CITIES + [(cid, fn) for cid, fn in CITIES_TW if local_raw(cid) is not None]
    cities, warn = [], []
    for cid, fn in run:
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
            body = {"v": SRC_DATE.get(c.cid, today.strftime("%Y%m%d")), "city": c.cid, "name": c.name, "en": c.en, "days": "日一二三四五六", "routes": c.routes, "stops": c.stops}
            raw = json.dumps(body, ensure_ascii=False, separators=(",", ":"))
            # sha 只看班表內容（不含日期）：內容沒變就不重寫檔案，App 不用重新下載
            sha = hashlib.sha1(json.dumps([c.routes, c.stops], ensure_ascii=False).encode()).hexdigest()[:12]
            path = os.path.join(OUT, c.cid + ".json")
            if old.get(c.cid, {}).get("sha") != sha:
                open(path, "w", encoding="utf-8").write(raw)
            coords = sum(1 for s in c.stops if s[4] is not None)
            cities.append({"id": c.cid, "name": c.name, "en": c.en, "file": c.cid + ".json", "n": n, "routes": len(c.routes),
                           "coords": round(coords / n, 3), "sha": sha, "v": SRC_DATE.get(c.cid, body["v"]),   # v＝資料日：最後一次成功向政府抓到資料的日期（手動檔＝下載日）
                           "live": c.cid if "fields" in LIVE.get(c.cid, {}) else ""})   # 欄位對應確認過的才標「即時位置」
            print(f"OK {c.cid}: {n} 個清運點、{len(c.routes)} 條路線、有座標 {coords}", file=sys.stderr)
        except Exception as e:
            warn.append(f"{name}: {e}")
            print(f"WARN {name}: {e} → 保留舊檔", file=sys.stderr)
            if cid in old: cities.append(old[cid])
    if not cities:
        print("全部失敗，不更新", file=sys.stderr); sys.exit(1)
    # 另一台機器負責的縣市（雲端↔Mac M1）原樣保留，不會被這次執行刪掉
    mine = {cid for cid, _ in run}
    order = ORDER
    cities += [v for k, v in old.items() if k not in mine]
    cities.sort(key=lambda e: order.index(e["id"]) if e["id"] in order else 99)
    idx = {"v": today.strftime("%Y%m%d"), "updated": today.strftime("%Y-%m-%d %H:%M"), "days": "日一二三四五六",
           "cities": cities, "live": LIVE,
           "license": "政府資料開放授權條款-第1版；資料來源：各縣市政府環境保護局（政府資料開放平臺 data.gov.tw）",
           "note": "收運日依序為日一二三四五六；臺北、新竹市、基隆、桃園、高雄、臺南的一般垃圾收運日若資料未提供，依常見公告（週三、週日停收）；臺中、高雄、臺南的資料來源只接受台灣網路，由台灣出口每日更新"}
    new = json.dumps(idx, ensure_ascii=False, indent=1)
    oldtxt = open(idx_path, encoding="utf-8").read() if os.path.exists(idx_path) else ""
    # 只忽略最上層的 v／updated；縣市的資料日（v）有前進就要寫入，App 才看得到「今天確認過」
    strip = lambda s: re.sub(r'(?m)^ "(v|updated)": "[^"]*",?', "", s)
    if strip(new) != strip(oldtxt):
        open(idx_path, "w", encoding="utf-8").write(new)
    if warn: print("::warning::" + "；".join(warn))

if __name__ == "__main__":
    main()
