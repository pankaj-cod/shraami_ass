"""Build docs/*.pdf from HTML with headless Chrome, which shapes Hindi text correctly.

Chrome can keep running after it has written the file, so we wait for the file and then stop it.
"""
import html
import json
import os
import re
import subprocess
import tempfile
import time
from pathlib import Path

from voice_agent import config

CHROME = os.getenv("CHROME", "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome")


def fill_in(page: str) -> str:
    """Put real output from results/ into the page, so the report cannot disagree with the last run."""
    def include(m: re.Match) -> str:
        lines = (config.ROOT / m[1]).read_text(encoding="utf-8").strip().splitlines()
        width = int(m[2] or 10_000)
        return html.escape("\n".join(l if len(l) <= width else l[:width].rstrip() + " ..." for l in lines), quote=False)

    def read(path: str):
        return json.loads((config.ROOT / path).read_text(encoding="utf-8"))

    call = read("results/mongo_call_document.json")
    call["transcript"] = call["transcript"][-4:]
    call["extracted"] = [e for e in call["extracted"] if e["read_by"] == "rag"]
    compact = lambda v: "[\n    " + ",\n    ".join(json.dumps(x, ensure_ascii=False) for x in v) + "\n  ]" if isinstance(v, list) else json.dumps(v, ensure_ascii=False)
    rows = [re.split(r"\s{2,}", line) for line in (config.ROOT / "results/schedule_by_technician.txt").read_text(encoding="utf-8").splitlines()]
    cells = lambda tag, row: "<tr>" + "".join(f"<{tag}>{html.escape(c, quote=False)}</{tag}>" for c in row) + "</tr>"
    sample = json.loads((config.ROOT / "finetune" / "samples.jsonl").read_text(encoding="utf-8").splitlines()[6])["messages"]
    parts = {
        "human": "\n".join(f"P{c['priority']}  visit {c['visit_id']:<2} {c['customer']:7} {c['action']:15} {c['handoffs'][0]['reason']}"
                           for c in read("results/mongo_human_cases.json")),
        "mongo": "{\n" + ",\n".join(f'  "{k}": {compact(v)}' for k, v in call.items()) + "\n}",
        "jsonl": "\n".join(f"{m['role']}: {m['content']}" for m in sample[1:]),
    }
    # Show the question, the outcome and the best similarity score only.
    parts["rag"] = "\n".join(re.sub(r"\s+retrieved=\[\['[^']+', ([\d.]+)\].*", r"  (best score \1)", line)
                             for line in (config.ROOT / "results/rag_check.txt").read_text(encoding="utf-8").splitlines())
    page = page.replace("<!--schedule-->", f"<table><thead>{cells('th', rows[0])}</thead>{''.join(cells('td', r) for r in rows[2:])}</table>")
    page = re.sub(r"<!--include (\S+)(?: cut=(\d+))?-->", include, page)
    return re.sub(r"<!--(human|mongo|jsonl|rag)-->", lambda m: html.escape(parts[m[1]], quote=False), page)


def render(name: str) -> None:
    template, target = config.ROOT / "docs" / "src" / f"{name}.html", config.ROOT / "docs" / f"{name}.pdf"
    target.unlink(missing_ok=True)
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as profile:
        source = Path(profile) / f"{name}.html"
        source.write_text(fill_in(template.read_text(encoding="utf-8")), encoding="utf-8")
        chrome = subprocess.Popen([CHROME, "--headless=new", "--disable-gpu", "--no-first-run", "--no-pdf-header-footer",
                                   f"--user-data-dir={profile}", f"--print-to-pdf={target}", source.as_uri()],
                                  stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        for _ in range(120):
            if target.exists() and target.read_bytes().rstrip().endswith(b"%%EOF"):
                break
            time.sleep(0.5)
        chrome.terminate()
        chrome.wait(timeout=10)
    if not target.exists():
        raise SystemExit(f"Chrome did not write {target}")
    print(f"Wrote {target.relative_to(config.ROOT)}")


if __name__ == "__main__":
    for page in ("integration_design", "build_report"):
        render(page)
