"""N01 P0 Việc 1 — khoá chia site. Chỉ đọc metadata.csv + missing.csv (không mở chuỗi điện)."""
import pandas as pd, hashlib, datetime, pathlib
BDG = pathlib.Path(r"D:/NEW60/_data/verify/bdg2"); P0 = pathlib.Path(r"D:/NEW60/02 Working/N01_MV-savings-coverage-audit/P0")
S0SITES = {"Bear", "Eagle", "Fox", "Hog", "Moose", "Peacock", "Rat", "Robin", "Wolf"}  # site có toà trong s0/intervals_ext.csv
meta = pd.read_csv(BDG / "metadata.csv"); mf = pd.read_csv(BDG / "missing.csv", index_col=0).iloc[:, 0]
meta["elec"] = meta.building_id.isin(mf.index)
meta["mf"] = meta.building_id.map(mf)
g = meta.groupby("site_id")
t = pd.DataFrame({"n_buildings_meta": g.size(), "n_elec_meters": g.elec.sum(),
                  "n_elec_missing_le_1pct": g.mf.apply(lambda s: int((s <= 0.01).sum())),
                  "n_elec_missing_le_5pct": g.mf.apply(lambda s: int((s <= 0.05).sum())),
                  "timezone": g.timezone.first()}).reset_index()
t["role"] = ["kham_pha" if s in S0SITES else "giu_kin" for s in t.site_id]
t["note"] = ["Lamb: chuỗi điện đã được đọc ở S0 chỉ để áp luật chuỗi hằng (75 toà đều bị loại), chưa fit mô hình nào" if s == "Lamb" else "" for s in t.site_id]
f = P0 / "SITE_SPLIT_N01.csv"; t.to_csv(f, index=False)
h = hashlib.sha256(f.read_bytes()).hexdigest()
(P0 / "SITE_SPLIT_N01.sha256").write_text(f"{h}  SITE_SPLIT_N01.csv\n{datetime.datetime.now().astimezone().isoformat(timespec='seconds')}\n", encoding="utf-8")
print(t.to_string()); print(h)
