r"""Open the report in Microsoft Word, update the contents, figure and table lists, save and export the PDF.

Run:  python docs/build/finalize_report.py [page-image-folder]
Needs Microsoft Word and pywin32 (and PyMuPDF for page images).
"""
import sys
from pathlib import Path

import win32com.client

DOCX = Path(__file__).resolve().parents[3] / "outputs" / "SE_Lab_Eval_2" / "SE_Project_Report_Security_Log_Analyzer.docx"
PDF = DOCX.with_suffix(".pdf")

word = win32com.client.DispatchEx("Word.Application")
word.Visible = False
word.DisplayAlerts = 0
try:
    doc = word.Documents.Open(str(DOCX))
    for _ in range(2):  # the second pass fixes page numbers that moved when the lists were filled in
        doc.Fields.Update()
        for toc in doc.TablesOfContents:
            toc.Update()
        for tof in doc.TablesOfFigures:
            tof.Update()
    pages = doc.ComputeStatistics(2)
    doc.Save()
    doc.ExportAsFixedFormat(str(PDF), 17)
    doc.Close(False)
finally:
    word.Quit()
print(f"updated {DOCX.name}: {pages} pages; exported {PDF.name}")

if len(sys.argv) > 1:
    import fitz
    out = Path(sys.argv[1])
    out.mkdir(parents=True, exist_ok=True)
    for old in out.glob("page-*.png"):
        old.unlink()
    with fitz.open(PDF) as pdf:
        for i, page in enumerate(pdf, start=1):
            page.get_pixmap(dpi=50).save(out / f"page-{i:02d}.png")
    print("page images in", out)
