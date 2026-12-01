"""P3c (bản v3): như p3_unread.py, thêm 4 mục mới (abstract only, P3/explore_r2/refs_r2_abstracts.json). Liệt kê mọi câu trong main.tex trích nguồn chưa đọc toàn văn, kèm mức đã đọc → P3/CLAIMS_ON_UNREAD.md"""
import re, pathlib
P3 = pathlib.Path(r"D:/NEW60/02 Working/N01_MV-savings-coverage-audit/P3")
STATUS = {
 "touzani2019evaluation": "full text", "gondian2026validation": "full text", "rouchier2022bayesian": "full text", "miller2020the": "full text (arXiv v4)",
 "chernozhukov2021an": "full text (arXiv version, read at Pha 3b)", "bdg2repo": "repository files read", "uci2015electricity": "dataset page", "noaa_ghcnd": "data service",
 "zou2026demonstrating": "abstract only", "fernandes2020detecting": "abstract only", "earni2020nonroutine": "abstract only", "roth2021uncertainty": "abstract only",
 "manfren2025tracking": "abstract only", "lee2024an": "abstract only", "zhang2026calibration": "abstract only", "kumar2027calibrated": "abstract only", "song2026conformal": "abstract only",
 "lei2018distributionfree": "not read (statement is the standard result stated in its abstract)", "barber2023conformal": "not read (topic stated in title/abstract)",
 "vovk2005algorithmic": "not read (book; standard reference)", "newey1994automatic": "not read (title: automatic lag selection)", "newey1987a": "not read (estimator as described in Gondian 2026 p.7)",
 "reddy2000uncertainty": "not read (formula as described in Gondian 2026 p.7 and Touzani 2019 p.7)", "ashrae2023g14": "not read (secondary: Gondian 2026, Touzani 2019)",
 "evo2022ipmvp": "not read (cited for the term avoided energy use / Option C)", "koran2017uncertainty": "not read (secondary: Touzani 2019 p.3)",
 "lindelof2018bayesian": "not read (title only; mentioned by Gondian 2026 p.3)", "rouchier2025bayesian": "not read (title + description in Gondian 2026 p.8–9)",
 "granderson2014development": "not read (secondary: Touzani 2019 p.10)", "granderson2015automated": "not read (secondary: Touzani 2019 p.10)",
 "granderson2016accuracy": "not read (secondary: Touzani 2019 p.4, p.10)", "mathieu2011quantifying": "not read (secondary: Touzani 2019 p.4)",
 "dunn2023distributionfree": "abstract only (refs_r2_abstracts.json)", "lee2026distributionfree": "abstract only (refs_r2_abstracts.json)",
 "grillone2020review": "abstract only (refs_r2_abstracts.json)", "miller2020ashrae": "abstract only (refs_r2_abstracts.json)",
 "wilson1927probable": "not read (standard interval formula)", "winkler1972a": "not read (interval score; Gondian 2026 p.16)", "gneiting2007strictly": "not read (title: proper scoring rules)",
}
tex = (P3 / "paper" / "main.tex").read_text(encoding="utf-8") + (P3 / "paper" / "tab_compare.tex").read_text(encoding="utf-8") + (P3 / "paper" / "tab_r2.tex").read_text(encoding="utf-8")
sents = [s.strip() for line in tex.split("\n") for s in re.split(r"(?<=[.])\s+(?=[A-Z])", line) if "\\cite{" in s]
rows = []
for s in sents:
    for c in re.findall(r"\\cite\{([^}]*)\}", s):
        for k in c.split(","):
            k = k.strip(); st = STATUS.get(k, "UNKNOWN")
            if not st.startswith(("full text", "repository", "dataset", "data service")):
                rows.append(f"| `{k}` | {st} | {s[:230].replace('|', '/')} |")
out = ["# CLAIMS ON UNREAD — câu trong bản thảo dựa trên nguồn chưa đọc toàn văn (P3c N01, bản v3, 01-12-2026)",
       "Sinh bởi `code\p3c_unread.py` từ `P3\paper\main.tex` + `tab_compare.tex`.",
       "- **abstract only:** câu chỉ nói điều abstract nói.",
       "- **not read:** câu chỉ dùng tựa, hoặc mô tả thứ cấp có trang từ bài đã đọc (Touzani 2019, Gondian 2026).",
       "", "| Khoá | Mức đã đọc | Câu |", "|---|---|---|"] + sorted(set(rows))
(P3 / "CLAIMS_ON_UNREAD.md").write_text("\n".join(out) + "\n", encoding="utf-8")
print(len(set(rows)), "dòng"); print([k for k in STATUS if k not in tex])
