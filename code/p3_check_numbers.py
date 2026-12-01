"""N01 P3 Việc 4 — tự kiểm main.tex. Ghi P3/selfcheck_paper.json và in tóm tắt.
(1) số gõ tay trong Abstract + Results (ngoài \\nm{}, \\ref, \\cite, \\label, tên file, hằng số thiết kế whitelist);
(2) từ cấm; (3) câu > 35 từ; (4) dẫn nội bộ (P0/P1/CP/đường dẫn); (5) số từ, abstract, highlights; (6) \\cite ↔ bib; (7) macro \\nm không tồn tại."""
import re, json, pathlib
PAPER = pathlib.Path(r"D:/NEW60/02 Working/N01_MV-savings-coverage-audit/P3/paper")
tex = (PAPER / "main.tex").read_text(encoding="utf-8")
nums = (PAPER / "numbers.tex").read_text(encoding="utf-8")
bib = (PAPER.parent.parent / "lit" / "refs.bib").read_text(encoding="utf-8")
defined = set(re.findall(r"\\csname nm@(.+?)\\endcsname", nums))
res = {}

def strip_cmds(t):
    t = re.sub(r"(?<!\\)%.*", "", t)
    t = re.sub(r"\\nm\{[^}]*\}", " NUM ", t)
    t = re.sub(r"\\(ref|cite|label|includegraphics|input|bibliography|bibliographystyle|graphicspath|journal|biboptions|todo)(\[[^]]*\])?\{[^}]*\}", " ", t)
    t = re.sub(r"\\begin\{[^}]*\}(\{[^}]*\})*|\\end\{[^}]*\}", " ", t)
    return t

def section(t, start, end):
    i = t.find(start); j = t.find(end, i + 1)
    return t[i:j] if i >= 0 else ""

WHITELIST = {"95", "12", "3", "6", "2016", "2017", "2018", "2019", "2020", "2022", "2011", "2012", "2013", "2014", "2", "14", "1", "4", "0", "20", "30", "50", "90", "98", "70", "15", "10", "5", "24",
             "11", "0.5", "10,000", "2,000", "1/4", "0.95", "85", "100"}
abstract = section(tex, "\\begin{abstract}", "\\end{abstract}")
results = section(tex, "\\section{Results}", "\\section{Discussion}")
hand = []
for name, part in (("abstract", abstract), ("results", results)):
    t = strip_cmds(part)
    t = re.sub(r"\\(sub)?section\{[^}]*\}|AR\(1\)|Guideline~14|Guideline 14|ASHRAE-14|RQ\d|H\d b?|H3b|Fig\.~?|Table~?|Project~2|L2\$'\$|L[12]|\$[^$]*\$", " ", t)
    for m in re.finditer(r"(?<![A-Za-z])\d+(?:[.,]\d+)?", t):
        if m.group(0) not in WHITELIST:
            hand.append(dict(part=name, token=m.group(0), context=t[max(0, m.start() - 40):m.end() + 20].replace("\n", " ")))
res["handtyped_numbers"] = hand
BANNED = [r"\bfirst\b", r"true savings are zero", r"intervals are wrong", r"better fit[^.]*lower coverage", r"fit tốt"]
body = re.sub(r"(?<!\\)%.*", "", tex)
res["banned"] = [dict(pattern=b, hits=[body[max(0, m.start() - 30):m.end() + 30].replace("\n", " ") for m in re.finditer(b, body, flags=re.I)]) for b in BANNED]
res["banned"] = [b for b in res["banned"] if b["hits"]]
# câu dài: tách theo dòng nguồn (mỗi câu một dòng trong file) rồi theo dấu chấm
plain = re.sub(r"\\nm\{[^}]*\}", "X", body)
plain = re.sub(r"\\(cite|ref|label)\{[^}]*\}", "", plain)
plain = section(plain, "\\begin{abstract}", "\\appendix")
long_s = []
for line in plain.split("\n"):
    if line.strip().startswith(("\\begin", "\\end", "\\input", "\\includegraphics", "\\caption", "&", "\\toprule", "\\bottomrule", "\\midrule")): continue
    for snt in re.split(r"(?<=[.!?])\s+(?=[A-Z(\\])", line):
        words = re.findall(r"[A-Za-z0-9][A-Za-z0-9\-–'/]*", re.sub(r"\\[a-zA-Z]+", " ", snt))
        if len(words) > 35: long_s.append(dict(n_words=len(words), text=snt[:160]))
res["long_sentences"] = long_s
res["internal_refs"] = [m.group(0) for m in re.finditer(r"\b(P[0-3]\b|CP[0-2]\b|numbers\.json|_data|02 Working|prereg\\)", re.sub(r"\\input\{[^}]*\}|\\bibliography\{[^}]*\}|\\graphicspath\{.*\}", "", body))]
# số từ
def words_of(t):
    t = re.sub(r"\\nm\{[^}]*\}", "N", t); t = re.sub(r"\\(cite|ref|label|input|includegraphics)\{[^}]*\}", "", t); t = re.sub(r"\\[a-zA-Z]+\*?", " ", t)
    return len(re.findall(r"[A-Za-z0-9]+(?:[-'][A-Za-z0-9]+)*", t))
main_body = section(body, "\\section{Introduction}", "\\appendix")
tabs = sum(words_of((PAPER / f).read_text(encoding="utf-8")) for f in ("tab_data.tex", "tab_hyp.tex", "tab_sens.tex", "tab_compare.tex", "tab_sites.tex", "tab_r2.tex", "tab_models.tex", "tab_repl.tex"))
bbl = (PAPER / "main.bbl").read_text(encoding="utf-8") if (PAPER / "main.bbl").exists() else ""
res["words"] = dict(abstract=words_of(abstract), body_intro_to_conclusion=words_of(main_body), references=words_of(bbl), tables=tabs)
hl = re.findall(r"\\item (.+)", section(body, "\\begin{highlights}", "\\end{highlights}"))
res["highlights"] = [dict(text=h, chars=len(h.replace("\\%", "%"))) for h in hl]
res["keywords"] = len(re.findall(r"\\sep", section(body, "\\begin{keyword}", "\\end{keyword}"))) + 1
res["figures"] = len(re.findall(r"\\begin\{figure", body)); res["tables"] = len(re.findall(r"\\input\{tab_", body)) + len(re.findall(r"\\begin\{table", body))
cites = set(k.strip() for c in re.findall(r"\\cite\{([^}]*)\}", body) for k in c.split(","))
keys = set(re.findall(r"^@\w+\{([^,]+),", bib, flags=re.M))
for f in ("tab_compare.tex",): cites |= set(k.strip() for c in re.findall(r"\\cite\{([^}]*)\}", (PAPER / f).read_text(encoding="utf-8")) for k in c.split(","))
res["cite_missing_in_bib"] = sorted(cites - keys); res["bib_not_cited"] = sorted(keys - cites); res["n_refs"] = len(keys)
used = set(re.findall(r"\\nm\{([^}]*)\}", tex)); [used.update(re.findall(r"\\nm\{([^}]*)\}", (PAPER / f).read_text(encoding="utf-8"))) for f in ("tab_data.tex", "tab_hyp.tex", "tab_sens.tex", "tab_compare.tex", "tab_sites.tex", "tab_r2.tex", "tab_models.tex", "tab_repl.tex")]
res["undefined_macros"] = sorted(used - defined); res["n_macros_used"] = len(used)
json.dump(res, open(PAPER.parent / "selfcheck_paper.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
print("số gõ tay (abstract+results):", len(hand), [h["token"] for h in hand])
print("từ cấm:", [(b["pattern"], len(b["hits"])) for b in res["banned"]])
print("câu > 35 từ:", len(long_s)); [print("  ", l["n_words"], l["text"]) for l in long_s]
print("dẫn nội bộ:", res["internal_refs"])
print("từ:", res["words"], "| highlights:", [h["chars"] for h in res["highlights"]], "| keywords:", res["keywords"], "| hình:", res["figures"], "| bảng:", res["tables"])
print("cite thiếu bib:", res["cite_missing_in_bib"], "| bib không được trích:", res["bib_not_cited"], "| số ref:", res["n_refs"])
print("macro không định nghĩa:", res["undefined_macros"], "| macro dùng:", res["n_macros_used"])
