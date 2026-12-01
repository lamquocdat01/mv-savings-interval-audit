"""Trích text PDF trong 99 Ref/N01 → _data/N01/fulltext/<tên>.txt, đánh dấu trang '=== p.N ==='."""
import pathlib, pypdf
REF = pathlib.Path(r"D:/NEW60/99 Ref/N01"); OUT = pathlib.Path(r"D:/NEW60/_data/N01/fulltext"); OUT.mkdir(parents=True, exist_ok=True)
for p in sorted(REF.glob("*.pdf")):
    rd = pypdf.PdfReader(str(p)); txt = "".join(f"\n=== p.{i+1} ===\n" + (pg.extract_text() or "") for i, pg in enumerate(rd.pages))
    (OUT / (p.stem + ".txt")).write_text(txt, encoding="utf-8"); print(p.name, len(rd.pages), "trang", len(txt), "ký tự")
