#!/usr/bin/env python3
"""好日子農民曆 GoodDay Almanac：用傳統規則推算每日宜忌、沖煞、吉時，輸出 almanac/{年}.json（Android／iOS 共用，兩邊不另外推算）
曆法（農曆、節氣、干支）用 sxtwl（壽星天文曆）。規則：
  建除十二神：日支 − 月建（節氣月）
  黃道黑道十二神：依月支決定青龍起點；時辰吉凶依日支決定青龍起點（黃道時＝吉時）
  宜忌：依建除十二神的傳統宜忌，再依黃道／黑道、月破、四離四絕調整
  沖煞：日支相沖生肖、煞方（申子辰煞南、寅午戌煞北、亥卯未煞西、巳酉丑煞東）
  喜神、財神、福神：依日干
  神煞（2026-12-08 起，依《協紀辨方書》常用吉神凶煞，以節氣月推算）：
    吉神：天德、天德合、月德、月德合、天赦、天恩、月恩、母倉、四相、時德、天喜、天醫、生氣、驛馬、三合、六合
    凶煞：月厭、天罡、河魁、受死、往亡、歸忌、天賊、月刑、劫煞、災煞、月煞、四廢、楊公忌、月忌
    套用順序：建除基本宜忌 → 黃道／黑道 → 吉神（加宜；天德月德天赦可化解黑道與輕煞）→ 凶煞（移到忌）→ 大凶日（諸事不宜）
規則只寫在這裡；要改規則就改這支程式並重跑，兩平台同時更新。
資料格式只「加欄位」不改舊欄位，舊版 App 照常可用（看不懂的新欄位會略過）。
英文：index.json 的 terms_en、note_en、jishen_en、xiongsha_en 等詞彙表；新版 App 一律從這裡讀英文。
"""
import json, os, sys, datetime, hashlib
import sxtwl

OUT = "almanac"
YEARS = range(1901, 2101)   # 2026-12-08 董事長：算到 2100 年；2026-12-09 董事長：往前補到 1901 年（App 年月選單 1901～2100）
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
# 國曆節日從哪一年開始才有（補 1901～2024 年時，避免早年出現還沒訂定的節日）
SFEST_FROM = {(2, 28): 1997, (4, 4): 1931, (5, 1): 1890, (10, 10): 1912}

# ---------------------------------------------------------------------------------
# 神煞（以節氣月：mi＝0 為正月寅月、1 為二月卯月 … 11 為十二月丑月）
# 天干 0..9＝甲..癸，地支 0..11＝子..亥
# ---------------------------------------------------------------------------------
def _g(c): return ("G", GAN.index(c))
def _z(c): return ("Z", ZHI.index(c))
TIANDE    = [_g("丁"), _z("申"), _g("壬"), _g("辛"), _z("亥"), _g("甲"), _g("癸"), _z("寅"), _g("丙"), _g("乙"), _z("巳"), _g("庚")]
TIANDE_HE = [_g("壬"), _z("巳"), _g("丁"), _g("丙"), _z("寅"), _g("己"), _g("戊"), _z("亥"), _g("辛"), _g("庚"), _z("申"), _g("乙")]
YUEDE     = {2: "丙", 6: "丙", 10: "丙", 8: "壬", 0: "壬", 4: "壬", 11: "甲", 3: "甲", 7: "甲", 5: "庚", 9: "庚", 1: "庚"}   # 依月支三合局
YUEDE_HE  = {2: "辛", 6: "辛", 10: "辛", 8: "丁", 0: "丁", 4: "丁", 11: "己", 3: "己", 7: "己", 5: "乙", 9: "乙", 1: "乙"}
YUEEN     = "丙丁庚己戊辛壬癸庚乙甲辛"                         # 月恩（日干）
TIANXI    = "戌亥子丑寅卯辰巳午未申酉"                         # 天喜（日支）
TIANYI    = "丑寅卯辰巳午未申酉戌亥子"                         # 天醫
SHENGQI   = "子丑寅卯辰巳午未申酉戌亥"                         # 生氣
YUEYAN    = "戌酉申未午巳辰卯寅丑子亥"                         # 月厭
TIANGANG  = "巳子未寅酉辰亥午丑申卯戌"                         # 天罡
HEKUI     = "亥午丑申卯戌巳子未寅酉辰"                         # 河魁
SHOUSI    = "戌辰亥巳子午丑未寅申卯酉"                         # 受死
WANGWANG  = "寅巳申亥卯午酉子辰未戌丑"                         # 往亡
TIANZEI   = "辰酉寅未子巳戌卯申丑午亥"                         # 天賊
YUEXING   = "巳子辰申午丑寅酉未亥卯戌"                         # 月刑
YIMA      = {2: "申", 6: "申", 10: "申", 8: "寅", 0: "寅", 4: "寅", 5: "亥", 9: "亥", 1: "亥", 11: "巳", 3: "巳", 7: "巳"}
SANSHA    = {2: "亥子丑", 6: "亥子丑", 10: "亥子丑", 8: "巳午未", 0: "巳午未", 4: "巳午未",
             11: "申酉戌", 3: "申酉戌", 7: "申酉戌", 5: "寅卯辰", 9: "寅卯辰", 1: "寅卯辰"}            # 劫煞、災煞、月煞
SANHE     = {0: {4, 8}, 4: {0, 8}, 8: {0, 4}, 2: {6, 10}, 6: {2, 10}, 10: {2, 6},
             5: {9, 1}, 9: {5, 1}, 1: {5, 9}, 11: {3, 7}, 3: {11, 7}, 7: {11, 3}}
LIUHE     = {0: 1, 1: 0, 2: 11, 11: 2, 3: 10, 10: 3, 4: 9, 9: 4, 5: 8, 8: 5, 6: 7, 7: 6}
TIANEN    = {"甲子", "乙丑", "丙寅", "丁卯", "戊辰", "己卯", "庚辰", "辛巳", "壬午", "癸未", "己酉", "庚戌", "辛亥", "壬子", "癸丑"}
SEASON    = lambda mi: mi // 3                                   # 0 春 1 夏 2 秋 3 冬（寅卯辰／巳午未／申酉戌／亥子丑）
TIANSHE   = ["戊寅", "甲午", "戊申", "甲子"]
SIFEI     = [{"庚申", "辛酉"}, {"壬子", "癸亥"}, {"甲寅", "乙卯"}, {"丙午", "丁巳"}]
MUCANG    = ["亥子", "寅卯", "辰戌丑未", "申酉"]
SIXIANG   = ["丙丁", "戊己", "壬癸", "甲乙"]
SHIDE     = "午辰子寅"
GUIJI     = {2: "丑", 5: "丑", 8: "丑", 11: "丑", 0: "寅", 3: "寅", 6: "寅", 9: "寅", 1: "子", 4: "子", 7: "子", 10: "子"}   # 依月支孟仲季
YANGGONG  = {(1, 13), (2, 11), (3, 9), (4, 7), (5, 5), (6, 3), (7, 1), (7, 29), (8, 27), (9, 25), (10, 23), (11, 21), (12, 19)}
JISHEN_EN = {"天德": "Heavenly Virtue", "天德合": "Heavenly Virtue Union", "月德": "Monthly Virtue", "月德合": "Monthly Virtue Union",
             "天赦": "Heavenly Pardon", "天恩": "Heavenly Grace", "月恩": "Monthly Grace", "母倉": "Mother Granary", "四相": "Four Ministers",
             "時德": "Seasonal Virtue", "天喜": "Heavenly Joy", "天醫": "Heavenly Doctor", "生氣": "Vital Energy", "驛馬": "Post Horse",
             "三合": "Triple Harmony", "六合": "Six Harmony"}
XIONGSHA_EN = {"月破": "Month Breaker", "月厭": "Monthly Repression", "天罡": "Heavenly Gang", "河魁": "River Chief", "受死": "Receiving Death",
               "往亡": "Going to Ruin", "歸忌": "Return Taboo", "天賊": "Heavenly Thief", "月刑": "Monthly Punishment", "劫煞": "Robbery Sha",
               "災煞": "Disaster Sha", "月煞": "Monthly Sha", "四廢": "Four Wastes", "楊公忌": "Yang Gong Taboo", "月忌": "Monthly Taboo",
               "四離": "Four Separation", "四絕": "Four Extinction"}
NOTE_EN_MORE = {"受死日": "Receiving Death day", "四廢日": "Four Wastes day", "楊公忌日": "Yang Gong Taboo day", "天赦日": "Heavenly Pardon day",
                "往亡日": "Going to Ruin day", "月忌日": "Monthly Taboo day"}

def _hit(rule, tg, dz):
    k, v = rule
    return (tg == v) if k == "G" else (dz == v)

def shensha(mz, tg, dz, lm, ld, leap):
    """回傳（吉神, 凶煞）；只看日干支與節氣月、農曆日（楊公忌、月忌）"""
    mi = (mz - 2) % 12
    sea = SEASON(mi)
    gz = GAN[tg] + ZHI[dz]
    js, xs = [], []
    if _hit(TIANDE[mi], tg, dz): js.append("天德")
    if _hit(TIANDE_HE[mi], tg, dz): js.append("天德合")
    if GAN[tg] == YUEDE[mz]: js.append("月德")
    if GAN[tg] == YUEDE_HE[mz]: js.append("月德合")
    if gz == TIANSHE[sea]: js.append("天赦")
    if gz in TIANEN: js.append("天恩")
    if GAN[tg] == YUEEN[mi]: js.append("月恩")
    if ZHI[dz] in MUCANG[sea]: js.append("母倉")
    if GAN[tg] in SIXIANG[sea]: js.append("四相")
    if ZHI[dz] == SHIDE[sea]: js.append("時德")
    if ZHI[dz] == TIANXI[mi]: js.append("天喜")
    if ZHI[dz] == TIANYI[mi]: js.append("天醫")
    if ZHI[dz] == SHENGQI[mi]: js.append("生氣")
    if ZHI[dz] == YIMA[mz]: js.append("驛馬")
    if dz in SANHE[mz]: js.append("三合")
    if LIUHE[mz] == dz: js.append("六合")
    if (dz - mz) % 12 == 6: xs.append("月破")
    if ZHI[dz] == YUEYAN[mi]: xs.append("月厭")
    if ZHI[dz] == TIANGANG[mi]: xs.append("天罡")
    if ZHI[dz] == HEKUI[mi]: xs.append("河魁")
    if ZHI[dz] == SHOUSI[mi]: xs.append("受死")
    if ZHI[dz] == WANGWANG[mi]: xs.append("往亡")
    if ZHI[dz] == GUIJI[mz]: xs.append("歸忌")
    if ZHI[dz] == TIANZEI[mi]: xs.append("天賊")
    if ZHI[dz] == YUEXING[mi]: xs.append("月刑")
    jie, zai, yue = SANSHA[mz]
    if ZHI[dz] == jie: xs.append("劫煞")
    if ZHI[dz] == zai: xs.append("災煞")
    if ZHI[dz] == yue: xs.append("月煞")
    if gz in SIFEI[sea]: xs.append("四廢")
    if not leap and (lm, ld) in YANGGONG: xs.append("楊公忌")
    if ld in (5, 14, 23): xs.append("月忌")
    return js, xs

def _add(lst, items):
    for x in items:
        if x not in lst: lst.append(x)

def _move(yi, ji, items):
    """把這些事項從宜移到忌"""
    for x in items:
        if x in yi: yi.remove(x)
        if x not in ji: ji.append(x)

DEXIN = {"天德", "天德合", "月德", "月德合", "天赦"}   # 德神：可化解黑道與輕煞
SAFE_ON_BAD_DAY = ("祭祀", "沐浴", "掃舍", "求醫")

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
    js, xs = shensha(mz, dtg, dz, lm, ld, leap)
    de = bool(DEXIN & set(js))
    if shen in HUANGDAO:
        note.append("黃道吉日")
    else:
        note.append("黑道日")
        if not de:   # 黑道日大事改忌；有天德、月德、天赦化解就不改
            _move(yi, ji, [x for x in yi if x in BIG])
    # 吉神：加宜
    if "天赦" in js: _add(yi, ["祭祀", "祈福", "解除", "求醫"]); note.append("天赦日")
    if {"天德", "天德合", "月德", "月德合"} & set(js): _add(yi, ["祭祀", "祈福"])
    if "天恩" in js: _add(yi, ["祭祀", "祈福", "上任", "會友"])
    if "月恩" in js: _add(yi, ["祈福", "上任"])
    if "母倉" in js: _add(yi, ["納財", "栽種"])
    if "天喜" in js and shen in HUANGDAO: _add(yi, ["嫁娶", "訂盟", "納采"])
    if "天醫" in js: _add(yi, ["求醫"])
    if "驛馬" in js: _add(yi, ["出行"])
    if ("三合" in js or "六合" in js) and shen in HUANGDAO: _add(yi, ["交易", "立券", "訂盟"])
    if "生氣" in js: _add(yi, ["栽種"])
    # 凶煞：移到忌（德神可化解月厭、天罡、河魁、月刑）
    if not de:
        if "月厭" in xs: _move(yi, ji, ["嫁娶", "移徙", "入宅", "遠行", "出行"])
        if "天罡" in xs or "河魁" in xs: _move(yi, ji, [x for x in yi if x in BIG])
        if "月刑" in xs: _move(yi, ji, ["嫁娶", "動土", "修造"])
    if "往亡" in xs: _move(yi, ji, ["出行", "遠行", "嫁娶", "入宅", "移徙", "上任"]); note.append("往亡日")
    if "歸忌" in xs: _move(yi, ji, ["移徙", "入宅", "遠行", "出行"])
    if "天賊" in xs: _move(yi, ji, ["出行", "遠行", "開倉", "修造", "動土"])
    if {"劫煞", "災煞", "月煞"} & set(xs): _move(yi, ji, ["動土", "破土", "修造"])
    if "月煞" in xs: _move(yi, ji, ["嫁娶"])
    if "月忌" in xs: _move(yi, ji, ["出行", "遠行", "行船"]); note.append("月忌日")
    if jcn == "破":
        note.append("月破")
    big_bad = []
    if "受死" in xs: big_bad.append("受死日")
    if "四廢" in xs: big_bad.append("四廢日")
    if "楊公忌" in xs: big_bad.append("楊公忌日")
    if prev_jq_next in (3, 9, 15, 21):   # 隔天是立春／立夏／立秋／立冬 → 四絕日
        big_bad.append("四絕日"); xs.append("四絕")
    if prev_jq_next in (6, 12, 18, 0):   # 隔天是春分／夏至／秋分／冬至 → 四離日
        big_bad.append("四離日"); xs.append("四離")
    if big_bad:   # 大凶日：只留祭祀類，其餘諸事不宜（舊版 App 會依「諸事不宜」自動避開）
        yi = [x for x in yi if x in SAFE_ON_BAD_DAY]
        ji = ["諸事不宜"] + [x for x in ji if x != "諸事不宜"]
        note += big_bad
    yi = [x for x in yi if x not in ji]
    if not yi: yi = ["祭祀"]
    fest = []
    if not leap and (lm, ld) in LFEST: fest.append(LFEST[(lm, ld)])
    if (dt.month, dt.day) in SFEST and dt.year >= SFEST_FROM.get((dt.month, dt.day), 0): fest.append(SFEST[(dt.month, dt.day)][0])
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
        "js": js, "xs": xs,          # 2026-12-08 新增：吉神、凶煞（舊版 App 會略過）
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
        "v": 2,
        "rules": "建除十二神＋黃道黑道＋協紀辨方書常用吉神凶煞（天德月德天赦天恩…受死往亡四廢楊公忌…）＋月破四離四絕；吉時＝黃道時；沖煞依日支；喜神財神福神依日干（tools/almanac_build.py）",
        "years": files,
        "hours": [ZHI[i] + "時" for i in range(12)],
        "hours_range": ["23-01", "01-03", "03-05", "05-07", "07-09", "09-11", "11-13", "13-15", "15-17", "17-19", "19-21", "21-23"],
        "animal": list(ANIMAL), "animal_en": ANIMAL_EN,
        "terms_en": TERMS_EN, "jieqi_en": dict(zip(JQ, JQ_EN)), "jianchu_en": dict(zip(JIANCHU, JIANCHU_EN)), "shen_en": dict(zip(SHEN, SHEN_EN)),
        "fest_en": {**LFEST_EN, **{v[0]: v[1] for v in SFEST.values()}, "清明節": "Tomb Sweeping Day"},
        "dir_en": DIRS,
        "note_en": {"黃道吉日": "Auspicious (Yellow Path) day", "黑道日": "Black Path day", "月破": "Month Breaker day", "四絕日": "Four Extinction day", "四離日": "Four Separation day", **NOTE_EN_MORE},
        "jishen_en": JISHEN_EN, "xiongsha_en": XIONGSHA_EN,
        "big_bad": ["月破", "四離日", "四絕日", "受死日", "四廢日", "楊公忌日"],   # 新版 App：note 有這些 → 擇日一律避開
        "events": {"入宅": ["入宅", "移徙"], "嫁娶": ["嫁娶"], "開市": ["開市"], "動土": ["動土"], "安床": ["安床"], "出行": ["出行"], "交易": ["交易", "納財"]},
        "license": "依傳統規則推算，僅供參考；自由數位科技",
    }
    open(os.path.join(OUT, "index.json"), "w", encoding="utf-8").write(json.dumps(idx, ensure_ascii=False, indent=1))
    print("ok", [f["year"] for f in files], sum(f["bytes"] for f in files))

if __name__ == "__main__":
    main()
