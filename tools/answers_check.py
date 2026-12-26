#!/usr/bin/env python3
"""解答之書（Answer Book: Ask & Know）資料檢查。

用法：
    python3 tools/answers_check.py            # 檢查 answers/index.json 指到的那一版
    python3 tools/answers_check.py --file answers/answers-v1.json --no-index

檢查項目：JSON 格式、則數、id 連號、tone 數量、各欄位長度、重複與近似重複、
簡體字（以 Big5 字集比對：不在 Big5 內的漢字視為非台灣繁體用字）、半形標點、
禁用字、index.json 的 sha256／bytes／count／limits 是否和檔案一致。
不合格時結束碼為 1（GitHub Actions 會因此失敗）。只用 Python 標準函式庫。
"""
import argparse
import hashlib
import json
import os
import re
import sys
from difflib import SequenceMatcher

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

TOTAL = 720
TONE_COUNT = {"yes": 180, "no": 120, "wait": 120, "act": 120, "reflect": 120, "open": 60}
TONES = [
    {"id": "yes", "zh": "肯定", "en": "Yes"},
    {"id": "no", "zh": "否定", "en": "No"},
    {"id": "wait", "zh": "等待", "en": "Wait"},
    {"id": "act", "zh": "行動", "en": "Act"},
    {"id": "reflect", "zh": "自省", "en": "Reflect"},
    {"id": "open", "zh": "開放", "en": "Open"},
]
FIELDS = ["id", "tone", "zh", "en", "zh_note", "en_note", "zh_tip", "en_tip"]
SIMILAR = 0.85

# 長度：中文算「字」（不含空白），英文算「單字」
LEN_ZH = {"zh": (2, 16), "zh_note": (80, 140), "zh_tip": (12, 30)}
LEN_EN = {"en": (1, 8), "en_note": (50, 100), "en_tip": (6, 20)}

BAN_ZH = [
    "免費", "保證", "一定中獎", "中獎", "100%", "１００％", "百分之百", "準確率",
    "股票", "下注", "賭博", "賭一把", "賭注", "打賭", "賭場", "彩券", "樂透", "停藥", "處方藥", "處方箋", "自殺", "自殘", "報復", "復仇",
    "必定", "注定", "註定", "預言", "算命", "解答之書",
]
BAN_EN = [
    r"\bfree\b", r"\bguarantee", r"\bbook of answers\b", r"\bjackpot\b", r"\bbets?\b",
    r"\bgambl", r"\bstocks?\b", r"\blottery\b", r"\brevenge\b", r"\bsuicid", r"100\s*%",
    r"\bprescription\b", r"\bdestin(y|ed)\b", r"\bprophe", r"\bfortune[- ]tell",
]
HALF_PUNCT = re.compile(r"[,.!?:;()\"']")
HAN = re.compile(r"[\u3400-\u9fff\uf900-\ufaff]")
LATIN = re.compile(r"[A-Za-z]")
LIMIT_KEYS = ["basic_daily", "advanced_free_daily", "advanced_member_daily",
              "advanced_per_reward_ad", "reward_ads_daily_max"]


def zh_len(s):
    return len(re.sub(r"\s", "", s))


def han_count(s):
    return len(HAN.findall(s))


def en_words(s):
    return len(re.findall(r"[A-Za-z0-9]+(?:['’\-][A-Za-z0-9]+)*", s))


def not_big5(s):
    """回傳不在 Big5（cp950）內的漢字清單：簡體字與非台灣常用字都會被抓到。"""
    bad = []
    for ch in s:
        if HAN.match(ch):
            try:
                ch.encode("cp950")
            except UnicodeEncodeError:
                bad.append(ch)
    return bad


def norm_zh(s):
    return re.sub(r"[^\u3400-\u9fff]", "", s)


def norm_en(s):
    return re.sub(r"[^a-z0-9 ]", "", s.lower()).strip()


def near_dups(items, norm):
    """items: [(id, text)]；回傳相同或相似度 >= SIMILAR 的配對。"""
    out = []
    vals = [(i, norm(t)) for i, t in items]
    for a in range(len(vals)):
        ia, ta = vals[a]
        sm = SequenceMatcher(None, ta)
        la = len(ta)
        for b in range(a + 1, len(vals)):
            ib, tb = vals[b]
            lb = len(tb)
            if ta == tb:
                out.append((ia, ib, 1.0))
                continue
            # 長度差太多不可能到 0.85，先跳過以加快速度
            if 2.0 * min(la, lb) / (la + lb or 1) < SIMILAR:
                continue
            sm.set_seq2(tb)
            if sm.quick_ratio() >= SIMILAR and sm.ratio() >= SIMILAR:
                out.append((ia, ib, round(sm.ratio(), 2)))
    return out


def check_answers(data, errs, total=TOTAL, tone_count=None):
    tone_count = tone_count or TONE_COUNT
    if not isinstance(data, dict):
        errs.append("最外層必須是物件")
        return
    if not isinstance(data.get("version"), int) or data["version"] < 1:
        errs.append("version 必須是 1 以上的整數")
    if not isinstance(data.get("updated"), str) or not re.match(r"^\d{4}-\d\d-\d\dT\d\d:\d\d:\d\d[+-]\d\d:\d\d$", data.get("updated", "")):
        errs.append("updated 格式要像 2026-12-26T00:00:00+08:00")
    if data.get("tones") != TONES:
        errs.append("tones 必須是規格裡的 6 種（id、zh、en 與順序都要一致）")
    ans = data.get("answers")
    if not isinstance(ans, list):
        errs.append("answers 必須是陣列")
        return
    if len(ans) != total:
        errs.append("則數應為 %d，實際 %d" % (total, len(ans)))
    cnt = {}
    for i, a in enumerate(ans):
        tag = "第 %d 筆" % (i + 1)
        if not isinstance(a, dict):
            errs.append(tag + "：不是物件")
            continue
        if list(a.keys()) != FIELDS:
            errs.append("%s：欄位應為 %s，實際 %s" % (tag, FIELDS, list(a.keys())))
            continue
        if a["id"] != i + 1:
            errs.append("%s：id 應為 %d（連號、不可跳號或重複），實際 %r" % (tag, i + 1, a["id"]))
        tag = "id %s" % a["id"]
        if a["tone"] not in tone_count:
            errs.append("%s：tone %r 不在 6 種之內" % (tag, a["tone"]))
        cnt[a["tone"]] = cnt.get(a["tone"], 0) + 1
        for k in FIELDS[2:]:
            v = a[k]
            if not isinstance(v, str) or v != v.strip() or not v:
                errs.append("%s：%s 必須是前後沒有空白的非空字串" % (tag, k))
                continue
            if "\n" in v or "\t" in v or "  " in v:
                errs.append("%s：%s 不可有換行、定位字元或連續空白" % (tag, k))
            if k.startswith("zh"):
                n = han_count(v) if k == "zh" else zh_len(v)
                lo, hi = LEN_ZH[k]
                if not lo <= n <= hi:
                    errs.append("%s：%s 長度 %d 字，應為 %d～%d" % (tag, k, n, lo, hi))
                bad = not_big5(v)
                if bad:
                    errs.append("%s：%s 有簡體或非台灣常用字 %s" % (tag, k, "".join(bad)))
                if HALF_PUNCT.search(v):
                    errs.append("%s：%s 有半形標點，請用全形" % (tag, k))
                if LATIN.search(v):
                    errs.append("%s：%s 不應出現英文字母" % (tag, k))
                for w in BAN_ZH:
                    if w in v:
                        errs.append("%s：%s 有禁用字「%s」" % (tag, k, w))
            else:
                n = en_words(v)
                lo, hi = LEN_EN[k]
                if not lo <= n <= hi:
                    errs.append("%s：%s 長度 %d 個字，應為 %d～%d" % (tag, k, n, lo, hi))
                if HAN.search(v) or re.search(r"[\u3000-\u303f\uff00-\uffef]", v):
                    errs.append("%s：%s 不應出現中文字或全形符號" % (tag, k))
                for w in BAN_EN:
                    if re.search(w, v, re.I):
                        errs.append("%s：%s 有禁用字 %s" % (tag, k, w))
    for t, n in tone_count.items():
        if cnt.get(t, 0) != n:
            errs.append("tone %s 應為 %d 則，實際 %d" % (t, n, cnt.get(t, 0)))
    good = [a for a in ans if isinstance(a, dict) and list(a.keys()) == FIELDS and all(isinstance(a[k], str) for k in FIELDS[2:])]
    for k, norm in (("zh", norm_zh), ("en", norm_en), ("zh_tip", norm_zh), ("en_tip", norm_en)):
        for ia, ib, r in near_dups([(a["id"], a[k]) for a in good], norm):
            errs.append("%s 重複或太相似（%.2f）：id %s 與 id %s" % (k, r, ia, ib))
    for k in ("zh_note", "en_note"):
        seen = {}
        for a in good:
            if a[k] in seen:
                errs.append("%s 完全相同：id %s 與 id %s" % (k, seen[a[k]], a["id"]))
            seen[a[k]] = a["id"]


def check_index(idx, errs):
    if not isinstance(idx, dict):
        errs.append("index.json 最外層必須是物件")
        return None
    path = idx.get("file")
    if not isinstance(path, str) or not re.match(r"^answers/answers-v\d+\.json$", path):
        errs.append("index.json 的 file 要像 answers/answers-v1.json")
        return None
    full = os.path.join(ROOT, path)
    if not os.path.isfile(full):
        errs.append("index.json 指到的檔案不存在：" + path)
        return None
    raw = open(full, "rb").read()
    if raw.startswith(b"\xef\xbb\xbf"):
        errs.append(path + " 不可以有 BOM")
    if hashlib.sha256(raw).hexdigest() != idx.get("sha256"):
        errs.append("index.json 的 sha256 和 %s 不一致" % path)
    if len(raw) != idx.get("bytes"):
        errs.append("index.json 的 bytes（%r）和 %s 實際大小（%d）不一致" % (idx.get("bytes"), path, len(raw)))
    try:
        data = json.loads(raw.decode("utf-8"))
    except Exception as e:  # noqa: BLE001
        errs.append("%s 不是合法的 UTF-8 JSON：%s" % (path, e))
        return None
    if idx.get("count") != len(data.get("answers", [])):
        errs.append("index.json 的 count 和實際則數不一致")
    if idx.get("version") != data.get("version"):
        errs.append("index.json 的 version 和資料檔不一致")
    if idx.get("updated") != data.get("updated"):
        errs.append("index.json 的 updated 和資料檔不一致")
    m = re.search(r"-v(\d+)\.json$", path)
    if m and int(m.group(1)) != data.get("version"):
        errs.append("檔名的版本號和檔案裡的 version 不一致")
    ma = idx.get("min_app")
    if not (isinstance(ma, dict) and all(isinstance(ma.get(k), str) and re.match(r"^\d+\.\d+\.\d+$", ma[k]) for k in ("ios", "android"))):
        errs.append("index.json 的 min_app 要有 ios、android，格式 1.0.0")
    lim = idx.get("limits")
    if not isinstance(lim, dict) or sorted(lim.keys()) != sorted(LIMIT_KEYS):
        errs.append("index.json 的 limits 要剛好有：" + "、".join(LIMIT_KEYS))
    else:
        for k in LIMIT_KEYS:
            if type(lim[k]) is not int or lim[k] < 0:
                errs.append("limits.%s 必須是 0 以上的整數" % k)
    if json.dumps(data, ensure_ascii=False, indent=2).encode("utf-8") + b"\n" != raw:
        errs.append(path + " 的排版必須是 UTF-8、2 空格縮排、結尾一個換行")
    return data


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--file", help="只檢查這個解答檔（相對於倉庫根目錄）")
    ap.add_argument("--no-index", action="store_true", help="不檢查 index.json")
    args = ap.parse_args()
    errs = []
    data = None
    if not args.no_index:
        ipath = os.path.join(ROOT, "answers", "index.json")
        try:
            idx = json.load(open(ipath, encoding="utf-8"))
        except Exception as e:  # noqa: BLE001
            errs.append("answers/index.json 讀不到或不是合法 JSON：%s" % e)
            idx = None
        if idx is not None:
            data = check_index(idx, errs)
    if args.file:
        try:
            data = json.load(open(os.path.join(ROOT, args.file), encoding="utf-8"))
        except Exception as e:  # noqa: BLE001
            errs.append("%s 讀不到或不是合法 JSON：%s" % (args.file, e))
            data = None
    if data is not None:
        check_answers(data, errs)
    if errs:
        print("檢查不合格，共 %d 項：" % len(errs))
        for e in errs[:300]:
            print(" - " + e)
        if len(errs) > 300:
            print(" …其餘 %d 項省略" % (len(errs) - 300))
        return 1
    cnt = {}
    for a in data["answers"]:
        cnt[a["tone"]] = cnt.get(a["tone"], 0) + 1
    print("檢查通過：%d 則；%s" % (len(data["answers"]), "、".join("%s %d" % (t, cnt[t]) for t in TONE_COUNT)))
    return 0


if __name__ == "__main__":
    sys.exit(main())
