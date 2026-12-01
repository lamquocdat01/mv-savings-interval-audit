"""N01 P3 Việc 1 — dựng lit/refs.bib cho bản thảo (metadata OpenAlex; kiểm độc lập bằng verify_refs.py qua Crossref/DataCite).
Bỏ khỏi bib các bài chỉ có tựa (không abstract, chưa đọc): Xiao 2026, Chen 2025, Afroz 2021, Saloux 2024, Granderson 2026, Grillone 2020, Rouchier 2018, bản arXiv trùng của CWZ.
Hậu xử lý: escape & trong title/journal, giữ chữ hoa của tựa bằng {{…}}, đổi ngoặc kép/gạch nối Unicode sang dạng LaTeX."""
import re
import p0_refs_build as B

DOIS = [
 # M&V, uncertainty, đối thủ
 "10.1016/j.enbuild.2019.03.041", "10.48550/arxiv.2607.25382", "10.3390/en15103534", "10.2139/ssrn.5333168", "10.1016/j.enbuild.2018.04.005",
 "10.1080/10789669.2000.10391247", "10.1016/j.energy.2014.01.074", "10.1016/j.apenergy.2015.01.026", "10.1016/j.apenergy.2016.04.049",
 "10.20357/b7hs42", "10.20357/b71w20", "10.3390/en14051481", "10.1109/tsg.2011.2145010",
 # Applied Energy 2024–2026 (đã đọc abstract)
 "10.1016/j.apenergy.2026.127784", "10.1016/j.apenergy.2025.125883", "10.1016/j.apenergy.2026.129059", "10.1016/j.apenergy.2024.123456", "10.1016/j.apenergy.2025.127348",
 # thống kê
 "10.2307/1913610", "10.2307/2297912", "10.1080/01621459.1927.10502953", "10.1080/01621459.1972.10481224", "10.1198/016214506000001437",
 "10.1007/b106715", "10.1080/01621459.2017.1307116", "10.1214/23-aos2276", "10.1080/01621459.2021.1920957", "10.1088/1361-6501/aebdbc",
 # dữ liệu
 "10.1038/s41597-020-00712-x",
]
B.YEAR_FIX["10.1016/j.apenergy.2026.129059"] = 2027  # Crossref issued 2027 (verify_refs 30-11)

STANDARDS_EN = [
    "@techreport{ashrae2023g14,\n  title = {ASHRAE Guideline 14-2023: Measurement of Energy, Demand, and Water Savings},\n  institution = {ASHRAE},\n  year = {2023},\n"
    "  url = {https://www.ashrae.org/technical-resources/standards-and-guidelines}\n}",
    "@techreport{evo2022ipmvp,\n  title = {International Performance Measurement and Verification Protocol (IPMVP) Core Concepts},\n  institution = {Efficiency Valuation Organization},\n"
    "  year = {2022},\n  url = {https://evo-world.org/en/products-services-mainmenu-en/protocols/ipmvp}\n}",
]
EXTRA = [
    "@misc{uci2015electricity,\n  title = {ElectricityLoadDiagrams20112014},\n  author = {Trindade, Artur},\n  howpublished = {UCI Machine Learning Repository},\n  year = {2015},\n  doi = {10.24432/C58C86}\n}",
    "@techreport{koran2017uncertainty,\n  title = {Uncertainty Approaches and Analyses for Regression Models and ECAM},\n  author = {Koran, William E.},\n  institution = {Bonneville Power Administration},\n  year = {2017},\n"
    "  url = {https://www.bpa.gov/EE/Utility/research-archive/Documents/Evaluation/UncertaintyMethodsComparisonsFinal.pdf}\n}",
    "@misc{noaa_ghcnd,\n  title = {Global Historical Climatology Network -- Daily (GHCN-Daily), station PO000008535 (Lisboa Geofisica)},\n  author = {{NOAA National Centers for Environmental Information}},\n"
    "  year = {2026},\n  url = {https://www.ncei.noaa.gov/access/services/data/v1},\n  note = {Accessed 30 November 2026}\n}",
    "@misc{bdg2repo,\n  title = {Building Data Genome Project 2 data repository},\n  author = {{BUDS Lab}},\n  year = {2020},\n  url = {https://github.com/buds-lab/building-data-genome-project-2},\n"
    "  note = {Accessed 30 November 2026}\n}",
]


def latexify(txt):
    def fix_title(m):
        t = m.group(1).replace("&", r"\&").replace("“", "``").replace("”", "''").replace("–", "--").replace("—", "---")
        return "  title = {{" + t + "}},"
    txt = re.sub(r"^  title = \{(.*)\},$", fix_title, txt, flags=re.M)
    txt = re.sub(r"^  journal = \{(.*)\},$", lambda m: "  journal = {" + m.group(1).replace("&", r"\&") + "},", txt, flags=re.M)
    return fix_pages(txt)


def fix_pages(txt):
    """P3b: số trang lặp (article number) "703--703" → "703"."""
    return re.sub(r"^  pages = \{(\w+)--\1\},$", r"  pages = {\1},", txt, flags=re.M)


def main():
    out = []
    for d in DOIS:
        w = B.api(f"https://api.openalex.org/works/doi:{d}")
        if not w: print("NOT_FOUND", d); continue
        e, doi = B.entry(w); out.append(e)
    out += STANDARDS_EN + EXTRA
    (B.LIT / "refs.bib").write_text(latexify("\n\n".join(out) + "\n"), encoding="utf-8")
    print("entries:", len(out))


if __name__ == "__main__":
    import sys
    if "--fix-pages-only" in sys.argv:  # P3b: sửa refs.bib tại chỗ, không gọi API
        f = B.LIT / "refs.bib"; f.write_text(fix_pages(f.read_text(encoding="utf-8")), encoding="utf-8"); print("pages fixed")
    else:
        main()
