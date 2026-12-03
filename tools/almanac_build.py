#!/usr/bin/env python3
"""好日子農民曆 GoodDay Almanac：用傳統規則推算每日宜忌、沖煞、吉時，輸出 almanac/{年}.json（Android／iOS 共用，兩邊不另外推算）
曆法（農曆、節氣、干支）用 sxtwl（壽星天文曆）。規則：
  建除十二神：日支 − 月建（節氣月）
  黃道黑道十二神：依月支決定青龍起點；時辰吉凶依日支決定青龍起點（黃道時＝吉時）
  宜忌：依建除十二神的傳統宜忌，再依黃道／黑道、月破、四離四絕調整
  沖煞：日支相沖生肖、煞方（申子辰煞南、寅午戌煞北、亥卯未煞西、巳酉丑煞東）
  喜神、財神、福神：依日干
規則只寫在這裡；要改規則就改這支程式並重跑，兩平台同時更新。
"""
import json, os, sys, datetime, hashlib
import sxtwl

OUT = "almanac"
YEARS = range(2025, 2036)
GAN = "甲乙丙丁戊己庚辛壬癸"
ZHI = "子丑寅卯辰巳午未申酉戌亥"
ANIMAL = "鼠牛虎兔龍蛇馬羊猴雞狗豬"
ANIMAL_EN = ["Rat", "Ox", "Tiger", "Rabbit", "Dragon", "Snake", "Horse", "Goat", "Monkey", "Rooster", "Dog", "Pig"]
JQ = ["冬至", "小寒", "大寒", "立春", "雨水", "驚蟄", "春分", "清明", "穀雨", "立夏", "小滿", "芒種", "夏至", "小暑", "大暑", "立秋", "處暑", "白露", "秋分", "寒露", "霜降", "立冬", "小雪", "大雪"]
JQ_EN = ["Winter Solstice", "Minor Cold", "Major Cold", "Start of Spring", "Rain Water", "Awakening of Insects", "Spring Equinox", "Clear and Bright", "Grain Rain", "Start of Summer", "Grain Buds", "Grain in Ear", "Summer Solstice", "Minor Heat", "Major Heat", "Start of Autumn", "End of Heat", "White Dew", "Autumn Equinox", "Cold Dew", "Frost's Descent", "Start of Winter", "Minor Snow", "Major Snow"]
JIANCHU = "建除滿平定執破危成收開閉"
JIANCHU_EN = ["Establish", "Remove", "Full", "Balance", "Stable", "Initiate", "Destruction", "Danger", "Success", "Receive", "Open", "Close"]
SHEN = ["青龍", "明堂", "天刑", "朱雀", "金匱", "天德", "白虎", "玉堂", "天牢", "玄武", "司命", "勾陳"]
SHEN_EN = ["Azure Dragon", "Bright Hall", "Heavenly Punishment", "Vermilion Bird", "Golden Coffer", "Heavenly Virtue", "White Tiger", "Jade Hall", "Heavenly Prison", "Black Tortoise", "Life Governor", "Curved Array"]
HUANGDAO = {0, 1, 4, 5, 7, 10}   # 青龍 明堂 金匱 天德 玉堂 司命
# 青龍起點：依（月支或日支）：寅申→子、卯酉→寅、辰戌→辰、巳亥→午、子午→申、丑未→戌
QL_START = {2: 0, 8: 0, 3: 2, 9: 2, 4: 4, 10: 4, 5: 6, 11: 6, 0: 8, 6: 8, 1: 10, 7: 10}
LMONTH = ["正月", "二月", "三月", "四月", "五月", "六月", "七月", "八月", "九月", "十月", "冬月", "臘月"]
LDAY = ["初一", "初二", "初三", "初四", "初五", "初六", "初七", "初八", "初九", "初十", "十一", "十二", "十三", "十四", "十五", "十六", "十七", "十八", "十九", "二十", "廿一", "廿二", "廿三", "廿四", "廿五", "廿六", "廿七", "廿八", "廿九", "三十"]
DIRS = {"東": "E", "南": "S", "西": "W", "北": "N", "東北": "NE", "東南": "SE", "西北": "NW", "西南": "SW"}
XI = {0: "東北", 5: "東北", 1: "西北", 6: "西北", 2: "西南", 7: "西南", 3: "南", 8: "南", 4: "東南", 9: "東南"}           # 喜神
CAI = {0: "東北", 1: "東北", 2: "西南", 3: "西南", 4: "北", 5: "北", 6: "東", 7: "東", 8: "南", 9: "南"}                     # 財神
FU = {0: "東南", 1: "東南", 2: "東", 3: "東", 4: "北", 5: "南", 6: "西南", 7: "西南", 8: "西北", 9: "西北"}                    # 福神
SHA = {8: "南", 0: "南", 4: "南", 2: "北", 6: "北", 10: "北", 11: "西", 3: "西", 7: "西", 5: "東", 9: "東", 1: "東"}

# 建除十二神的傳統宜忌（基本盤）
YI = {
    "建": ["出行", "上任", "會友", "求財", "祈福"], "除": ["祭祀", "祈福", "沐浴", "掃舍", "求醫", "解除"],
    "滿": ["祭祀", "祈福", "開市", "交易", "納財", "立券"], "平": ["祭祀", "修飾垣牆", "平治道塗"],
    "定": ["祭祀", "祈福", "嫁娶", "訂盟", "納采", "入宅", "移徙", "開市", "交易", "安床"], "執": ["祭祀", "祈福", "捕捉", "納采", "修造"],
    "破": ["求醫", "破屋壞垣"], "危": ["祭祀", "祈福", "安床", "納財"],
    "成": ["嫁娶", "開市", "入宅", "移徙", "出行", "動土", "交易", "立券", "納財", "安床", "入學", "栽種"], "收": ["納財", "交易", "捕捉", "栽種", "祭祀"],
    "開": ["開市", "交易", "入學", "出行", "動土", "嫁娶", "入宅", "移徙", "祈福", "修造"], "閉": ["安葬", "築堤", "補垣", "祭祀"],
}
JI = {
    "建": ["動土", "開倉", "安葬", "破土"], "除": ["嫁娶", "遠行", "出行"], "滿": ["動土", "安葬", "上任", "栽種"],
    "平": ["嫁娶", "開市", "安葬", "入宅"], "定": ["訴訟", "出行", "遠行"], "執": ["開市", "出行", "移徙", "入宅"],
    "破": ["嫁娶", "開市", "入宅", "移徙", "出行", "動土", "安床", "交易", "訂盟"], "危": ["登高", "出行", "嫁娶", "行船"],
    "成": ["訴訟"], "收": ["出行", "安葬", "動土", "嫁娶"], "開": ["安葬", "破土"], "閉": ["開市", "出行", "嫁娶", "動土", "求醫", "入宅"],
}
BIG = ["嫁娶", "開市", "入宅", "移徙", "動土", "安床", "訂盟", "交易", "立券"]
TERMS_EN = {
    "祭祀": "Worship", "祈福": "Pray for blessings", "出行": "Travel", "上任": "Take office", "會友": "Meet friends", "求財": "Seek wealth", "沐浴": "Bathe",
    "掃舍": "Clean house", "求醫": "Seek medical care", "解除": "Remove obstacles", "開市": "Open business", "交易": "Trade", "納財": "Receive wealth",
    "立券": "Sign contracts", "修飾垣牆": "Repair walls", "平治道塗": "Repair roads", "嫁娶": "Marriage", "訂盟": "Engagement", "納采": "Betrothal gifts",
    "入宅": "Move into new home", "移徙": "Move house", "安床": "Set up bed", "捕捉": "Catch pests", "修造": "Renovate", "破屋壞垣": "Demolish",
    "動土": "Break ground", "入學": "Start school", "栽種": "Planting", "安葬": "Burial", "築堤": "Build embankments", "補垣": "Mend walls",
    "開倉": "Open granary", "破土": "Dig ground", "遠行": "Long journey", "訴訟": "Lawsuits", "登高": "Climb heights", "行船": "Sail", "諸事不宜": "Avoid major events",
}
# 節日（農曆）
LFEST = {(1, 1): "春節", (1, 9): "天公生", (1, 15): "元宵節", (2, 2): "土地公生．頭牙", (2, 19): "觀音誕辰", (3, 23): "媽祖誕辰", (4, 8): "浴佛節",
         (5, 5): "端午節", (6, 19): "觀音成道", (6, 24): "關公誕辰", (7, 7): "七夕", (7, 15): "中元節", (8, 15): "中秋節", (9, 9): "重陽節",
         (9, 19): "觀音出家", (12, 8): "臘八節", (12, 16): "尾牙", (12, 24): "送神"}
LFEST_EN = {"春節": "Lunar New Year", "天公生": "Jade Emperor's Birthday", "元宵節": "Lantern Festival", "土地公生．頭牙": "Earth God's Birthday",
            "觀音誕辰": "Guanyin's Birthday", "媽祖誕辰": "Mazu's Birthday", "浴佛節": "Buddha's Birthday", "端午節": "Dragon Boat Festival",
            "觀音成道": "Guanyin Enlightenment Day", "關公誕辰": "Guan Gong's Birthday", "七夕": "Qixi Festival", "中元節": "Ghost Festival",
            "中秋節": "Mid-Autumn Festival", "重陽節": "Double Ninth Festival", "觀音出家": "Guanyin Renunciation Day", "臘八節": "Laba Festival",
            "尾牙": "Weiya (year-end feast)", "送神": "Seeing off the Kitchen God", "除夕": "Lunar New Year's Eve", "初一": "1st of lunar month", "十五": "15th of lunar month"}
SFEST = {(1, 1): ("元旦", "New Year's Day"), (2, 28): ("和平紀念日", "Peace Memorial Day"), (4, 4): ("兒童節", "Children's Day"), (5, 1): ("勞動節", "Labor Day"),
         (10, 10): ("國慶日", "National Day (Taiwan)"), (12, 25): ("聖誕節", "Christmas")}

def day_info(dt, prev_jq_next):
    d = sxtwl.fromSolar(dt.year, dt.month, dt.day)
    lm, ld, leap = d.getLunarMonth(), d.getLunarDay(), d.isLunarLeap()
    yg, mg, dg = d.getYearGZ(), d.getMonthGZ(), d.getDayGZ()
    mz, dz, dtg = mg.dz, dg.dz, dg.tg
    jc = (dz - mz) % 12
    shen = (dz - QL_START[mz]) % 12
    hstart = QL_START[dz]
    goodh = [h for h in range(12) if ((h - hstart) % 12) in HUANGDAO]
    jcn = JIANCHU[jc]
    yi = list(YI[jcn]); ji = list(JI[jcn])
    note = []
    if shen in HUANGDAO:
        note.append("黃道吉日")
    else:
        moved = [x for x in yi if x in BIG]
        yi = [x for x in yi if x not in BIG]
        ji += [x for x in moved if x not in ji]
        note.append("黑道日")
    if jcn == "破":
        note.append("月破")
    if prev_jq_next in (3, 9, 15, 21):   # 隔天是立春／立夏／立秋／立冬 → 四絕日
        yi = [x for x in yi if x in ("祭祀", "沐浴", "掃舍", "求醫")]; ji = ["諸事不宜"] + [x for x in ji if x != "諸事不宜"]; note.append("四絕日")
    if prev_jq_next in (6, 12, 18, 0):   # 隔天是春分／夏至／秋分／冬至 → 四離日
        yi = [x for x in yi if x in ("祭祀", "沐浴", "掃舍", "求醫")]; ji = ["諸事不宜"] + [x for x in ji if x != "諸事不宜"]; note.append("四離日")
    if not yi: yi = ["祭祀"]
    fest = []
    if not leap and (lm, ld) in LFEST: fest.append(LFEST[(lm, ld)])
    if (dt.month, dt.day) in SFEST: fest.append(SFEST[(dt.month, dt.day)][0])
    jq = d.getJieQi() if d.hasJieQi() else -1
    if jq == 7: fest.append("清明節")
    # 除夕：隔天是春節
    nd = sxtwl.fromSolar(*(dt + datetime.timedelta(days=1)).timetuple()[:3])
    if nd.getLunarMonth() == 1 and nd.getLunarDay() == 1 and not nd.isLunarLeap(): fest.append("除夕")
    return {
        "d": dt.strftime("%m-%d"),
        "lm": -lm if leap else lm, "ld": ld,
        "ln": ("閏" if leap else "") + LMONTH[lm - 1] + LDAY[ld - 1],
        "gz": [GAN[yg.tg] + ZHI[yg.dz], GAN[mg.tg] + ZHI[mg.dz], GAN[dtg] + ZHI[dz]],
        "jq": JQ[jq] if jq >= 0 else "",
        "jc": jcn, "shen": SHEN[shen], "hd": 1 if shen in HUANGDAO else 0,
        "yi": yi, "ji": ji, "note": note,
        "chong": ANIMAL[(dz + 6) % 12], "chong_i": (dz + 6) % 12, "sha": SHA[dz],
        "hours": goodh,
        "xi": XI[dtg], "cai": CAI[dtg], "fu": FU[dtg],
        "fest": fest,
    }

def build_year(y):
    days = []
    dt = datetime.date(y, 1, 1)
    while dt.year == y:
        nx = sxtwl.fromSolar(*(dt + datetime.timedelta(days=1)).timetuple()[:3])
        nj = nx.getJieQi() if nx.hasJieQi() else -1
        days.append(day_info(dt, nj))
        dt += datetime.timedelta(days=1)
    # 生肖年（以農曆正月初一為界的「歲次」）：取年中這天的農曆年干支
    mid = sxtwl.fromSolar(y, 7, 1)
    ygz = mid.getYearGZ()
    return {"year": y, "suici": GAN[ygz.tg] + ZHI[ygz.dz], "animal": ANIMAL[ygz.dz], "animal_en": ANIMAL_EN[ygz.dz], "days": days}

def main():
    os.makedirs(OUT, exist_ok=True)
    files = []
    for y in YEARS:
        body = build_year(y)
        raw = json.dumps(body, ensure_ascii=False, separators=(",", ":"))
        open(os.path.join(OUT, f"{y}.json"), "w", encoding="utf-8").write(raw)
        files.append({"year": y, "file": f"{y}.json", "sha": hashlib.sha1(raw.encode()).hexdigest()[:12], "bytes": len(raw.encode())})
    idx = {
        "v": 1,
        "rules": "建除十二神＋黃道黑道＋月破＋四離四絕；吉時＝黃道時；沖煞依日支；喜神財神福神依日干（tools/almanac_build.py）",
        "years": files,
        "hours": [ZHI[i] + "時" for i in range(12)],
        "hours_range": ["23-01", "01-03", "03-05", "05-07", "07-09", "09-11", "11-13", "13-15", "15-17", "17-19", "19-21", "21-23"],
        "animal": list(ANIMAL), "animal_en": ANIMAL_EN,
        "terms_en": TERMS_EN, "jieqi_en": dict(zip(JQ, JQ_EN)), "jianchu_en": dict(zip(JIANCHU, JIANCHU_EN)), "shen_en": dict(zip(SHEN, SHEN_EN)),
        "fest_en": {**LFEST_EN, **{v[0]: v[1] for v in SFEST.values()}, "清明節": "Tomb Sweeping Day"},
        "dir_en": DIRS,
        "note_en": {"黃道吉日": "Auspicious (Yellow Path) day", "黑道日": "Black Path day", "月破": "Month Breaker day", "四絕日": "Four Extinction day", "四離日": "Four Separation day"},
        "events": {"入宅": ["入宅", "移徙"], "嫁娶": ["嫁娶"], "開市": ["開市"], "動土": ["動土"], "安床": ["安床"], "出行": ["出行"], "交易": ["交易", "納財"]},
        "license": "依傳統規則推算，僅供參考；自由數位科技",
    }
    open(os.path.join(OUT, "index.json"), "w", encoding="utf-8").write(json.dumps(idx, ensure_ascii=False, indent=1))
    print("ok", [f["year"] for f in files], sum(f["bytes"] for f in files))

if __name__ == "__main__":
    main()
