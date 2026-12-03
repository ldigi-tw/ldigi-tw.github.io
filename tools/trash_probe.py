#!/usr/bin/env python3
"""暫時用：印出各縣市垃圾車開放資料的欄位與前幾筆（確認格式後刪除）"""
import io, json, sys, urllib.request, zipfile
UA = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) Chrome/130.0 Safari/537.36"}
SRC = {
 "taipei": "https://data.taipei/api/dataset/6bb3304b-4f46-4bb0-8cd1-60c66dcd1cae/resource/a6e90031-7ec4-4089-afb5-361a4efe7202/download",
 "ntpc_route": "https://data.ntpc.gov.tw/api/datasets/edc3ad26-8ae7-4916-a00b-bc6048d19bf8/csv/file",
 "taichung_json": "https://newdatacenter.taichung.gov.tw/api/v1/no-auth/resource.download?rid=68d1a87f-7baa-4b50-8408-c36a3a7eda68",
 "kaohsiung_sanmin": "https://openapi.kcg.gov.tw/Api/Service/Get/7ce09ffa-17e1-4f1a-ab72-3d55ca95b2e5",
 "hsinchu": "https://7966.hccg.gov.tw/WEB/_IMP/API/CleanWeb/SummaryCsvForOpenData/City/hcc",
 "keelung": "https://opendata-kl.askeycloud.com/route_klepb.csv",
 "yilan": "https://opendata.ilepb.gov.tw/ILEPB04004?media=file",
 "tainan_gps": "https://soa.tainan.gov.tw/Api/Service/Get/2c8a70d5-06f2-4353-9e92-c40d33bcd969",
 "ntpc_gps": "https://data.ntpc.gov.tw/api/datasets/28ab4122-60e1-4065-98e5-abccb69aaca6/csv/file",
 "taichung_gps": "https://newdatacenter.taichung.gov.tw/api/v1/no-auth/resource.download?rid=c923ad20-2ec6-43b9-b3ab-54527e99f7bc",
 "kaohsiung_gps": "https://openapi.kcg.gov.tw/Api/Service/Get/aaf4ce4b-4ca8-43de-bfaf-6dc97e89cac0",
 "kaohsiung_eta": "https://openapi.kcg.gov.tw/Api/Service/Get/14fe516d-ac62-4905-9325-70daae7616bd",
}
def dec(b):
    for e in ("utf-8-sig", "big5", "cp950"):
        try: return b.decode(e)
        except Exception: pass
    return b.decode("utf-8", "ignore")
for k, u in SRC.items():
    print("=" * 30, k, u)
    try:
        with urllib.request.urlopen(urllib.request.Request(u, headers=UA), timeout=60) as r:
            b = r.read(); print("status", r.status, "type", r.headers.get("Content-Type"), "bytes", len(b))
        if b[:2] == b"PK":
            z = zipfile.ZipFile(io.BytesIO(b)); print("zip", z.namelist()); b = z.read(z.namelist()[0])
        t = dec(b)
        print(t[:1500])
        print("... lines:", t.count("\n"))
    except Exception as e:
        print("ERR", e)
