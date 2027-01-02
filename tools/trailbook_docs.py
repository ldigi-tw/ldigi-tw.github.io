#!/usr/bin/env python3
"""山徑通 使用說明書＋簡報產生器（中／英）。

改內容只改這個檔，然後執行：
    python3 tools/trailbook_docs.py
會產生 trailbook/manual.html、manual-en.html、slides.html、slides-en.html。
App（設定 → 版本介紹）直接開這四個網址，所以改完推到 main，App 不用改版。
求生章的內容只有一份：trail/survival.json（App 的求生卡用同一份），要改就改那個檔。
圖片放 trailbook/img/：*.jpg 是 App 實機畫面；新功能的「示意圖」用 HTML 畫在頁面裡（之後有實機截圖再換）。
"""
import html
import json
import os

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "trailbook")
UPDATED = "2027-01-02"   # 不寫版本號，版本只看狀態總表
with open(os.path.join(ROOT, "..", "trail", "survival.json"), encoding="utf-8") as _f:
    SURV = json.load(_f)

GREEN = "#1f6f3f"


def t(lang, zh, en):
    return zh if lang == "zh" else en


# ---------------------------------------------------------------- 示意圖（新功能還沒有實機截圖）
def phone(inner, cls=""):
    return f'<div class="phone mock {cls}"><div class="notch"></div><div class="screen">{inner}</div></div>'


def mock_search(L):
    rows = [("⛰️", t(L, "玉山主峰", "Yushan Main Peak"), "3952 m", t(L, "百岳 #1", "Top 100 #1"), "#e67e22"),
            ("⛰️", t(L, "玉山北峰", "Yushan North Peak"), "3858 m", t(L, "百岳 #4", "Top 100 #4"), "#e67e22"),
            ("🏠", t(L, "排雲山莊", "Paiyun Lodge"), "3402 m", t(L, "山屋", "Hut"), "#2c7be5"),
            ("🚩", t(L, "塔塔加登山口", "Tataka Trailhead"), "2610 m", t(L, "登山口", "Trailhead"), "#27ae60"),
            ("💧", t(L, "白木林水源", "Baimu Forest Water"), "3100 m", t(L, "水源", "Water"), "#16a085")]
    body = "".join(f'<div class="row"><span class="ico">{i}</span><div><b>{n}</b><small>{e}・<em style="color:{c}">{k}</em></small></div><span class="go">›</span></div>' for i, n, e, k, c in rows)
    chips = "".join(f'<span class="chip{" on" if j == 0 else ""}">{x}</span>' for j, x in enumerate(
        [t(L, "全部", "All"), t(L, "百岳", "Top 100"), t(L, "小百岳", "Little 100"), t(L, "山屋", "Huts"), t(L, "水源", "Water")]))
    return phone(f'<div class="bar">{t(L, "搜尋地點", "Search places")}</div><div class="search">🔍 {t(L, "玉山", "Yushan")}</div><div class="chips">{chips}</div>{body}'
                 f'<div class="hint">{t(L, "也可以輸入座標：24.123, 121.456 或 TWD97 X Y", "Coordinates work too: 24.123, 121.456 or TWD97 X Y")}</div>')


def mock_planner(L):
    svg = ('<svg viewBox="0 0 300 260" class="map"><rect width="300" height="260" fill="#dfe9d6"/>'
           '<path d="M10 220 C60 200 70 150 110 140 S170 90 200 70 S260 40 290 20" stroke="#b9a37a" stroke-width="3" fill="none" stroke-dasharray="6 4"/>'
           '<path d="M30 230 C60 205 80 160 110 140 S160 100 200 70 L240 50" stroke="#7b3fe4" stroke-width="5" fill="none" stroke-linecap="round"/>'
           '<circle cx="30" cy="230" r="9" fill="#27ae60"/><text x="30" y="234" font-size="10" text-anchor="middle" fill="#fff">S</text>'
           '<circle cx="110" cy="140" r="9" fill="#f39c12"/><text x="110" y="144" font-size="10" text-anchor="middle" fill="#fff">1</text>'
           '<circle cx="200" cy="70" r="9" fill="#2c7be5"/><text x="200" y="74" font-size="9" text-anchor="middle" fill="#fff">🌙</text>'
           '<circle cx="240" cy="50" r="9" fill="#c0392b"/><text x="240" y="54" font-size="10" text-anchor="middle" fill="#fff">E</text></svg>')
    stops = [(t(L, "起點", "Start"), t(L, "思源埡口", "Siyuan Pass"), ""),
             (t(L, "第 1 站", "Stop 1"), t(L, "多加屯山", "Mt. Duojiatun"), ""),
             (t(L, "過夜", "Overnight"), t(L, "南湖山莊", "Nanhu Lodge"), t(L, "第 1 天 12.4 km", "Day 1 12.4 km")),
             (t(L, "終點", "End"), t(L, "南湖大山", "Mt. Nanhu"), t(L, "第 2 天 3.1 km", "Day 2 3.1 km"))]
    rows = "".join(f'<div class="row"><span class="tag">{a}</span><div><b>{b}</b><small>{c}</small></div></div>' for a, b, c in stops)
    btns = f'<div class="btns"><span>{t(L, "貼齊步道", "Snap to trail")} ✓</span><span>{t(L, "原路返回", "Out & back")}</span><span>{t(L, "復原", "Undo")}</span></div>'
    return phone(f'<div class="bar">{t(L, "路線規劃", "Route planner")}</div>{svg}{btns}{rows}')


def mock_collection(L):
    ring = ('<svg viewBox="0 0 100 100" class="ring"><circle cx="50" cy="50" r="42" stroke="#fde3c8" stroke-width="10" fill="none"/>'
            '<circle cx="50" cy="50" r="42" stroke="#e67e22" stroke-width="10" fill="none" stroke-dasharray="264" stroke-dashoffset="198" transform="rotate(-90 50 50)" stroke-linecap="round"/>'
            '<text x="50" y="52" font-size="24" font-weight="800" text-anchor="middle">25</text><text x="50" y="68" font-size="10" text-anchor="middle" fill="#888">/ 100</text></svg>')
    peaks = [(1, t(L, "玉山主峰", "Yushan Main Peak"), True, "2026/10/12", True), (2, t(L, "雪山主峰", "Snow Mountain Main Peak"), True, "2026/08/03", False),
             (3, t(L, "玉山東峰", "Yushan East Peak"), False, "3869 m", False), (4, t(L, "玉山北峰", "Yushan North Peak"), True, "2026/10/12", False)]
    rows = "".join(
        f'<div class="row"><span class="badge{" done" if d else ""}">{"✓" if d else n}</span><div><b>{nm}</b><small style="color:{"#e67e22" if d else "#888"}">'
        f'{(t(L, "登頂 ", "Summited ") + s) if d else s}</small></div>{"<span class=thumb></span>" if ph else ""}</div>' for n, nm, d, s, ph in peaks)
    return phone(f'<div class="bar">{t(L, "百岳收集", "Peak collection")} <span class="trophy">🏆</span></div>'
                 f'<div class="seg"><span class="on">{t(L, "台灣百岳", "Taiwan Top 100")}</span><span>{t(L, "台灣小百岳", "Little 100")}</span></div>'
                 f'<div class="head">{ring}<div><b>{t(L, "我的百岳", "My Top 100")}</b><small>{t(L, "還差 75 座，下一座：玉山東峰", "75 to go. Next: Yushan East Peak")}</small><span class="share">{t(L, "分享成就", "Share")}</span></div></div>{rows}')


def mock_photo(L):
    return phone(f'<div class="photo"><div class="sky"></div><div class="mtn"></div><div class="close">✕</div>'
                 f'<div class="sharebtn">{t(L, "分享登頂卡", "Share card")}</div><div class="pinch">🤏 {t(L, "雙指縮放・點兩下放大", "Pinch to zoom · double-tap")}</div>'
                 f'<div class="card"><small>{t(L, "百岳 #1", "Top 100 #1")}</small><b>{t(L, "玉山主峰", "Yushan Main Peak")}</b><span>3952 m・2026/10/12</span></div></div>', "dark")


def mock_board(L):
    rows = [("1", "SummitFox", t(L, "86 座", "86 peaks")), ("2", "雲海獵人", t(L, "79 座", "79 peaks")), ("3", "TrailRunnerTW", t(L, "71 座", "71 peaks")),
            ("…", "", ""), ("214", t(L, "你", "You"), t(L, "25 座", "25 peaks"))]
    body = "".join(f'<div class="row{" me" if r[0] == "214" else ""}"><span class="rank">{r[0]}</span><div><b>{r[1]}</b></div><span class="score">{r[2]}</span></div>' for r in rows)
    tabs = "".join(f'<span class="chip{" on" if i == 0 else ""}">{x}</span>' for i, x in enumerate(
        [t(L, "百岳完登數", "Top 100"), t(L, "小百岳", "Little 100"), t(L, "累積爬升", "Ascent"), t(L, "累積里程", "Distance"), t(L, "最快完登", "Fastest")]))
    return phone(f'<div class="bar">Game Center</div><div class="chips">{tabs}</div>{body}'
                 f'<div class="hint">{t(L, "只採計記錄中 GPS 自動登頂的山，手動補登不算", "Only GPS-verified summits count; manual entries don’t")}</div>')


MOCKS = {"search": mock_search, "planner": mock_planner, "collection": mock_collection, "photo": mock_photo, "board": mock_board}


def figure(L, key, cap):
    if key in MOCKS:
        return f'<figure>{MOCKS[key](L)}<figcaption>{cap}<span class="mocknote">{t(L, "（示意圖）", " (illustration)")}</span></figcaption></figure>'
    return f'<figure><div class="phone"><img src="img/{key}.jpg" alt="{html.escape(cap)}" loading="lazy"></div><figcaption>{cap}</figcaption></figure>'


# ---------------------------------------------------------------- 說明書內容
# 每章：(id, 圖示, 中標題, 英標題, 圖, 中圖說, 英圖說, [段落], [步驟], [小提醒])；段落／步驟／提醒都是 (中, 英)
CH = [
    ("start", "🚀", "快速開始", "Quick start", "recording", "地圖頁：開始記錄後的畫面", "Map tab while recording",
     [("山徑通是給台灣登山者的記錄與安全 App：離線地圖、登山記錄、循跡返回、偏離提醒、留守人通報、求救頁、百岳收集，全部在一支手機裡完成，不需要註冊帳號。",
       "Trailbook is a hiking log and safety app made for Taiwan’s mountains: offline maps, GPS recording, backtrack, off-route alerts, a trip plan for your emergency contacts, an SOS screen and a Top 100 peak collection — all on your phone, no account needed."),
      ("下方四個分頁：<b>地圖</b>（記錄與導航）、<b>路線</b>（匯入或規劃路線）、<b>紀錄</b>（每一趟的成績與統計）、<b>設定</b>。",
       "Four tabs at the bottom: <b>Map</b> (record and navigate), <b>Routes</b> (import or plan), <b>Trips</b> (results and stats) and <b>Settings</b>.")],
     [("第一次打開時允許「定位」，並開啟「精確位置」。iPhone 選「使用 App 期間」；Android 選「使用應用程式時」，記錄中通知列會一直顯示「記錄中」，關螢幕也會繼續記。", "Allow Location the first time, with Precise on. iPhone: While Using the App. Android: While using the app; a ‘recording’ notification stays visible and the track continues with the screen off."),
      ("出發前在 Wi-Fi 下把要去的山區下載成離線地圖（第 4 章）。", "Before you go, download offline maps for the area on Wi-Fi (chapter 4)."),
      ("（可選）在「路線」匯入 GPX，或用「規劃路線」（Pro）畫一條，記錄時就能循線走、偏離會提醒。", "(Optional) Import a GPX, or plan a route (Pro), in Routes so you’re warned if you stray."),
      ("在登山口按地圖頁下方的綠色「開始記錄」，會先跑一次「出發前安全檢查」，確認完就開始。", "At the trailhead tap the green Start button; a quick pre-trip safety check runs first."),
      ("下山後按「結束」→「結束並儲存」，這一趟就會出現在「紀錄」。", "When you’re done tap End → End & save; the trip appears under Trips.")],
     [("沒有路線也可以直接開始記錄。", "You can record without a route."),
      ("App 被系統關掉或閃退時，下次打開會問你要不要「接續記錄」，軌跡不會不見。", "If the app is closed mid-hike, you’ll be offered to resume the recording next time.")]),

    ("record", "⏺️", "登山記錄", "Recording a hike", "recording", "記錄資訊框：時間、距離、爬升、海拔、預計走完、最晚折返、電量", "Live panel: time, distance, ascent, altitude, ETA, turnaround time, battery",
     [("記錄中的資訊框會即時顯示：<b>時間、距離、爬升、海拔</b>（有氣壓計的手機會用氣壓計＋GPS，並顯示誤差）、<b>還要爬</b>多少、<b>預計走完</b>時間、<b>最晚折返</b>時間（依日落並預留 1 小時緩衝）、<b>電量</b>與估計還能記錄幾小時。",
       "The live panel shows <b>time, distance, ascent and altitude</b> (barometer + GPS on phones that have one, with an error range), how much is <b>left to climb</b>, your <b>ETA</b>, the <b>latest turnaround time</b> (sunset minus a 1-hour buffer) and <b>battery</b> with estimated hours left."),
      ("點資訊框上方的把手可以收成一行摘要，地圖看得更大；App 會記住你的選擇。",
       "Tap the handle to collapse the panel to one line for a bigger map; the app remembers your choice."),
      ("下方按鈕：<b>航點</b>（標記水源、岔路、三角點，可附照片＝Pro）、<b>循跡返回</b>、<b>暫停</b>、<b>結束</b>。",
       "Buttons: <b>Waypoint</b> (mark water, junctions, survey points; photos are Pro), <b>Backtrack</b>, <b>Pause</b>, <b>End</b>.")],
     [("「預計走完」會依你過去的步行速度自動調整；可在設定 → 記錄 →「我的步行速度」看或重設。", "ETA adapts to your own walking speed; see or reset it in Settings → Recording."),
      ("長時間行程可開「省電記錄模式」（設定 → 記錄），降低定位頻率。", "For long trips enable Power-saving recording in Settings → Recording.")],
     [("地圖左上角顯示座標（WGS84、TWD97、TWD67）、定位誤差與海拔；點一下切換精簡／完整，長按複製。", "Top-left shows coordinates (WGS84, TWD97, TWD67), accuracy and altitude; tap to switch, long-press to copy."),
      ("點地圖任一點會顯示直線距離與方位；在山區可以按「貼齊步道」改看沿步道要走多遠。如果只有一端在山區（例如你人在平地、點的是山上），會把山區那一段貼齊步道、平地那一段用直線，並分開顯示兩段距離；兩端附近都沒有步道資料時，「貼齊步道」會鎖住並說明原因。按 ✕ 清除。", "Tap anywhere on the map for straight-line distance and bearing; in the mountains tap ‘Snap to trail’ to see the distance along the trail. If only one end is in the mountains (you’re on flat land and tap a peak, say), the mountain part follows the trail and the flat part stays a straight line, with both distances shown; if neither end is near a trail the button is locked with an explanation. Tap ✕ to clear.")]),

    ("offroute", "⚠️", "偏離路線提醒與循跡返回", "Off-route alerts & backtrack", "offroute", "偏離時畫面上方出現橘色提示，告訴你往哪走、多遠回到原路", "An orange banner shows which way and how far to get back",
     [("記錄時如果有選路線，或按了「循跡返回」，App 會一直比對你和路線的距離。偏離超過設定距離並持續 20 秒，就會<b>通知＋震動＋語音</b>提醒；還沒回到路線每 60 秒再提醒一次，回到路線也會說「已回到路線」。",
       "When you follow a route or use Backtrack, the app keeps checking your distance from it. Stray beyond your setting for 20 seconds and you get a <b>notification, vibration and voice alert</b>, repeated every 60 seconds until you’re back — and it tells you when you are."),
      ("提醒距離在 <b>設定 → 偏離路線提醒</b> 選：10 公尺（敏感）、<b>20 公尺（建議，預設）</b>、30 公尺（寬鬆，適合密林）。GPS 訊號差時會自動放寬，避免誤報。",
       "Choose the distance in <b>Settings → Off-route alert</b>: 10 m (sensitive), <b>20 m (recommended, default)</b> or 30 m (relaxed, dense forest). It widens automatically when GPS is poor to avoid false alarms."),
      ("<b>原路折返</b>（例如南湖圈谷這種去回同一條路）也會正確判斷：App 知道你走到路線的哪一段，不會把回程誤判成偏離。",
       "<b>Out-and-back routes</b> are handled: the app knows which part of the route you’re on, so the return leg isn’t flagged as off-route.")],
     [("想沿原路下山：記錄中按「循跡返回」，App 會把你走過的軌跡當路線帶你回去。", "To go back the way you came, tap Backtrack while recording."),
      ("語音提醒可在設定 → 偏離路線提醒裡關閉；鎖螢幕也會說話。", "Voice alerts can be turned off in Settings; they also work with the screen locked.")],
     []),

    ("offline", "🗺️", "離線地圖與圖層", "Offline maps & layers", "offline", "下載離線地圖（舊版畫面，新版魯地圖是整個台灣一個檔）", "Downloading offline maps (older screenshot; Rudy Map is now one file for all of Taiwan)",
     [("山上常常沒有訊號，沒下載的地方地圖會是空白。出發前到 <b>設定 → 離線地圖</b>，或地圖頁的「圖層」下載。離線地圖<b>免費</b>。",
       "There’s often no signal in the mountains, and areas you haven’t downloaded will be blank. Before you go, download in <b>Settings → Offline maps</b> or Layers. Offline maps are <b>free</b>."),
      ("<b>魯地圖（建議）</b>：整個台灣是<b>一個檔案</b>，下載一次就全台都能離線看，不用一區一區抓。檔案約 330 MB：用行動網路下載會先問你；中途斷線可以從斷掉的地方接著下載；有新版時 App 會提醒你更新。登山步道、三角點、水源最完整。",
       "<b>Rudy Map (recommended)</b>: all of Taiwan is <b>one file</b> — download once and the whole island works offline. It’s about 330 MB: the app asks before using mobile data, an interrupted download resumes where it stopped, and you’re told when a newer map is out. It has the most complete trails, survey points and water."),
      ("<b>「魯地圖（線上）」只能有網路時看</b>，不能離線。要帶上山請下載離線檔。",
       "<b>Rudy Map (online) needs a connection.</b> For the mountains, download the offline file."),
      ("其他圖源：<b>國土測繪 等高線地圖</b>、<b>國土測繪 空照圖</b>（可下載目前畫面或路線沿線）、OpenTopoMap（只能線上）。手機內建的地圖：iPhone 是 Apple 地圖，Android 是 Google 地圖。",
       "Other sources: <b>NLSC topographic</b> and <b>NLSC aerial</b> (download the current view or along a route) and OpenTopoMap (online only). The built-in map is Apple Maps on iPhone and Google Maps on Android."),
      ("圖層頁可以選一個底圖，再疊加另一個圖層並調透明度，例如底圖用空照、疊上魯地圖步道。目前圖源連不上又沒下載時，App 會自動改用下一個。",
       "In Layers pick a base map and optionally overlay another with adjustable opacity — e.g. aerial base with Rudy Map trails on top. If a source is unreachable the app falls back to the next one."),
      ("地圖上會顯示<b>地圖出處</b>（魯地圖、OpenStreetMap），點一下可以打開來源網站。魯地圖由志工維護，請一起支持。",
       "The map shows its <b>credits</b> (Rudy Map, OpenStreetMap); tap to open the source. Rudy Map is maintained by volunteers.")],
     [("在 Wi-Fi 下打開「離線地圖」，下載魯地圖離線檔。", "On Wi-Fi open Offline maps and download the Rudy Map file."),
      ("需要空照或等高線時，再下載路線沿線的國土測繪圖。", "If you want aerial or topo maps too, download NLSC along your route."),
      ("開飛航模式，打開地圖放大看一次要去的山區，確認看得到。", "Turn on airplane mode, open the map and zoom in on your area to check it works.")],
     [("很早以前用 iPhone 版下載過魯地圖的人，請重新下載新的離線檔，舊的已經不能用。", "If you downloaded Rudy Map long ago on iPhone, download the new offline file — the old one no longer works."),
      ("App 提示「請更新 App」時，是魯地圖的檔案格式變了，更新 App 後就能用。", "If asked to update the app, Rudy Map’s file format has changed; updating fixes it.")]),

    ("weather", "⛅", "登山天氣", "Mountain weather", None, "", "",
     [("按地圖右側的<b>雲朵按鈕</b>，就能看地圖中心那個地點的天氣，<b>免費</b>。", "Tap the <b>cloud button</b> on the right of the map for the weather at the centre of the map. It’s <b>free</b>."),
      ("頁面分三段：<b>現在</b>（溫度、體感、天氣、降雨、風）、<b>未來 3 天每 3 小時</b>（可以左右滑）、<b>未來 7 天</b>。低於 0 度會用藍字，降雨機率高會用橘字，可能有午後雷雨時會標示 ⚠️。",
       "Three parts: <b>now</b> (temperature, feels-like, conditions, rain, wind), <b>the next 3 days in 3-hour steps</b> (swipe sideways) and <b>the next 7 days</b>. Below 0°C is blue, a high chance of rain is orange, and possible afternoon thunderstorms are marked ⚠️."),
      ("<b>看到「附近鄉鎮：○○（山下預報，山上會更冷）」</b>：表示附近沒有山區的預報點，顯示的是山下鄉鎮的預報。山上會更冷、風更大，要多準備保暖衣物。",
       "<b>If it says ‘nearby township (valley forecast, colder up high)’</b>, there is no mountain forecast point nearby and you’re seeing the township below. Expect it to be colder and windier up high, and pack accordingly."),
      ("資料來自<b>中央氣象署</b>，頁面最下面有發布時間，也有按鈕可以打開官方的山區預報。第 4 天以後氣象署不提供降雨機率，所以不會顯示。",
       "Data comes from Taiwan’s <b>Central Weather Administration</b>; the issue time and a link to the official mountain forecast are at the bottom. From day 4 the agency gives no chance of rain, so none is shown.")],
     [], [("<b>找不到雲朵按鈕？</b> 拿不到天氣資料時，按鈕不會出現。請確認有網路，等一下再看。", "<b>No cloud button?</b> It’s hidden when weather data isn’t available. Check your connection and try again later."),
          ("天氣需要網路。出發前先看好，山上可能打不開。", "Weather needs a connection. Check before you go.")]),
    ("routes", "🧭", "路線：匯入、規劃、貼齊步道", "Routes: import, plan, snap to trail", "planner", "路線規劃：依序點起點、停靠點、終點，自動沿步道計算", "Route planner: tap start, stops and end; the route follows real trails",
     [("在 <b>路線</b> 分頁可以「匯入 GPX 路線」（免費；iPhone 可以用檔案 App、AirDrop、LINE 傳來的 GPX，Android 按「匯入 GPX 路線」選檔案，或在檔案 App 直接點開 GPX），或「規劃新路線（貼齊步道）」。<b>規劃路線（自己畫路線）是 Pro 功能</b>，月訂、年訂前 7 天免費。",
       "In <b>Routes</b> you can import a GPX (free; on iPhone from Files, AirDrop or a chat app, on Android tap the GPX import button and pick the file, or open the GPX from your file app) or plan a new route that snaps to trails. <b>Route planning is a Pro feature</b> (7-day free trial on monthly and yearly plans)."),
      ("<b>規劃路線</b>：在地圖上依序點 起點 → 停靠點 → 終點，App 會沿著 OpenStreetMap 的真實步道自動算出路線（離步道超過 300 公尺的點改用直線）。可以搜尋地名加入停靠點、按「原路返回」自動補上回程、在山屋設「這裡過夜」把行程分成第 1 天、第 2 天……，按「復原」撤銷上一步。",
       "<b>Plan a route</b>: tap start → stops → end and the app routes along real OpenStreetMap trails (points over 300 m from a trail are joined straight). Add stops by search, tap ‘Out & back’ to add the return leg, mark a hut as an overnight stop to split the trip into Day 1, Day 2…, and Undo the last step."),
      ("存好的路線會顯示距離、累積爬升、最高點與依你速度估計的時間；之後可以「編輯」再改。開始記錄時選這條路線，就會沿路提醒。",
       "Saved routes show distance, ascent, high point and an estimated time based on your pace; edit them any time. Pick one when you start recording to get alerts along the way.")],
     [("多天行程（例如南湖大山三天兩夜）：每個過夜點設好，就會看到每天的距離。", "Multi-day trips: mark each overnight stop to see the distance per day."),
      ("免費版一樣可以匯入 GPX、搜尋山名，以及點地圖用「貼齊步道」看沿步道的距離。", "Free users can still import GPX, search, and tap the map to see along-trail distance.")],
     []),

    ("search", "🔍", "搜尋山名與座標", "Search peaks & coordinates", "search", "搜尋：山峰、百岳、小百岳、山屋、登山口、水源", "Search peaks, huts, trailheads and water sources",
     [("地圖頁的「搜尋山名」可以離線搜尋全台近兩萬個地點：山峰、三角點、山屋、登山口、水源、避難處；百岳、小百岳會特別標示。點一下地圖就飛過去，也能直接「加入路線規劃」。",
       "‘Search’ on the Map tab searches about 20,000 places offline — peaks, survey points, huts, trailheads, water and shelters, with Top 100 and Little 100 peaks highlighted. Tap one to fly there or add it to a route."),
      ("也可以直接輸入座標：WGS84 十進位（24.123, 121.456）或 TWD97 的 X Y（256932 2696102）。",
       "You can also type coordinates: decimal WGS84 (24.123, 121.456) or TWD97 X Y (256932 2696102).")],
     [], []),

    ("peaks", "🏔️", "百岳／小百岳收集與登頂照片", "Peak collection & summit photos", "collection", "收集冊：進度環、依編號排列、已登頂打勾，可放登頂照片", "Collection: progress ring, numbered list, ticks and summit photos",
     [("<b>紀錄</b> 分頁上方的「我的百岳收集」可以打開兩本收集冊：台灣百岳 100 座、台灣小百岳 100 座。",
       "Open ‘My peak collection’ at the top of <b>Trips</b> for two books: Taiwan Top 100 and Taiwan Little 100."),
      ("<b>自動登頂</b>：記錄中走到山頂 60 公尺內，App 會震動、語音恭喜並自動打勾（記下日期與那一趟紀錄）。以前爬過的山，點山名 →「我登頂過了」選日期就能<b>手動補登</b>。",
       "<b>Automatic</b>: while recording, reach within 60 m of a summit and the app vibrates, congratulates you and ticks it with the date and trip. For past climbs tap the peak → ‘I’ve summited this’ to add it <b>manually</b>."),
      ("<b>登頂照片</b>：點已登頂的山 →「拍登頂照」或「從相簿選」，也可以換一張或移除，不放也沒關係。點照片會全螢幕顯示，<b>雙指縮放、拖曳、點兩下放大／還原</b>，還能「分享登頂卡」（照片＋山名＋高度＋日期）。照片只存在你的手機。",
       "<b>Summit photos</b>: tap a summited peak → take a photo or choose one; replace or remove it any time — it’s optional. Tap the photo for full screen: <b>pinch to zoom, drag, double-tap</b>, and share a summit card (photo, name, height, date). Photos stay on your phone."),
      ("右上「分享成就」會做一張「我的百岳 25 / 100」的成就卡。",
       "‘Share’ creates a ‘My Top 100: 25 / 100’ achievement card.")],
     [], [("收集與照片都是免費功能。", "The collection and photos are free.")]),

    ("board", "🏆", "排行榜", "Leaderboards", "board", "iPhone 的排行榜（Game Center）", "Leaderboards on iPhone (Game Center)",
     [("按收集冊右上的 🏆 可以看 6 個排行榜：<b>百岳完登數、小百岳完登數、累積爬升、累積里程、最快完登百岳（天）、最快完登小百岳（天）</b>。免費，不參加也不影響其他功能。",
       "Tap 🏆 in the collection for six leaderboards: <b>Top 100 summits, Little 100 summits, total ascent, total distance, fastest Top 100 finish (days) and fastest Little 100 finish (days)</b>. Free, and skipping them affects nothing else."),
      ("<b>iPhone</b>：使用 Apple 的 Game Center，登入後就會上榜。", "<b>iPhone</b>: uses Apple Game Center; sign in to appear."),
      ("<b>Android</b>：使用本公司的排行榜。按「加入排行榜」並取一個暱稱才會上榜；只傳暱稱、隨機代碼和成績，<b>不傳位置</b>。不想參加了按「退出」，你的成績會從榜上刪除。",
       "<b>Android</b>: uses our own leaderboard. You appear only after tapping Join and choosing a nickname; we receive the nickname, a random code and your totals, <b>never your location</b>. Tap Leave to delete your scores."),
      ("iPhone 和 Android 是兩個不同的排行榜，名次不會合在一起。", "iPhone and Android have separate leaderboards; rankings aren’t combined."),
      ("為了公平，<b>登頂數只採計記錄中 GPS 自動登頂的山</b>，手動補登不算（之後真的用 GPS 走到，會自動升級成 GPS 驗證）。爬升與里程只算完成的紀錄。「最快完登」是從第一座到第 100 座經過幾天，完登才會上榜。",
       "To keep it fair, <b>only GPS-verified summits count</b>; manual entries don’t (they upgrade automatically if you later reach the summit with GPS). Ascent and distance come from finished trips. ‘Fastest finish’ is the number of days from your first to your 100th peak, shown once you complete the list.")],
     [], []),
    ("safety", "🛡️", "出發前安全檢查", "Pre-trip safety check", "preflight", "開始記錄前的 8 項檢查", "Eight checks before you start",
     [("按「開始記錄」會先出現 8 項檢查：離線地圖已下載、路線與管制已確認、天氣已查看、折返時間已算好、手機電量充足、留守人已設定、求救頁可離線使用、基本裝備與同行者。",
       "Starting a recording first shows eight checks: offline maps, closures and permits, weather, turnaround time, battery, emergency contacts, offline SOS and basic gear and group."),
      ("沒做完也能出發，但會標黃色提醒你。按「全部完成，開始記錄」或「仍要開始記錄」。",
       "You can still go without finishing them — unfinished items are marked yellow.")],
     [], [("第 1 項會顯示魯地圖離線檔下載好了沒有。", "The first check shows whether the Rudy Map offline file is ready."),
          ("天氣可以按地圖上的雲朵按鈕看（第 5 章）。Android 版在這一頁也有天氣卡：有選路線時看路線最高點，沒有路線時看目前位置。", "For weather tap the cloud button on the map (chapter 5). On Android this page also has a weather card: the highest point of your route, or your current location without one."),
          ("管制請看林業及自然保育署、國家公園公告。", "For closures see the forestry agency and national park notices.")]),

    ("guardian", "👨‍👩‍👧", "留守人通報", "Emergency contacts (trip plan)", "guardian", "留守人：預計下山時間、同行人數、裝備、聯絡人", "Trip plan: expected return, party size, gear and contacts",
     [("留守人最多 5 位，<b>Email 必填、免費就能用</b>：逾時沒下山時，伺服器會寄 Email 通知每一位留守人。在 <b>設定 → 留守人通報</b> 填行程名稱、預計下山時間、同行人數、裝備和「我的手機」（建議填，逾時通知信裡會附上，留守人可以先打給你），再從通訊錄選留守人或自己輸入。留守人<b>不用安裝 App、不用註冊</b>。<b>Pro</b> 可以另外填留守人的手機，用你自己的手機把行程、延後、平安下山傳簡訊給他們。",
       "Up to 5 contacts; <b>email is required and free</b>: if you’re overdue our server emails every contact. In <b>Settings → Emergency contacts</b> enter a trip name, expected return time, party size, gear and your own mobile (recommended — it’s included in the alert so contacts can call you first), then pick contacts or type them in. Contacts <b>don’t need the app or an account</b>. With <b>Pro</b> you can also add contacts’ mobiles and text them your plan, delays and safe return from your own phone."),
      ("<b>行程內容自己決定</b>：可以「帶入路線資料」（選一條路線，自動附上名稱、距離、爬升、最高點、預估時間、每天行程與過夜點、起點座標），也可以在「補充說明」自己寫（車停哪、撤退路線、同行者電話…），兩個可以都要或只要一個，下面有預覽。然後選怎麼傳：<b>用 Email 寄出</b>（收件人和內容都先填好，按送出即可）、<b>用我的手機傳簡訊</b>（Pro；簡訊內容不含網址）、或<b>用其他 App 分享</b>（LINE、Messenger…），可以傳不只一種。如果行程沒有成功建立在伺服器上，App 會告訴你原因，讓你選「重試」或「只傳文字（沒有自動逾時通知）」。",
       "<b>You choose the details</b>: include route details (name, distance, ascent, high point, estimated time, daily plan with overnight stops, start coordinates), add your own notes (parking, bail-out route, partner’s phone…), or both — with a preview. Then pick how to send: <b>email</b> (recipients and text prefilled), <b>a text from your phone</b> (Pro; no links in texts) or <b>another app</b> (LINE, Messenger…). You can use more than one. If the trip can’t be created on the server the app tells you why and lets you retry or send text only (no automatic alert)."),
      ("記錄中有訊號時，大約每 15 分鐘回傳一次位置。下山後按「結束並儲存」會通知伺服器你已平安下山；如果晚了，記錄頁可以一鍵「延後 1 小時」。逾時沒按平安下山，伺服器會寄 Email 給每一位留守人，附上行程內容、最後位置和狀態頁連結。所有系統通知都用 Email，不發簡訊。",
       "While recording, your position is sent about every 15 minutes when there is signal. Ending the trip tells the server you’re safely down; running late? tap ‘+1 hour’. If you’re overdue, every contact gets an email with your plan, last position and a status link. All system alerts are sent by email, not SMS."),
      ("如果通報服務暫時無法使用，App 會改用「把行程文字傳給留守人」的備案方式，畫面上會標示「無自動逾時通知」。",
       "If the service is unavailable, the app falls back to sending the plan as a message and shows ‘no automatic overdue alert’."),
      ("<b>不去了，要取消行程</b>：在留守人頁按「取消這次行程」。取消後不會再寄逾時通知，留守人的狀態頁會顯示「此行程已取消」。<b>系統不會寄信告訴留守人</b>，請你自己跟他們說一聲。取消後不能恢復，要去就重新建立。",
       "<b>Not going? Cancel the trip</b>: tap ‘Cancel this trip’ on the emergency contacts page. No overdue alerts will be sent and the status page shows ‘cancelled’. <b>Contacts are not emailed about it</b>, so tell them yourself. A cancelled trip can’t be restored; create a new one.")],
     [], [("建立了行程卻沒出發，又沒取消，時間一到<b>還是會寄逾時通知</b>。不去了一定要取消。", "If you create a trip, don’t go and don’t cancel, an <b>overdue alert is still sent</b>. Always cancel."),
          ("逾時通知最多寄 3 次，每次隔 2 小時。", "Overdue alerts are sent up to 3 times, 2 hours apart."),
          ("行程結束 7 天後，伺服器上的位置和留守人資料會自動刪除。", "Seven days after the trip, positions and contact details are deleted from our server."),
          ("iPhone 沒有設定「郵件」App 時，會改用你的預設郵件 App 或分享選單。", "On iPhone, if Apple Mail isn’t set up, your default mail app or the share sheet is used instead.")]),

    ("sos", "🆘", "求救頁", "SOS screen", "sos", "求救頁：大字座標、一鍵 119／112／110、預填位置簡訊", "Big coordinates, one-tap 119/112/110 and a prefilled location SMS",
     [("地圖右側紅色 <b>SOS</b> 打開求救頁：大字顯示你的座標（WGS84、TWD97、度分秒）、海拔與誤差，一鍵撥打 <b>119 消防救護、112 行動緊急、110 警察</b>，或傳送已預填座標、路線、人數的位置簡訊。不需要網路。",
       "The red <b>SOS</b> button opens a screen with your coordinates in large type (WGS84, TWD97, DMS), altitude and accuracy, one-tap calls to <b>119, 112 and 110</b>, and a prefilled SMS with your position, route and party size. Works offline."),
      ("沒訊號時：移到稜線或開闊處再試；112 在沒有自家電信訊號時也可能撥得通；保持保暖、節省電量。",
       "No signal? Move to a ridge or open ground; 112 may work without your carrier; keep warm and save battery.")],
     [], [("衛星求救依手機機型與地區而定，請出發前自行確認。", "Satellite SOS depends on your phone model and region — check before you go."),
          ("報案時先講「我要報 WGS84 座標」，數字一位一位念，再請對方念一次確認。遇到狀況先做什麼，請看下一章。", "When reporting, say you are giving WGS84 coordinates, read them digit by digit and ask the operator to repeat them. For what to do first, see the next chapter.")]),

    ("survival", "⛺", "野外求生：遇到狀況先做什麼", "Survival: what to do first", None, "", "",
     [("<b>請出發前先讀完這一章，山上可能沒有網路。</b>可以印出來或存成 PDF 帶著走。", "<b>Read this chapter before you go — there may be no signal in the mountains.</b> Print it or save it as a PDF to take along."),
      ("<b>存成 PDF</b>：先用手機的瀏覽器打開這一頁。iPhone（Safari）按「分享 → 列印」，再按分享鈕存到「檔案」。Android（Chrome）按「⋮ → 分享 → 列印」，印表機選「另存為 PDF」。電腦按 Ctrl＋P（Mac 是 ⌘P）。",
       "<b>Save as PDF</b>: open this page in your browser. iPhone (Safari): Share → Print, then share it to Files. Android (Chrome): ⋮ → Share → Print, then choose Save as PDF. Computer: Ctrl+P (⌘P on a Mac).")],
     [], []),

    ("trips", "📊", "紀錄、統計與分享", "Trips, stats & sharing", "trips", "紀錄頁：全部統計、年度報告、每一趟成績", "Trips: totals, yearly report and every hike",
     [("<b>紀錄</b> 分頁列出每一趟：日期、距離、爬升。點進去看總時間、移動時間、累積爬升／下降、最高／最低、高度來源與<b>高度剖面</b>。",
       "<b>Trips</b> lists every hike with date, distance and ascent. Open one for total and moving time, ascent/descent, high/low points, altitude source and the <b>elevation profile</b>."),
      ("可以「分享行程」（成績＋GPX）、「匯出 GPX」給其他 App，或「存成路線」下次循跡。",
       "Share a trip (stats + GPX), export GPX to other apps, or save it as a route to follow next time."),
      ("上方有累積趟數、距離、爬升，以及年度報告。",
       "Totals and a yearly report are at the top.")],
     [], [("免費版統計最近 10 趟；全部統計、年度報告、高度剖面是 Pro（前 7 天免費）。", "Free shows the last 10 trips; full stats, yearly report and elevation profile are Pro (7-day free trial).")]),

    ("settings", "⚙️", "設定一覽", "Settings at a glance", "layers", "圖層：底圖、疊加圖層、透明度、離線地圖", "Layers: base map, overlay, opacity, offline maps",
     [("<b>偏離路線提醒</b>：10／20／30 公尺、語音提醒。<b>記錄</b>：省電模式、我的步行速度。<b>畫面</b>：地圖方向（北方朝上／面向朝上）、橫向自動旋轉、左上角座標。",
       "<b>Off-route alert</b>: 10/20/30 m, voice. <b>Recording</b>: power saving, walking speed. <b>Display</b>: map orientation (north-up / heading-up), auto-rotate, coordinate panel."),
      ("<b>安全與資料</b>：留守人通報、離線地圖、使用條款與免責聲明、地圖與資料來源。<b>說明與版本介紹</b>：重新看新手導覽、打開這份說明書與簡報。",
       "<b>Safety & data</b>: emergency contacts, offline maps, terms and disclaimer, map and data sources. <b>Help & about</b>: replay the tour, open this manual and the slides.")],
     [], []),

    ("advanced", "🎓", "進階用法", "Advanced tips", "layers", "圖層組合：空照底圖＋疊加魯地圖步道", "Layer combo: aerial base + Rudy Map trails",
     [("<b>圖層組合</b>：底圖選「國土測繪 空照圖」，疊加「魯地圖」並把透明度調到 50–70%，可以同時看到真實地形與步道；判斷碎石坡、崩塌地、森林邊界特別好用。兩個圖層都要下載離線檔才能離線疊加。",
       "<b>Layer combos</b>: use NLSC aerial as the base and overlay Rudy Map at 50–70% opacity to see terrain and trails together — great for scree, landslides and treelines. Download both to use the combo offline."),
      ("<b>沿線下載</b>：選好路線後在離線地圖選「下載『路線名』沿線地圖」，只下載路線兩側的國土測繪圖，比下載整個畫面小很多。魯地圖是整個台灣一個檔，不用沿線下載。",
       "<b>Download along a route</b>: once a route is selected choose ‘Download along route’ — it gets NLSC maps beside the route only, far smaller than the whole view. Rudy Map is one file for all of Taiwan, so it needs no route download."),
      ("<b>MBTiles 與自訂圖源</b>：可以匯入用電腦製作或別人分享的 .mbtiles 地圖檔。iPhone 用「檔案」App 或 AirDrop 開啟就會匯入；Android 在圖層的離線地圖按「匯入 MBTiles 離線地圖檔」再選檔案。iPhone 版還可以在圖層頁加入自訂 XYZ 網址（必須是 https 並含 {z} {x} {y}）。請只使用你有權使用的圖源。",
       "<b>MBTiles & custom sources</b>: import .mbtiles map files made on a computer or shared with you. iPhone: open the file from Files or AirDrop. Android: go to Layers → offline maps, tap the MBTiles import button and pick the file. On iPhone you can also add a custom XYZ URL (https with {z} {x} {y}) in Layers. Only use sources you’re allowed to."),
      ("<b>GPX 進出</b>：在健行筆記、魯地圖網站或其他 App 下載的 GPX，iPhone 用「分享 → 山徑通」或檔案 App 開啟即可匯入，Android 在「路線」分頁按「匯入 GPX 路線」，或在檔案 App 直接點開；自己的紀錄可「匯出 GPX」給 Strava、Garmin、隊友，或「存成路線」下次循跡。",
       "<b>GPX in and out</b>: GPX files from hiking sites or other apps import on iPhone via Share → Trailbook or Files, and on Android from the Routes tab or by opening the file in your file app; export your own trips as GPX for Strava, Garmin or friends, or save them as routes to follow later."),
      ("<b>座標輸入格式</b>：搜尋框支援 WGS84 十進位 <code>24.123, 121.456</code> 與 TWD97 <code>276653 2688169</code>（別人給你度分秒時，先換成十進位）。報案時長按左上座標可直接複製；TWD67 是近似換算，誤差約數公尺。",
       "<b>Coordinate formats</b>: search accepts decimal WGS84 <code>24.123, 121.456</code> and TWD97 <code>276653 2688169</code> (convert DMS to decimal first). Long-press the coordinates to copy them for rescuers; TWD67 is approximate (a few metres)."),
      ("<b>量距離找方向</b>：點地圖上的水源、岔路或山屋，會畫虛線並顯示直線距離與方位角，邊走邊更新；按「貼齊步道」就改成沿步道的實線與實際要走的距離；搭配「面向朝上」地圖方向更容易判斷要往哪走。",
       "<b>Measure & bearing</b>: tap water, a junction or a hut to see straight-line distance and bearing, updated as you walk; use heading-up orientation to read direction more easily."),
      ("<b>省電組合</b>：飛航模式（GPS 照樣能用）＋省電記錄模式＋螢幕調暗＋資訊框收折，可以大幅延長電力；記錄頁會顯示估計還能記錄幾小時。需要打電話時再關閉飛航模式。",
       "<b>Battery combo</b>: airplane mode (GPS still works) + power-saving recording + dim screen + collapsed panel greatly extends battery — the panel shows estimated hours left. Turn airplane mode off only when you need to call."),
      ("<b>步行速度校準</b>：走過幾趟後，「預計走完」會依你的實際步行速度（設定裡會顯示是一般人的幾 %）估時間；帶新手或負重時，可在設定裡「重設步行速度」，或記得多抓時間。",
       "<b>Pace calibration</b>: after a few trips ETAs use your own pace (Settings shows it as a % of average); reset it in Settings when hiking with beginners or heavy packs."),
      ("<b>偏離距離怎麼選</b>：開闊稜線、林道選 10 公尺；一般步道選 20 公尺；密林、深谷 GPS 容易飄就選 30 公尺，減少誤報。",
       "<b>Choosing the alert distance</b>: 10 m on open ridges and forest roads, 20 m on normal trails, 30 m in dense forest or deep valleys where GPS drifts."),
      ("<b>排行榜衝分</b>：排行榜只算 GPS 驗證的登頂，所以到山頂前記得先「開始記錄」；以前手動補登的山，下次再爬時會自動升級並保留登頂照片。",
       "<b>Leaderboards</b>: only GPS-verified summits count, so start recording before the top; manually added peaks upgrade automatically next time you climb them, keeping your photo.")],
     [], [("iPhone 版在 iPad 也能用：大螢幕規劃路線、下載離線地圖特別方便。", "The iPhone version works on iPad too — great for planning and downloading maps.")]),

    ("scenarios", "🧗", "情境教學", "Scenarios", "route", "照著匯入的路線走：距離、爬升、最高點出發前先掌握", "Following an imported route",
     [("<b>單日郊山（例：七星山）</b>：下載離線地圖 → 不選路線直接「開始記錄」→ 回到登山口「結束並儲存」。想沿原路下山就按「循跡返回」。",
       "<b>Day hike</b>: download maps → start without a route → End & save at the trailhead. Use Backtrack to return the same way."),
      ("<b>百岳單攻（例：合歡北峰）</b>：匯入或規劃路線 → 出發前檢查看「最晚折返時間」→ 設留守人與預計下山時間 → 記錄中偏離會提醒，到山頂自動登頂、拍登頂照。",
       "<b>Single-day summit</b>: import or plan a route → check the latest turnaround time → set contacts → you’ll be warned off-route, the summit is logged automatically and you can snap a summit photo."),
      ("<b>多天縱走（例：南湖大山三天兩夜）</b>：用路線規劃在每個山屋設「這裡過夜」，看每天距離 → 下載魯地圖離線檔，需要時再下載沿線等高線 → 開省電記錄 → 每晚到山屋按「暫停」、隔天「繼續」，同一趟會完整記在一起；預計下山時間有變就「延後 1 小時」。出發前按雲朵按鈕看 3 天和 7 天的天氣。",
       "<b>Multi-day traverse</b>: plan with overnight stops to see daily distance → download the Rudy Map file, plus topo along the route if needed → enable power saving → Pause at night and Resume next morning so it stays one trip; push your return time with ‘+1 hour’ if needed. Check the 3-day and 7-day weather before you go."),
      ("<b>原路折返（例：南湖圈谷來回）</b>：規劃時按「原路返回」，App 會知道你在去程還是回程，不會把回程誤判成偏離。",
       "<b>Out and back</b>: tap ‘Out & back’ when planning; the app knows whether you’re on the way up or down."),
      ("<b>覺得走錯了</b>：先停下來 → 看偏離提示的方向與距離 → 按「循跡返回」沿原路回到最後確定的位置 → 不要硬切陡坡或溪谷 → 天色將暗、體力不足就打開求救頁，把座標傳給留守人，撥 119 或 112。詳細做法看「野外求生」那一章。",
       "<b>Think you’re lost?</b> Stop → read the direction and distance in the off-route banner → Backtrack to your last known point → don’t cut down steep slopes or gullies → if it’s getting dark or you’re exhausted, open SOS and send your position and call 119 or 112. See the Survival chapter."),
      ("<b>帶家人、新手</b>：把家人設成留守人（填 Email 免費），對方不用裝 App；下山後一鍵「平安下山」，家人就放心。",
       "<b>Hiking with family or beginners</b>: add family as contacts (email is free) — no app needed — and tap ‘safely down’ when you’re back."),
      ("<b>臨時不去了</b>：打開留守人頁 →「取消這次行程」→ 自己跟留守人說一聲。沒取消的話，時間一到他們會收到逾時通知。",
       "<b>Change of plan</b>: open emergency contacts → ‘Cancel this trip’ → tell your contacts yourself. Otherwise they’ll get an overdue alert.")],
     [], []),
    ("pro", "⭐", "免費與 Pro", "Free vs Pro", None, "", "",
     [("<b>核心安全功能永遠免費</b>：登山記錄、離線地圖、循跡返回、偏離提醒、出發前檢查、求救頁、登山天氣、留守人通報（逾時寄 Email，最多 5 位）、匯入 GPX 路線、搜尋、點地圖量距離（山區可貼齊步道）、百岳收集、登頂照片、排行榜。",
       "<b>Core safety features are always free</b>: recording, offline maps, backtrack, off-route alerts, pre-trip check, SOS, mountain weather, emergency contacts by email (up to 5), GPX import, search, tap-to-measure with snap to trail, peak collection, summit photos and leaderboards."),
      ("<b>Pro</b>：無廣告、路線規劃（自己畫路線、貼齊步道、多天行程）、留守人手機（用你的手機把行程、延後、平安下山傳簡訊給留守人）、航點照片顯示在地圖上、全部行程統計與年度報告、高度剖面。月訂、年訂前 7 天免費，試用結束前一天會提醒；也有終身買斷。費用由商店收取：iPhone 是 App Store，Android 是 Google Play，價格以購買畫面顯示為準。月訂、年訂會自動續訂，不想續訂請在試用或當期結束前到商店取消。換手機後在設定頁按「恢復購買」；iPhone 和 Android 的購買不能互通。",
       "<b>Pro</b>: no ads, route planning (draw routes, snap to trails, multi-day), contacts’ mobiles (text your plan, delays and safe return from your phone), waypoint photos on the map, full stats and yearly report, elevation profile. Monthly and yearly plans include a 7-day free trial (you’re reminded the day before it ends); lifetime is also available. You pay through the App Store on iPhone or Google Play on Android; the price is shown on the purchase screen. Monthly and yearly plans renew automatically — cancel in the store before the trial or period ends. On a new phone use Restore Purchases in Settings; purchases don’t transfer between iPhone and Android.")],
     [], []),

    ("faq", "❓", "常見問題與安全提醒", "FAQ & safety notes", None, "", "",
     [("<b>軌跡飄移或高度不準？</b> 到開闊處等 GPS 穩定；有氣壓計的手機會自動校準，畫面會顯示誤差範圍。",
       "<b>Drifting track or altitude?</b> Wait in the open for GPS to settle; phones with a barometer calibrate automatically and show an error range."),
      ("<b>沒收到偏離提醒？</b> 只有選了路線或開啟循跡返回時才會提醒；確認通知權限與語音提醒有開。",
       "<b>No off-route alert?</b> Alerts only work when following a route or backtracking; check notification permission and voice alerts."),
      ("<b>耗電？</b> 開飛航模式（GPS 仍可用）、調暗螢幕、使用省電記錄模式，並帶行動電源。",
       "<b>Battery?</b> Use airplane mode (GPS still works), dim the screen, enable power saving and carry a power bank."),
      ("<b>換手機資料會不見嗎？</b> 紀錄、路線、照片都存在手機裡；換手機前，請先把重要的紀錄匯出 GPX 另存；iPhone 也可以用備份移轉。",
       "<b>New phone?</b> Trips, routes and photos live on your device — export important trips as GPX first; on iPhone you can also use backup/transfer."),
      ("<b>沒有訊號怎麼辦？</b> 記錄、定位、已下載的地圖、搜尋、循跡返回、偏離提醒、求救頁的座標都不用網路。要網路的是：線上地圖、天氣、把位置傳給留守人、下載。沒訊號時位置傳不出去，留守人看到的會是最後一次的位置。",
       "<b>No signal?</b> Recording, GPS, downloaded maps, search, backtrack, off-route alerts and the SOS coordinates all work offline. You need a connection for online maps, weather, sending your position and downloads. Without signal your contacts see your last sent position."),
      ("<b>沒訊號又晚下山？</b> 留守人可能會收到逾時通知。預計下山時間請多抓一點，一有訊號就按「延後 1 小時」或「平安下山」。",
       "<b>Late with no signal?</b> Your contacts may get an overdue alert. Allow extra time when you plan, and tap ‘+1 hour’ or ‘safely down’ once you have signal."),
      ("<b>看不到天氣按鈕？</b> 拿不到天氣資料時按鈕會先藏起來，有資料就會出現。", "<b>No weather button?</b> It’s hidden while data isn’t available and returns by itself."),
      ("<b>魯地圖下載到一半斷了？</b> 再按一次下載，會從斷掉的地方接著抓。", "<b>Rudy Map download interrupted?</b> Tap download again; it resumes where it stopped."),
      ("<b>免責聲明</b>：地圖、步道、高度與時間估算僅供參考，實際路況、天候與管制請以官方公告為準。登山請量力而為、結伴同行，並做好裝備與行程規劃。",
       "<b>Disclaimer</b>: maps, trails, altitude and time estimates are for reference only; follow official notices for conditions, weather and closures. Hike within your limits, go with others and plan properly.")],
     [], []),
]

LIC = ("地圖與資料來源：魯地圖、內政部國土測繪中心、OpenTopoMap、Apple、Google；天氣：中央氣象署；步道與地點資料 © OpenStreetMap contributors（ODbL）；百岳、小百岳名單參考維基百科。",
       "Map and data sources: Rudy Map, NLSC (Taiwan), OpenTopoMap, Apple, Google; weather: Central Weather Administration; trails and places © OpenStreetMap contributors (ODbL); peak lists from Wikipedia.")

CSS = """
:root{--g:#1f6f3f;--g2:#2e8b57;--ink:#1d2520;--mute:#5d6b63;--bg:#f6f8f5;--card:#fff;--line:#e3e9e4}
*{box-sizing:border-box}html{scroll-behavior:smooth}
body{margin:0;font-family:-apple-system,BlinkMacSystemFont,"PingFang TC","Noto Sans TC","Helvetica Neue",Arial,sans-serif;color:var(--ink);background:var(--bg);line-height:1.75;-webkit-text-size-adjust:100%}
a{color:var(--g)}
.hero{background:linear-gradient(135deg,#123d26,#1f6f3f 55%,#3d9a62);color:#fff;padding:56px 20px 44px;text-align:center;position:relative;overflow:hidden}
.hero:after{content:"";position:absolute;left:0;right:0;bottom:-1px;height:60px;background:var(--bg);clip-path:polygon(0 100%,0 60%,12% 20%,24% 55%,38% 5%,52% 50%,66% 15%,80% 60%,92% 30%,100% 55%,100% 100%)}
.hero h1{margin:0 0 6px;font-size:34px;letter-spacing:.04em}.hero p{margin:0;opacity:.9}
.hero .ver{display:inline-block;margin-top:14px;padding:4px 12px;border-radius:99px;background:rgba(255,255,255,.18);font-size:13px}
.lang{position:absolute;top:14px;right:16px;color:#fff;font-size:14px;opacity:.9}
.wrap{max-width:920px;margin:0 auto;padding:0 18px 60px}
.toc{background:var(--card);border-radius:18px;padding:18px 20px;margin:-10px 0 26px;box-shadow:0 6px 24px rgba(20,60,35,.08);position:relative;z-index:2}
.toc b{display:block;margin-bottom:8px}.toc ol{margin:0;padding-left:0;list-style:none;columns:2;column-gap:20px}
.toc li{break-inside:avoid;padding:3px 0}.toc a{text-decoration:none}
section.ch{background:var(--card);border-radius:20px;padding:26px 24px;margin:0 0 22px;box-shadow:0 4px 18px rgba(20,60,35,.06)}
section.ch h2{margin:0 0 12px;font-size:23px;display:flex;align-items:center;gap:10px}
section.ch h2 .n{font-size:13px;color:#fff;background:var(--g);border-radius:99px;padding:2px 10px}
.grid{display:grid;grid-template-columns:1fr 250px;gap:26px;align-items:start}
.grid.noimg{grid-template-columns:1fr}
ol.steps{counter-reset:s;list-style:none;padding:0;margin:14px 0}
ol.steps li{counter-increment:s;position:relative;padding:8px 0 8px 40px;border-top:1px dashed var(--line)}
ol.steps li:before{content:counter(s);position:absolute;left:0;top:9px;width:28px;height:28px;border-radius:50%;background:var(--g);color:#fff;font-weight:700;display:flex;align-items:center;justify-content:center;font-size:14px}
.tip{background:#eef7f0;border-left:4px solid var(--g2);border-radius:10px;padding:10px 14px;margin:10px 0;font-size:15px}
.tip:before{content:"💡 "}
figure{margin:0;text-align:center}figcaption{font-size:13px;color:var(--mute);margin-top:8px;line-height:1.5}
.mocknote{opacity:.7}
.phone{border-radius:34px;background:#111;padding:9px;box-shadow:0 14px 34px rgba(0,0,0,.18);position:relative;max-width:250px;margin:0 auto}
.phone img{display:block;width:100%;border-radius:26px}
.mock .screen{background:#f2f4f2;border-radius:26px;overflow:hidden;min-height:470px;font-size:12px;text-align:left;line-height:1.35}
.mock .notch{position:absolute;top:14px;left:50%;transform:translateX(-50%);width:70px;height:18px;background:#111;border-radius:12px;z-index:3}
.mock .bar{padding:38px 14px 10px;font-weight:700;font-size:15px;background:#fff;text-align:center;position:relative}
.mock .trophy{position:absolute;right:14px}
.mock .search{margin:8px 10px;background:#fff;border-radius:10px;padding:8px 10px;color:#333}
.mock .chips{display:flex;gap:6px;flex-wrap:wrap;padding:4px 10px 8px}
.mock .chip{background:#fff;border:1px solid #dfe5e0;border-radius:99px;padding:3px 9px;font-size:11px}.mock .chip.on{background:var(--g);color:#fff;border-color:var(--g)}
.mock .row{display:flex;align-items:center;gap:10px;background:#fff;margin:0 10px;padding:9px 10px;border-bottom:1px solid #eef1ee}
.mock .row b{display:block;font-size:13px}.mock .row small{color:#888;font-size:11px}.mock .row em{font-style:normal;font-weight:700}
.mock .row>div{flex:1}.mock .ico{font-size:18px}.mock .go{color:#bbb;font-size:18px}
.mock .hint{margin:10px;color:#6a756e;font-size:11px}
.mock .map{display:block;width:100%;height:auto}
.mock .btns{display:flex;gap:6px;padding:8px 10px}.mock .btns span{flex:1;background:#fff;border-radius:8px;padding:6px 0;text-align:center;font-size:11px;font-weight:600;color:var(--g)}
.mock .tag{background:#e8f3eb;color:var(--g);border-radius:6px;padding:2px 6px;font-size:10px;font-weight:700;min-width:44px;text-align:center}
.mock .seg{display:flex;margin:8px 10px;background:#e4e8e5;border-radius:8px;padding:2px}.mock .seg span{flex:1;text-align:center;padding:5px;border-radius:7px;font-size:11px}.mock .seg .on{background:#fff;font-weight:700}
.mock .head{display:flex;gap:12px;align-items:center;background:#fff;margin:0 10px 8px;padding:10px;border-radius:12px}
.mock .head small{display:block;color:#888}.mock .ring{width:78px;height:78px;flex:none}
.mock .share{display:inline-block;margin-top:6px;color:var(--g);font-weight:700;font-size:11px}
.mock .badge{width:30px;height:30px;border-radius:50%;background:#e9ece9;color:#888;display:flex;align-items:center;justify-content:center;font-weight:700;font-size:11px;flex:none}
.mock .badge.done{background:#e67e22;color:#fff}
.mock .thumb{width:34px;height:34px;border-radius:7px;background:linear-gradient(#8ec5ff,#cfe8ff 45%,#6b8f5e 46%,#3d6b3f);flex:none}
.mock .rank{width:28px;font-weight:800;color:var(--g);text-align:center}.mock .score{font-weight:700;white-space:nowrap}.mock .row.me{background:#fff7e6}
.mock.dark .screen{background:#000}
.mock .photo{position:relative;height:470px;overflow:hidden}
.mock .sky{position:absolute;inset:0;background:linear-gradient(#ff9a5a,#ffd39a 40%,#a9d4ff 41%,#dceeff 60%)}
.mock .mtn{position:absolute;left:-10%;right:-10%;bottom:0;height:58%;background:linear-gradient(#5f7f59,#2f4f32);clip-path:polygon(0 100%,0 55%,18% 30%,30% 48%,48% 8%,62% 40%,76% 22%,100% 50%,100% 100%)}
.mock .close{position:absolute;top:40px;left:12px;color:#fff;background:rgba(0,0,0,.45);width:30px;height:30px;border-radius:50%;display:flex;align-items:center;justify-content:center}
.mock .sharebtn{position:absolute;top:40px;right:12px;color:#fff;background:rgba(0,0,0,.45);border-radius:99px;padding:6px 12px;font-weight:700}
.mock .pinch{position:absolute;top:46%;left:0;right:0;text-align:center;color:#fff;text-shadow:0 1px 3px #000;font-weight:700}
.mock .card{position:absolute;left:12px;right:12px;bottom:14px;background:#fff;border-radius:12px;padding:10px 12px}
.mock .card small{color:#e67e22;font-weight:700;display:block}.mock .card b{font-size:17px;display:block}.mock .card span{color:#888}
.pro{display:grid;grid-template-columns:1fr 1fr;gap:14px;margin-top:10px}
.pro div{border-radius:14px;padding:14px;border:1px solid var(--line)}.pro .p{background:#fff8ec;border-color:#f3d9a8}
.warn{background:#fff4e5;border-left:4px solid #e08a00;border-radius:10px;padding:10px 14px;margin:12px 0}
.sgo{display:flex;flex-wrap:wrap;gap:8px;margin:14px 0}.sgo a{background:#eef7f0;border-radius:99px;padding:8px 14px;text-decoration:none;font-weight:600}
.sv{border:1px solid var(--line);border-radius:16px;padding:16px 18px;margin:16px 0;break-inside:avoid;scroll-margin-top:12px}.sv h3{margin:0 0 8px;font-size:20px}
.sv .k{display:block;margin-top:10px;color:var(--g)}.sv .k.no{color:#b3261e}.sv ul,.sv ol{margin:4px 0;padding-left:1.4em}
.sv .f3{font-weight:700;font-size:17px;background:#eef7f0;border-radius:10px;padding:8px 12px 8px 2.1em}.sv .src{font-size:13px;color:var(--mute);margin:10px 0 0;overflow-wrap:anywhere}
foot,footer{display:block;text-align:center;color:var(--mute);font-size:13px;padding:10px 18px 40px}
@media(max-width:700px){.grid{grid-template-columns:1fr}.toc ol{columns:1}.hero h1{font-size:28px}section.ch{padding:22px 18px}}
@media print{.sgo{display:none}#survival{break-inside:auto}.hero{-webkit-print-color-adjust:exact;print-color-adjust:exact}section.ch{break-inside:avoid;box-shadow:none;border:1px solid #ddd}.lang{display:none}}
"""


def survival_html(L):
    """求生章：直接用 trail/survival.json，和 App 的求生卡同一份內容。"""
    lab = {k: v[L] for k, v in SURV["labels"].items()}
    out = [f'<div class="warn">{SURV["notice"][L]}</div>']
    allc = SURV["cards"] + SURV["more"]
    out.append('<div class="sgo">' + "".join(f'<a href="#sv-{c["id"]}">{c["icon"]} {c["title"][L]}</a>' for c in allc) + "</div>")
    for c in allc:
        ul = lambda xs: "".join(f"<li>{x[L]}</li>" for x in xs)
        src = t(L, "；", "; ").join(f'<a href="{html.escape(x["url"])}" target="_blank" rel="noopener">{x["name"][L]}</a>' for x in c["sources"])
        out.append(f'<div class="sv" id="sv-{c["id"]}"><h3>{c["icon"]} {c["title"][L]}</h3><b class="k">{lab["first"]}</b><ol class="f3">{ul(c["first"])}</ol>'
                   f'<b class="k">{lab["steps"]}</b><ul>{ul(c["steps"])}</ul><b class="k no">{lab["dont"]}</b><ul class="no">{ul(c["dont"])}</ul>'
                   f'<p class="src">{lab["sources"]}{t(L, "：", ": ")}{src}<br>{lab["checked"]}{t(L, "：", ": ")}{c["checked"]}</p></div>')
    return "".join(out)


def manual(L):
    other = "manual-en.html" if L == "zh" else "manual.html"
    toc = "".join(f'<li><a href="#{c[0]}">{c[1]} {i}. {t(L, c[2], c[3])}</a></li>' for i, c in enumerate(CH, 1))
    secs = []
    for i, (cid, ico, tz, te, img, cz, ce, paras, steps, tips) in enumerate(CH, 1):
        body = "".join(f"<p>{t(L, a, b)}</p>" for a, b in paras)
        if steps:
            body += '<ol class="steps">' + "".join(f"<li>{t(L, a, b)}</li>" for a, b in steps) + "</ol>"
        body += "".join(f'<div class="tip">{t(L, a, b)}</div>' for a, b in tips)
        if cid == "survival":
            body += survival_html(L)
        if cid == "pro":
            body += (f'<div class="pro"><div><b>{t(L, "免費", "Free")}</b><br>{t(L, "記錄・離線地圖・循跡返回・偏離提醒・安全檢查・求救・登山天氣・留守人 Email 通報（5 位）・匯入 GPX・搜尋・量距離貼齊步道・百岳收集・登頂照片・排行榜", "Recording · offline maps · backtrack · off-route alerts · safety check · SOS · weather · email contacts (5) · GPX import · search · along-trail distance · peak collection · summit photos · leaderboards")}</div>'
                     f'<div class="p"><b>Pro ⭐</b><br>{t(L, "無廣告・路線規劃・用自己手機傳簡訊給留守人・航點照片上地圖・全部統計與年度報告・高度剖面", "No ads · route planning · text contacts from your phone · waypoint photos on map · full stats & yearly report · elevation profile")}</div></div>')
        fig = figure(L, img, t(L, cz, ce)) if img else ""
        secs.append(f'<section class="ch" id="{cid}"><h2><span class="n">{i}</span>{ico} {t(L, tz, te)}</h2>'
                    f'<div class="grid{"" if img else " noimg"}"><div>{body}</div>{fig}</div></section>')
    title = t(L, "山徑通 使用說明書", "Trailbook User Guide")
    return f"""<!DOCTYPE html><html lang="{t(L, 'zh-Hant', 'en')}"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1,viewport-fit=cover"><title>{title}</title>
<meta name="description" content="{t(L, '山徑通 Trailbook 完整使用說明：登山記錄、離線地圖、登山天氣、路線規劃、偏離提醒、留守人、求救、野外求生、百岳收集、排行榜。', 'Complete guide to Trailbook: recording, offline maps, weather, route planning, off-route alerts, emergency contacts, SOS, peak collection and leaderboards.')}">
<style>{CSS}</style></head><body>
<header class="hero"><a class="lang" href="{other}">{t(L, 'English', '中文')}</a>
<h1>⛰️ {title}</h1><p>{t(L, '登山記錄・離線地圖・安全通報', 'Hiking log · Offline maps · Safety')}</p>
<span class="ver">{t(L, f'iPhone／Android・更新 {UPDATED}', f'iPhone / Android · Updated {UPDATED}')}</span>
<p style="margin-top:12px"><a style="color:#fff" href="{t(L, 'slides.html', 'slides-en.html')}">{t(L, '▶ 看簡報版', '▶ View the slides')}</a></p></header>
<main class="wrap"><nav class="toc"><b>{t(L, '目錄', 'Contents')}</b><ol>{toc}</ol></nav>
{''.join(secs)}</main>
<footer>{t(L, *LIC)}<br>© 自由數位科技 Liberty Digital Technology・<a href="https://ldigi-tw.github.io/privacy/trailbook.html">{t(L, '隱私權政策', 'Privacy')}</a></footer>
</body></html>"""


# ---------------------------------------------------------------- 簡報
def slides(L):
    S = []

    def add(kind, title, body="", img=None, cap=""):
        S.append((kind, title, body, img, cap))

    def li(items):
        return "<ul>" + "".join(f"<li>{t(L, a, b)}</li>" for a, b in items) + "</ul>"

    add("cover", t(L, "山徑通 Trailbook", "Trailbook"),
        f'<p class="sub">{t(L, "給台灣山友的登山記錄與安全 App", "The hiking log & safety app for Taiwan’s mountains")}</p><p class="small">{t(L, f"iPhone／Android・{UPDATED}", f"iPhone / Android · {UPDATED}")}</p>')
    add("text", t(L, "為什麼需要山徑通？", "Why Trailbook?"), li([
        ("山上常常沒訊號，沒下載的地圖會是一片空白", "No signal in the mountains — undownloaded maps are blank"),
        ("迷途多半從「沒發現自己走錯」開始", "Getting lost usually starts with not noticing a wrong turn"),
        ("家人不知道你去哪、幾點該下山", "Family doesn’t know where you went or when you’ll be back"),
        ("需要求救時，說不清楚自己在哪裡", "In an emergency it’s hard to say exactly where you are"),
        ("山徑通把這些一次解決，核心安全功能全部免費、不用註冊", "Trailbook solves all of these — core safety features are free, no sign-up")]))
    add("pillars", t(L, "四大核心", "Four pillars"),
        "<div class='pill'>" + "".join(f"<div><span>{i}</span><b>{t(L, a, b)}</b><small>{t(L, c, d)}</small></div>" for i, a, b, c, d in [
            ("🗺️", "離線地圖", "Offline maps", "魯地圖全台一個檔，免費下載", "All of Taiwan in one file — free"),
            ("⏺️", "登山記錄", "Recording", "爬升、預計走完、最晚折返、電量", "Ascent, ETA, turnaround, battery"),
            ("⚠️", "不迷路", "Stay on track", "偏離提醒、循跡返回、貼齊步道", "Off-route alerts, backtrack, snap to trail"),
            ("🛡️", "保平安", "Stay safe", "安全檢查、留守人、求救頁", "Safety check, contacts, SOS")]) + "</div>")
    for cid in ("record", "offline", "weather", "routes", "offroute", "search", "safety", "guardian", "sos", "survival", "peaks", "board", "trips"):
        c = next(x for x in CH if x[0] == cid)
        _, ico, tz, te, img, cz, ce, paras, steps, tips = c
        pts = {
            "record": [("一鍵開始，App 被關掉也能接續", "One tap to start; resumes after a crash"), ("時間、距離、爬升、海拔（氣壓計＋GPS）", "Time, distance, ascent, altitude (barometer + GPS)"),
                       ("預計走完、最晚折返（日落前 1 小時）", "ETA and latest turnaround (1 h before sunset)"), ("電量與還能記錄幾小時", "Battery and hours left"), ("航點、暫停、座標面板、點地圖量距離（可貼齊步道）", "Waypoints, pause, coordinates, tap-to-measure (snap to trail)")],
            "offline": [("魯地圖：整個台灣一個檔，下載一次全台可離線", "Rudy Map: one file, all of Taiwan offline"), ("行動網路會先問，斷線可以接著下載", "Asks before mobile data; resumes if interrupted"),
                        ("國土測繪等高線、空照：下載畫面或沿線", "NLSC topo and aerial: by view or along a route"), ("底圖＋疊加圖層＋透明度", "Base map + overlay + opacity"), ("連不上自動換下一個圖源", "Automatic fallback")],
            "weather": [("按地圖右側的雲朵按鈕，免費", "Tap the cloud button on the map — free"), ("現在、3 天每 3 小時、7 天", "Now, 3 days by 3 hours, 7 days"), ("「山下預報」表示山上會更冷", "‘Valley forecast’ means colder up high"),
                        ("資料來自中央氣象署", "Data from the Central Weather Administration"), ("拿不到資料時按鈕不會出現", "The button is hidden when there’s no data")],
            "survival": [("迷路先停下來，沒把握就留在原地", "Lost? Stop, and stay put if unsure"), ("不要往下切到溪谷", "Never cut down into a valley"), ("發抖、說話不清楚：避風、換乾衣、求救", "Shivering, slurred speech: shelter, dry clothes, get help"),
                         ("高山不舒服：不要再往上", "Ill at altitude: go no higher"), ("12 種狀況都有步驟和來源，出發前先讀", "12 situations with steps and sources — read before you go")],
            "routes": [("匯入 GPX 路線（免費）", "Import GPX routes (free)"), ("路線規劃（Pro）：點起點→停靠點→終點，自動沿步道", "Route planning (Pro): tap start → stops → end; follows real trails"),
                       ("原路返回、多天過夜（南湖圈谷）", "Out & back, multi-day overnights"), ("距離、爬升、依你的速度估時間", "Distance, ascent and time at your pace"), ("隨時編輯，記錄時沿路提醒", "Edit any time; alerts while recording")],
            "offroute": [("偏離 10／20／30 公尺（預設 20）", "Alert at 10 / 20 / 30 m (default 20)"), ("持續 20 秒才提醒，GPS 差時自動放寬", "After 20 s; widens when GPS is poor"),
                         ("通知＋震動＋語音，鎖螢幕也會說", "Notification, vibration and voice, even when locked"), ("回到路線也會告訴你", "Tells you when you’re back"), ("原路折返不會誤判", "Out-and-back aware")],
            "search": [("離線搜尋近兩萬個地點", "~20,000 places offline"), ("山峰、三角點、山屋、登山口、水源", "Peaks, survey points, huts, trailheads, water"),
                       ("百岳、小百岳特別標示", "Top 100 and Little 100 highlighted"), ("輸入 WGS84／TWD97 座標", "WGS84 or TWD97 coordinates"), ("一鍵加入路線規劃", "Add to a route in one tap")],
            "safety": [("8 項出發前檢查", "8 pre-trip checks"), ("離線地圖、管制、天氣、折返時間", "Maps, closures, weather, turnaround"), ("電量、留守人、求救頁、裝備與同行", "Battery, contacts, SOS, gear and group"), ("沒做完也能出發，標黃色提醒", "Unfinished items are flagged, not blocking")],
            "guardian": [("最多 5 位，Email 必填、免費；逾時自動寄 Email", "Up to 5, email required and free; overdue alerts by email"), ("行程內容可帶路線資料＋自己補充", "Send route details plus your own notes"), ("預計下山時間、人數、裝備", "Expected return, party size, gear"), ("留守人不用裝 App、不用註冊", "Contacts need no app or account"),
                         ("定時回傳位置，一鍵延後 1 小時", "Periodic position, +1 hour in one tap"), ("Pro：用自己的手機傳簡訊給留守人（不含網址）", "Pro: text contacts from your own phone (no links)"), ("平安下山一鍵通知；不去了要按取消行程", "‘Safely down’ in one tap; cancel if you don’t go")],
            "sos": [("大字座標：WGS84、TWD97、度分秒", "Large coordinates: WGS84, TWD97, DMS"), ("一鍵 119／112／110", "One tap 119 / 112 / 110"), ("預填位置簡訊（座標、路線、人數）", "Prefilled SMS with position, route, party"), ("不需網路，附沒訊號時的做法", "Works offline, with no-signal tips")],
            "peaks": [("百岳 100、小百岳 100 兩本收集冊", "Top 100 and Little 100 books"), ("走到山頂 60 公尺內自動登頂＋語音恭喜", "Auto-tick within 60 m + voice cheer"),
                      ("以前爬過的可以手動補登", "Add past climbs manually"), ("登頂照片：拍照／相簿，雙指縮放，可不放", "Summit photos: camera/library, pinch zoom, optional"), ("分享成就卡、登頂卡", "Share achievement and summit cards")],
            "board": [("iPhone 用 Game Center；Android 用本公司排行榜，可隨時退出", "iPhone: Game Center; Android: our own board, leave any time"), ("百岳／小百岳完登數", "Top 100 / Little 100 summits"), ("累積爬升、累積里程", "Total ascent and distance"),
                      ("最快完登百岳／小百岳（天）", "Fastest finish (days)"), ("只算 GPS 驗證的登頂，公平不灌分", "GPS-verified only — fair play")],
            "trips": [("每一趟：時間、距離、爬升、高度剖面", "Every trip: time, distance, ascent, profile"), ("分享成績＋GPX、匯出 GPX", "Share stats + GPX, export GPX"),
                      ("存成路線，下次循跡", "Save as a route to follow again"), ("累積統計與年度報告", "Totals and yearly report")],
        }[cid]
        add("feature", f"{ico} {t(L, tz, te)}", li(pts), img, t(L, cz, ce))
    add("feature", t(L, "🎓 進階技巧（一）地圖", "🎓 Pro tips (1) maps"), li([
        ("空照底圖＋疊加魯地圖（透明度 50–70%）", "Aerial base + Rudy Map overlay at 50–70%"), ("國土測繪圖只下載路線兩側，省空間", "Download NLSC maps along the route only"),
        ("匯入 MBTiles 離線地圖檔；iPhone 也可加自訂 XYZ 圖源", "Import MBTiles offline maps; iPhone also takes custom XYZ sources"), ("GPX 進出：健行筆記、Strava、Garmin、隊友", "GPX in/out: hiking sites, Strava, Garmin, friends"),
        ("點地圖量距離＋方位，面向朝上更好判斷", "Tap to measure distance & bearing; heading-up helps")]), "layers", t(L, "圖層：底圖＋疊加＋透明度", "Layers: base + overlay + opacity"))
    add("text", t(L, "🎓 進階技巧（二）記錄與安全", "🎓 Pro tips (2) recording & safety"), li([
        ("座標可輸入 WGS84 或 TWD97；長按座標複製給救難人員", "Type WGS84 or TWD97; long-press to copy for rescuers"),
        ("飛航模式＋省電記錄＋收折資訊框，大幅省電", "Airplane mode + power saving + collapsed panel saves lots of battery"),
        ("預計走完會學你的步行速度，帶新手可重設", "ETA learns your pace; reset for beginners"),
        ("偏離距離：開闊稜線 10、一般步道 20、密林 30 公尺", "Alert distance: 10 m ridges, 20 m trails, 30 m forest"),
        ("排行榜只算 GPS 登頂：到山頂前先開始記錄", "Leaderboards count GPS summits only — start recording first")]))
    add("text", t(L, "🧗 情境教學", "🧗 Scenarios"), li([
        ("單日郊山：下載地圖 → 直接開始 → 循跡返回下山", "Day hike: download maps → start → backtrack down"),
        ("百岳單攻：路線＋最晚折返＋留守人，山頂自動登頂、拍照", "Single summit: route + turnaround + contacts; auto summit & photo"),
        ("多天縱走：過夜點分天、沿線下載、每晚暫停隔天繼續", "Multi-day: overnight stops, maps along route, pause & resume"),
        ("原路折返：規劃時按「原路返回」，不誤判", "Out & back: tap ‘Out & back’ — no false alerts"),
        ("覺得走錯：停下 → 看提示方向 → 循跡返回 → 必要時開求救頁", "Lost? Stop → read the banner → backtrack → SOS if needed")]))
    add("plans", t(L, "免費與 Pro", "Free vs Pro"),
        f"<div class='cmp'><div><h3>{t(L, '免費', 'Free')}</h3>" + li([
            ("登山記錄、循跡返回、偏離提醒", "Recording, backtrack, off-route alerts"), ("離線地圖、登山天氣", "Offline maps and weather"), ("出發前檢查、求救頁、留守人 Email 通報（5 位）", "Safety check, SOS, email contacts (5)"),
            ("匯入 GPX、搜尋、量距離貼齊步道", "GPX import, search, along-trail distance"), ("百岳收集、登頂照片、排行榜", "Peak collection, summit photos, leaderboards")]) +
        f"</div><div class='p'><h3>Pro ⭐</h3>" + li([
            ("無廣告", "No ads"), ("路線規劃（自己畫路線）", "Route planning"), ("用自己手機傳簡訊給留守人", "Text contacts from your phone"), ("航點照片顯示在地圖上", "Waypoint photos on map"), ("全部統計與年度報告、高度剖面", "Full stats, yearly report, elevation profile"),
            ("月訂／年訂前 7 天免費，也有終身買斷", "7-day free trial on monthly/yearly; lifetime option")]) + "</div></div>")
    add("text", t(L, "第一次使用：5 步驟", "Getting started in 5 steps"), "<ol class='big'>" + "".join(f"<li>{t(L, a, b)}</li>" for a, b in [
        ("允許定位（使用 App 時＋精確位置）", "Allow Location (While Using + Precise)"),
        ("在 Wi-Fi 下載要去的山區離線地圖", "Download offline maps on Wi-Fi"),
        ("匯入 GPX 或規劃路線（規劃是 Pro；可略過）", "Import a GPX or plan a route (planning is Pro; optional)"),
        ("設定留守人與預計下山時間", "Set emergency contacts and return time"),
        ("登山口按「開始記錄」，下山按「結束並儲存」", "Start at the trailhead; End & save when down")]) + "</ol>")
    add("cover", t(L, "安全上山，平安回家", "Hike safe, come home"),
        f'<p class="sub">{t(L, "完整說明書", "Full guide")}：<a href="{t(L, "manual.html", "manual-en.html")}">{t(L, "山徑通 使用說明書", "Trailbook User Guide")}</a></p><p class="small">{t(L, *LIC)}</p><p class="small">© 自由數位科技 Liberty Digital Technology</p>')

    out = []
    for i, (kind, title, body, img, cap) in enumerate(S):
        fig = figure(L, img, cap) if img else ""
        out.append(f'<section class="slide {kind}" data-i="{i}"><div class="in{" two" if img else ""}"><div class="txt"><h2>{title}</h2>{body}</div>{fig}</div>'
                   f'<div class="pg">{i + 1} / {len(S)}</div></section>')
    other = "slides-en.html" if L == "zh" else "slides.html"
    title = t(L, "山徑通 簡報", "Trailbook — Slides")
    scss = CSS + """
body{background:#0f1f16;overflow:hidden;height:100vh}
.deck{height:100vh;width:100vw;position:relative}
.slide{position:absolute;inset:0;display:flex;align-items:center;justify-content:center;padding:4vh 5vw;opacity:0;pointer-events:none;transition:opacity .35s, transform .35s;transform:translateX(30px);background:var(--bg)}
.slide.on{opacity:1;pointer-events:auto;transform:none}
.slide .in{width:100%;max-width:1100px;max-height:92vh}
.slide .in.two{display:grid;grid-template-columns:1fr 300px;gap:5vw;align-items:center}
.slide h2{font-size:clamp(26px,4.2vw,46px);margin:0 0 2vh;color:var(--g);line-height:1.2}
.slide ul{font-size:clamp(16px,2.2vw,24px);padding-left:1.1em;margin:0}.slide li{margin:.45em 0}
.slide ol.big{font-size:clamp(17px,2.4vw,26px)}.slide ol.big li{margin:.5em 0}
.slide .phone{max-width:min(300px,38vh)}.slide .mock .screen{min-height:calc(min(300px,38vh)*1.9)}
.slide.cover{background:linear-gradient(135deg,#123d26,#1f6f3f 55%,#3d9a62);color:#fff;text-align:center}
.slide.cover h2{color:#fff;font-size:clamp(36px,6vw,68px)}.slide.cover .sub{font-size:clamp(18px,2.6vw,28px)}.slide.cover a{color:#fff}
.slide.cover .small{opacity:.8;font-size:14px;max-width:760px;margin:10px auto}
.pill{display:grid;grid-template-columns:repeat(4,1fr);gap:2vw}
.pill div{background:#fff;border-radius:22px;padding:3vh 1.4vw;text-align:center;box-shadow:0 8px 26px rgba(20,60,35,.1)}
.pill span{font-size:clamp(34px,5vw,56px);display:block}.pill b{display:block;font-size:clamp(17px,2.2vw,24px);margin:.4em 0}.pill small{color:var(--mute);font-size:clamp(13px,1.5vw,16px)}
.cmp{display:grid;grid-template-columns:1fr 1fr;gap:3vw}.cmp>div{background:#fff;border-radius:22px;padding:3vh 2vw}.cmp .p{background:#fff8ec}
.cmp h3{margin:0 0 1vh;font-size:clamp(20px,2.6vw,30px)}.cmp ul{font-size:clamp(15px,1.9vw,21px)}
.pg{position:absolute;bottom:2.4vh;right:3vw;color:var(--mute);font-size:13px}.cover .pg{color:#cfe}
.nav{position:fixed;bottom:2vh;left:50%;transform:translateX(-50%);display:flex;gap:10px;z-index:9}
.nav button{border:0;background:rgba(0,0,0,.45);color:#fff;font-size:18px;width:44px;height:44px;border-radius:50%;cursor:pointer}
.top{position:fixed;top:12px;right:14px;z-index:9;display:flex;gap:12px}.top a{color:#fff;background:rgba(0,0,0,.4);padding:5px 12px;border-radius:99px;text-decoration:none;font-size:13px}
.prog{position:fixed;top:0;left:0;height:4px;background:#f0a500;z-index:9;transition:width .3s}
@media(max-width:760px){.slide{padding:7vh 6vw 10vh;align-items:flex-start;overflow-y:auto}.slide .in.two{grid-template-columns:1fr}.slide .phone{max-width:210px}.pill{grid-template-columns:1fr 1fr}.cmp{grid-template-columns:1fr}.slide .mock .screen{min-height:400px}}
@media print{body{overflow:visible;height:auto}.slide{position:relative;opacity:1;transform:none;height:100vh;page-break-after:always}.nav,.top,.prog{display:none}}
"""
    js = """
const S=[...document.querySelectorAll('.slide')];let i=Math.max(0,Math.min(S.length-1,(parseInt(location.hash.slice(1))||1)-1));
const bar=document.querySelector('.prog');
function go(n){i=Math.max(0,Math.min(S.length-1,n));S.forEach((s,k)=>s.classList.toggle('on',k===i));bar.style.width=((i+1)/S.length*100)+'%';history.replaceState(null,'','#'+(i+1));}
document.addEventListener('keydown',e=>{if(['ArrowRight','PageDown',' ','Enter'].includes(e.key)){go(i+1);e.preventDefault()}if(['ArrowLeft','PageUp','Backspace'].includes(e.key)){go(i-1);e.preventDefault()}if(e.key==='Home')go(0);if(e.key==='End')go(S.length-1)});
let x0=null,y0=null;document.addEventListener('touchstart',e=>{x0=e.touches[0].clientX;y0=e.touches[0].clientY},{passive:true});
document.addEventListener('touchend',e=>{if(x0===null)return;const dx=e.changedTouches[0].clientX-x0,dy=e.changedTouches[0].clientY-y0;if(Math.abs(dx)>50&&Math.abs(dx)>Math.abs(dy))go(i+(dx<0?1:-1));x0=null},{passive:true});
window.addEventListener('hashchange',()=>{const n=(parseInt(location.hash.slice(1))||1)-1;if(n!==i)go(n)});document.getElementById('p').onclick=()=>go(i-1);document.getElementById('n').onclick=()=>go(i+1);go(i);
"""
    return f"""<!DOCTYPE html><html lang="{t(L, 'zh-Hant', 'en')}"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1,viewport-fit=cover"><title>{title}</title><style>{scss}</style></head><body>
<div class="prog"></div><div class="top"><a href="{t(L, 'manual.html', 'manual-en.html')}">{t(L, '說明書', 'Guide')}</a><a href="{other}">{t(L, 'English', '中文')}</a></div>
<div class="deck">{''.join(out)}</div>
<div class="nav"><button id="p" aria-label="prev">‹</button><button id="n" aria-label="next">›</button></div>
<script>{js}</script></body></html>"""


def main():
    os.makedirs(ROOT, exist_ok=True)
    for L, suf in (("zh", ""), ("en", "-en")):
        open(os.path.join(ROOT, f"manual{suf}.html"), "w", encoding="utf-8").write(manual(L))
        open(os.path.join(ROOT, f"slides{suf}.html"), "w", encoding="utf-8").write(slides(L))
    print("ok →", os.path.abspath(ROOT))


if __name__ == "__main__":
    main()
