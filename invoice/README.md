# 統一發票中獎號碼（iOS／Android／網站共用）

- 資料：`https://ldigi-tw.github.io/invoice/prizes.json`
- 來源：財政部電子發票整合服務平台 RSS `https://invoice.etax.nat.gov.tw/invoice.xml`
- 程式：`tools/invoice_build.py`；排程：`.github/workflows/invoice.yml`（每天一次；單月 25、26 日台灣時間 13:00–20:59 每 15 分鐘）。也可以在 Actions 頁手動執行。
- 號碼格式不對時整次不寫入；內容沒變不會產生 commit。最多保留 12 期。

## 格式
```json
{"v":1,"status":"success","updated":"2026-12-08T16:30:00Z","source":"…","data":[
 {"id":"11509","period":"115年09-10月","period_en":"Sep–Oct 2026","year":2026,"months":[9,10],
  "draw_date":"2026-11-25","redeem_from":"2026-12-06","redeem_to":"2027-03-05",
  "super_prize":"12345678","special_prize":"12345678","first_prize":"12345678,12345678,12345678","add_six_prize":""}
]}
```
- `data` 由新到舊。`super_prize`＝特別獎（1,000 萬）、`special_prize`＝特獎（200 萬）、`first_prize`＝頭獎（逗號分隔）、`add_six_prize`＝增開六獎（末 3 碼，逗號分隔；沒有就是空字串）。
- 欄位名稱跟舊的 `invoice.ldigi.com.tw/api.php?api=1` 相同（`status`、`data[].period／super_prize／special_prize／first_prize／add_six_prize`），App 換網址就能讀；新增的欄位可以不用。
- App 端：每次打開就讀，讀不到用手機快取；`months[0]`（1、3、5、7、9、11）可用來決定期別顏色。
