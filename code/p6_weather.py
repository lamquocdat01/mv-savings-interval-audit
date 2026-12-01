"""N01 P6 — nhiệt độ ngày GHCN-Daily cho từng tỉnh GoiEner (như UCI: TAVG, thiếu thì (TMAX+TMIN)/2, nội suy ≤ 3 ngày).
Trạm: trạm GHCN Tây Ban Nha có tên chứa tên tỉnh lỵ (bảng CAP); nhiều trạm thì chọn trạm có tỉ lệ ngày có nhiệt độ 2015–2021 cao nhất
(chọn theo độ đầy đủ của thời tiết, không theo dữ liệu điện). Không có trạm: tỉnh bị loại khỏi fit (ghi lại).
NCEI access data service (không khoá, không email). Ghi _data/N01/goiener_weather/temp_daily_by_province.parquet + R1/goiener_weather_stations.csv."""
import io, time, pathlib, requests, pandas as pd

W = pathlib.Path(r"D:/NEW60/_data/N01/goiener_weather"); R1 = pathlib.Path(r"D:/NEW60/02 Working/N01_MV-savings-coverage-audit/R1")
CAP = {"Gipuzkoa": "SAN SEBASTIAN", "Bizkaia": "BILBAO", "Araba/Alava": "VITORIA", "Navarra": "PAMPLONA", "Madrid": "MADRID", "Huelva": "HUELVA",
       "Soria": "SORIA", "Cantabria": "SANTANDER", "Valencia/Valencia": "VALENCIA", "Burgos": "BURGOS", "La Rioja": "LOGRONO", "Guadalajara": "GUADALAJARA",
       "Sevilla": "SEVILLA", "Huesca": "HUESCA", "Alicante/Alacant": "ALICANTE", "Castellon/Castello": "CASTELLON", "Malaga": "MALAGA", "Badajoz": "BADAJOZ",
       "Toledo": "TOLEDO", "Coruna A": "A CORUNA", "Caceres": "CACERES", "Albacete": "ALBACETE", "Ciudad Real": "CIUDAD REAL", "Salamanca": "SALAMANCA",
       "Cadiz": "CADIZ", "Barcelona": "BARCELONA", "Leon": "LEON", "Lugo": "LUGO", "Zaragoza": "ZARAGOZA", "Palencia": "PALENCIA", "Tarragona": "TARRAGONA",
       "Avila": "AVILA", "Segovia": "SEGOVIA", "Murcia": "MURCIA", "Granada": "GRANADA", "Valladolid": "VALLADOLID", "Zamora": "ZAMORA",
       "Pontevedra": "PONTEVEDRA", "Cuenca": "CUENCA", "Cordoba": "CORDOBA", "Jaen": "JAEN", "Lleida": "LLEIDA", "Ourense": "OURENSE", "Almeria": "ALMERIA",
       "Asturias": "OVIEDO", "Teruel": "TERUEL", "Girona": "GIRONA"}


def stations():
    st = pd.read_fwf(W / "ghcnd-stations.txt", colspecs=[(0, 11), (12, 20), (21, 30), (31, 37), (41, 71)], names=["id", "lat", "lon", "elev", "name"])
    inv = pd.read_csv(W / "ghcnd-inventory.txt", sep=r"\s+", names=["id", "lat", "lon", "el", "y0", "y1"])
    ok = set(inv[(inv.el == "TMAX") & (inv.y0 <= 2014) & (inv.y1 >= 2022) & inv.id.str.startswith("SP")].id)
    return st[st.id.isin(ok)]


def fetch(sid):
    p = W / f"ghcnd_{sid}_2014_2022.csv"
    if not p.exists():
        r = requests.get("https://www.ncei.noaa.gov/access/services/data/v1", params=dict(dataset="daily-summaries", stations=sid, startDate="2014-01-01",
                         endDate="2022-12-31", dataTypes="TAVG,TMAX,TMIN", format="csv", units="metric"), timeout=120)
        r.raise_for_status(); p.write_bytes(r.content); time.sleep(1)
    t = pd.read_csv(p, parse_dates=["DATE"]).set_index("DATE")
    for c in ("TAVG", "TMAX", "TMIN"):
        if c not in t: t[c] = float("nan")
    tav = t.TAVG.fillna((t.TMAX + t.TMIN) / 2).reindex(pd.date_range("2014-01-01", "2022-12-31"))
    return tav


if __name__ == "__main__":
    st = stations(); out, rows = {}, []
    for prov, cap in CAP.items():
        cand = st[st.name.str.upper().str.contains(cap, regex=False)]
        if len(cand) == 0: rows.append(dict(province=prov, capital=cap, station="", note="không có trạm GHCN 2014–2022 → loại khỏi fit")); continue
        best = None
        for c in cand.itertuples():
            try: s = fetch(c.id)
            except Exception as e: rows.append(dict(province=prov, capital=cap, station=c.id, note=f"lỗi tải {str(e)[:60]}")); continue
            cov = float(s.loc["2015":"2021"].notna().mean())
            if best is None or cov > best[1]: best = (c, cov, s)
        if best is None: continue
        c, cov, s = best; s2 = s.interpolate(limit=3, limit_area="inside")
        out[prov] = s2
        rows.append(dict(province=prov, capital=cap, station=c.id, station_name=c.name.strip(), lat=c.lat, lon=c.lon, n_candidates=len(cand),
                         coverage_2015_2021=round(cov, 4), missing_after_interp_2015_2021=int(s2.loc["2015":"2021"].isna().sum()), note=""))
        print(prov, c.id, c.name.strip(), round(cov, 3))
    pd.DataFrame(out).to_parquet(W / "temp_daily_by_province.parquet"); pd.DataFrame(rows).to_csv(R1 / "goiener_weather_stations.csv", index=False)
