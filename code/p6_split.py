"""N01 P6 Việc 1.1 — chia GoiEner theo tỉnh, CHỈ từ metadata (chưa đọc chuỗi giờ).
Quy tắc (D0/DATASET_SCAN_N01.md mục 2): tên tỉnh viết thường, bỏ dấu → SHA-256; ký tự hex thứ k thuộc {0–7} → giữ kín, còn lại khám phá.
Bắt đầu k = 0; nếu một phần có < 3 tỉnh có điểm NR thì thử k + 1. Ghi mọi lần thử. Điểm không có tỉnh: loại (ghi số).
Ghi R1/GOIENER_SPLIT.csv (theo điểm), R1/GOIENER_SPLIT_provinces.csv, R1/GOIENER_SPLIT_attempts.csv."""
import hashlib, unicodedata, pathlib, pandas as pd

META = pathlib.Path(r"D:/NEW60/_data/N01/N01_candidates/goiener/metadata_v1.csv"); R1 = pathlib.Path(r"D:/NEW60/02 Working/N01_MV-savings-coverage-audit/R1")
NO_SELF = {"", "0", "00"}  # mã self_consumption_type coi là "không tự tiêu thụ"


def norm(s):
    return "".join(c for c in unicodedata.normalize("NFKD", str(s).strip().lower()) if not unicodedata.combining(c))


def population(m):
    cn = m.cnae.fillna("").str.strip()
    return pd.Series(["NA" if cn.iloc[i] == "" else ("HH" if cn.iloc[i][:2] == "98" else "NR") for i in range(len(m))], index=m.index)


if __name__ == "__main__":
    m = pd.read_csv(META, dtype=str); R1.mkdir(exist_ok=True)
    m["population"] = population(m)
    sc = m.self_consumption_type.fillna("").str.strip()
    m["self_gen"] = ~sc.isin(NO_SELF); m["self_nonempty_literal"] = sc != ""
    prov = m.dropna(subset=["province"]).groupby("province").agg(n=("user", "size"), n_NR=("population", lambda s: int((s == "NR").sum()))).reset_index()
    prov["key"] = prov.province.map(norm); prov["sha256"] = prov.key.map(lambda k: hashlib.sha256(k.encode("utf-8")).hexdigest())
    att = []
    for k in range(64):
        role = prov.sha256.str[k].map(lambda c: "giu_kin" if c in "01234567" else "kham_pha")
        nh = int(((role == "giu_kin") & (prov.n_NR > 0)).sum()); ne = int(((role == "kham_pha") & (prov.n_NR > 0)).sum())
        ok = nh >= 3 and ne >= 3
        att.append(dict(k=k, provinces_NR_giu_kin=nh, provinces_NR_kham_pha=ne, ok=ok))
        if ok: prov["role"] = role; prov["hex_digit_used"] = k; break
    pd.DataFrame(att).to_csv(R1 / "GOIENER_SPLIT_attempts.csv", index=False)
    prov.to_csv(R1 / "GOIENER_SPLIT_provinces.csv", index=False)
    m = m.merge(prov[["province", "role"]], on="province", how="left"); m["role"] = m.role.fillna("excluded_no_province")
    m[["user", "province", "population", "self_gen", "self_nonempty_literal", "role"]].to_csv(R1 / "GOIENER_SPLIT.csv", index=False)
    print(pd.DataFrame(att).to_string(index=False))
    print(prov.sort_values("n", ascending=False)[["province", "n", "n_NR", "role"]].head(12).to_string(index=False))
    print(m.groupby(["role", "population"]).size().unstack(fill_value=0).to_string())
