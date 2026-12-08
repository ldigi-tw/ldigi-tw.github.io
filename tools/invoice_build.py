#!/usr/bin/env python3
"""統一發票中獎號碼 → invoice/prizes.json（iOS／Android／網站共用，只維護這一份）

來源：財政部電子發票整合服務平台 RSS  https://invoice.etax.nat.gov.tw/invoice.xml
排程：.github/workflows/invoice.yml（每天一次；單月 25、26 日下午每 15 分鐘）
規則：
- 每期必須有特別獎、特獎各 1 組、頭獎至少 1 組，全部是 8 位數字；格式不對就整次不寫入（寧可晚更新，不能寫錯號碼）。
- 已經寫入的期別若來源暫時少給，不會被刪；同一期號碼跟上次不同時照來源更新並印出警告。
- 最多保留 12 期（2 年）。內容沒變就不改檔（不產生 commit）。
輸出格式見 invoice/README.md。
"""
import datetime
import json
import os
import re
import sys
import urllib.request
import xml.etree.ElementTree as ET

SRC = "https://invoice.etax.nat.gov.tw/invoice.xml"
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "invoice", "prizes.json")
UA = {"User-Agent": "ldigi-invoice-bot/1.0 (+https://ldigi-tw.github.io/)"}
KEEP = 12


def fetch():
    last = None
    for i in range(4):
        try:
            with urllib.request.urlopen(urllib.request.Request(SRC, headers=UA), timeout=40) as r:
                return r.read()
        except Exception as e:  # noqa
            last = e
            print(f"抓取失敗（第 {i + 1} 次）：{type(e).__name__} {e}", flush=True)
    raise SystemExit(f"來源連不上：{last}")


def nums(s):
    return [x for x in re.split(r"[、,，\s]+", s.strip()) if x]


def parse(raw):
    root = ET.fromstring(raw)
    out = []
    for it in root.iter("item"):
        title = (it.findtext("title") or "").strip()
        m = re.search(r"(\d{2,3})\s*年\s*(\d{1,2})\s*[~\-－～]\s*(\d{1,2})\s*月", title)
        if not m:
            print("看不懂的期別，略過：", title); continue
        y, m1, m2 = int(m.group(1)), int(m.group(2)), int(m.group(3))
        desc = re.sub(r"<[^>]+>", "\n", it.findtext("description") or "")
        tiers = {}
        for line in desc.splitlines():
            mm = re.match(r"\s*(特別獎|特獎|頭獎|增開六獎)\s*[：:]\s*(.+)", line)
            if mm:
                tiers[mm.group(1)] = nums(mm.group(2))
        sup, spe, fst, six = tiers.get("特別獎", []), tiers.get("特獎", []), tiers.get("頭獎", []), tiers.get("增開六獎", [])
        ok = (len(sup) == 1 and len(spe) == 1 and 1 <= len(fst) <= 6
              and all(re.fullmatch(r"\d{8}", n) for n in sup + spe + fst)
              and all(re.fullmatch(r"\d{3}", n) for n in six))
        if not ok:
            raise SystemExit(f"號碼格式不對，整次不寫入：{title} {tiers}")
        # 開獎日：該期第二個月的下一個月 25 日；領獎期間：開獎次月 6 日起 3 個月
        dy, dm = (y + 1911 + (1 if m2 == 12 else 0)), (1 if m2 == 12 else m2 + 1)
        ry, rm = (dy + (1 if dm == 12 else 0)), (1 if dm == 12 else dm + 1)
        ey, em = ry + (rm + 2) // 12, (rm + 2) % 12 + 1
        out.append({
            "id": f"{y:03d}{m1:02d}",
            "period": f"{y}年{m1:02d}-{m2:02d}月",
            "period_en": f"{datetime.date(2000, m1, 1):%b}–{datetime.date(2000, m2, 1):%b} {y + 1911}",
            "year": y + 1911, "months": [m1, m2],
            "draw_date": f"{dy}-{dm:02d}-25",
            "redeem_from": f"{ry}-{rm:02d}-06", "redeem_to": f"{ey}-{em:02d}-05",
            "super_prize": sup[0], "special_prize": spe[0],
            "first_prize": ",".join(fst), "add_six_prize": ",".join(six),
        })
    if not out:
        raise SystemExit("來源沒有任何期別，不寫入")
    return out


def main():
    new = parse(fetch())
    old = {}
    if os.path.exists(OUT):
        try:
            old = {p["id"]: p for p in json.load(open(OUT, encoding="utf-8")).get("data", [])}
        except Exception as e:
            print("舊檔讀不了，重建：", e)
    merged = dict(old)
    for p in new:
        o = old.get(p["id"])
        if o and any(o.get(k) != p[k] for k in ("super_prize", "special_prize", "first_prize", "add_six_prize")):
            print(f"⚠️ {p['period']} 號碼跟上次不同，依來源更新：{o} → {p}")
        merged[p["id"]] = p
    data = sorted(merged.values(), key=lambda p: p["id"], reverse=True)[:KEEP]
    prev = None
    if os.path.exists(OUT):
        try:
            prev = json.load(open(OUT, encoding="utf-8")).get("data")
        except Exception:
            prev = None
    if prev == data:
        print(f"沒有變動（最新一期 {data[0]['period']}）"); return
    doc = {"v": 1, "status": "success",
           "updated": datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
           "source": SRC, "source_name": "財政部電子發票整合服務平台",
           "note": "結果僅供參考，以財政部公告為準。", "data": data}
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    open(OUT, "w", encoding="utf-8").write(json.dumps(doc, ensure_ascii=False, indent=1) + "\n")
    print(f"已更新：{len(data)} 期，最新 {data[0]['period']}")


if __name__ == "__main__":
    sys.exit(main())
