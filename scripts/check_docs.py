"""Check inline local Markdown links, images and section anchors offline."""
from pathlib import Path
import re
from urllib.parse import unquote, urlsplit

ROOT = Path(__file__).resolve().parents[1]


def anchors(path):
    text = path.read_text(encoding="utf-8")
    ids = set(re.findall(r'<a id="([^"]+)"', text))
    for heading in re.findall(r"^#+ (.+)$", text, re.MULTILINE):
        ids.add(re.sub(r"[^\w -]", "", heading.lower()).replace(" ", "-"))
    return ids


def check():
    errors = []
    count = 0
    for doc in sorted([*ROOT.glob("*.md"), *(ROOT / "docs").rglob("*.md")]):
        for line_no, line in enumerate(doc.read_text(encoding="utf-8").splitlines(), 1):
            for href in re.findall(r"\]\(([^()\s]+)\)", line):
                url = urlsplit(href)
                if url.scheme or url.netloc:
                    continue
                count += 1
                path = (doc.parent / unquote(url.path)).resolve() if url.path else doc
                if not path.exists() or (url.fragment and path.suffix == ".md"
                                         and unquote(url.fragment) not in anchors(path)):
                    errors.append(f"{doc.relative_to(ROOT)}:{line_no} {href}")
    if errors:
        raise SystemExit("\n".join(errors))
    print(f"Checked {count} local Markdown links and images")


if __name__ == "__main__":
    check()
