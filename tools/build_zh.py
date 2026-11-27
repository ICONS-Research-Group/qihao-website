"""Build the static Chinese edition from the English pages and translation catalog."""

import argparse
import html
import re
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import urlsplit

ROOT = Path(__file__).resolve().parent.parent
PAGES = (
    "index.html", "news.html", "research.html", "publications.html", "projects.html",
    "industrial-wireless-field-networks.html", "satellite-terrestrial-integration.html",
    "teaching.html", "communication-and-networking.html", "team.html",
)
MONTHS = dict(zip("Jan Feb Mar Apr May Jun Jul Aug Sep Oct Nov Dec".split(), range(1, 13)))
MONTH = r"\b(Jan(?:uary)?|Feb(?:ruary)?|Mar(?:ch)?|Apr(?:il)?|May|Jun(?:e)?|Jul(?:y)?|Aug(?:ust)?|Sep(?:tember)?|Oct(?:ober)?|Nov(?:ember)?|Dec(?:ember)?)\.?"
DATE = re.compile(rf"{MONTH}\s+(?:(\d{{1,2}}(?:-\d{{1,2}})?),?\s+)?(\d{{4}})")
ATTR = re.compile(r"""(\s)([\w:-]+)(\s*=\s*)(["'])(.*?)\4""", re.S)


def read_catalog():
    catalog = {}
    for line in (ROOT / "tools/zh-translations.txt").read_text(encoding="utf-8").splitlines():
        if not line or line.startswith("#"):
            continue
        source, target = line.rsplit(" | ", 1)
        if source in catalog:
            raise ValueError(f"Duplicate translation: {source}")
        catalog[source] = target
    return catalog


def translate(value, catalog):
    if value in catalog:
        return catalog[value]
    value = DATE.sub(
        lambda m: f"{m[3]}年{MONTHS[m[1][:3]]}月" + (f"{m[2]}日" if m[2] else ""), value
    )
    label, separator, detail = value.partition(": ")
    if separator and label + ":" in catalog:
        value = catalog[label + ":"] + detail
    value = re.sub(r"(\d+) students\b", r"\1名学生", value)
    value = re.sub(r"^(\d{4}): (\d+) citations$", r"\1年：\2次引用", value)
    value = re.sub(r"^(\d{4})-Present$", r"\1年至今", value)
    value = re.sub(r"^Vol\. (\d+), No\. (\d+), pp\. (.+)$", r"第\1卷，第\2期，第\3页", value)
    value = re.sub(r"^Vol\. (\d+), No\. (\d+)$", r"第\1卷，第\2期", value)
    value = re.sub(r"^Vol\. (\d+), pp\. (.+)$", r"第\1卷，第\2页", value)
    return value


class ChinesePage(HTMLParser):
    def __init__(self, source, name, catalog):
        super().__init__(convert_charrefs=False)
        self.source, self.name, self.catalog = source, name, catalog
        self.line_offsets = [0, *(match.end() for match in re.finditer("\n", source))]
        self.edits = []
        self.text_ranges = []
        self.missing = set()
        self.raw = None
        self.feed(source)
        self.close()
        for start, end in self.text_ranges:
            raw = source[start:end]
            translated = self.localized(raw)
            if raw != translated:
                self.edits.append((start, end, translated))
        self.edits.sort()

    def source_offset(self):
        line, column = self.getpos()
        return self.line_offsets[line - 1] + column

    def replace(self, old, new):
        if old != new:
            start = self.source_offset()
            self.edits.append((start, start + len(old), new))

    def localized(self, raw, quote=False):
        value = " ".join(html.unescape(raw).split())
        translated = translate(value, self.catalog)
        if translated == value:
            if re.search(r"[A-Za-z]{2}", value):
                self.missing.add(value)
            return raw
        start = len(raw) - len(raw.lstrip())
        end = len(raw.rstrip())
        return raw[:start] + html.escape(translated, quote=quote) + raw[end:]

    def handle_starttag(self, tag, attrs):
        if tag in {"style", "script"}:
            self.raw = tag

        def rewrite(match):
            leading, key, equals, quote, value = match.groups()
            if tag == "html" and key == "lang":
                value = "zh-CN"
            elif key in {"lang", "hreflang"} and value == "zh-CN" and tag == "a":
                value = "en"
            elif key in {"src", "href"}:
                parts = urlsplit(value)
                if key == "href" and parts.path == f"zh/{self.name}":
                    value = f"../{self.name}"
                elif parts.path and not (parts.scheme or parts.netloc or value.startswith("/")):
                    if parts.path not in PAGES:
                        value = "../" + value
            elif key in {"title", "aria-label", "alt"}:
                value = self.localized(value, quote=True)
            return f"{leading}{key}{equals}{quote}{value}{quote}"

        raw = self.get_starttag_text()
        self.replace(raw, ATTR.sub(rewrite, raw))

    def handle_startendtag(self, tag, attrs):
        self.handle_starttag(tag, attrs)

    def handle_endtag(self, tag):
        if tag == self.raw:
            self.raw = None

    def handle_data(self, data):
        if self.raw == "style":
            return
        if self.raw == "script":
            localized = re.sub(
                r"'(Play animations?|Pause animations?)'",
                lambda m: "'" + translate(m[1], self.catalog) + "'",
                data,
            )
            self.replace(data, localized)
            return
        start = self.source_offset()
        end = start + len(data)
        if self.text_ranges and self.text_ranges[-1][1] == start:
            self.text_ranges[-1] = (self.text_ranges[-1][0], end)
        else:
            self.text_ranges.append((start, end))

    def handle_entityref(self, name):
        self.handle_charref_prefix(f"&{name}")

    def handle_charref(self, name):
        self.handle_charref_prefix(f"&#{name}")

    def handle_charref_prefix(self, prefix):
        end = self.source_offset() + len(prefix)
        semicolon = self.source[end:end + 1] == ";"
        self.handle_data(prefix + (";" if semicolon else ""))

    def render(self):
        result, cursor = [], 0
        for start, end, replacement in self.edits:
            result.extend((self.source[cursor:start], replacement))
            cursor = end
        return "".join((*result, self.source[cursor:]))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--missing", action="store_true", help="List untranslated source strings")
    mode.add_argument("--check", action="store_true", help="Check generated pages are current")
    parser.add_argument("pages", nargs="*", metavar="PAGE")
    args = parser.parse_args()
    if set(args.pages) - set(PAGES):
        parser.error("Unknown English source page")
    catalog = read_catalog()
    stale = []
    for name in args.pages or PAGES:
        page = ChinesePage((ROOT / name).read_text(encoding="utf-8"), name, catalog)
        path = ROOT / "zh" / name
        if args.missing:
            print(f"\n# {name}")
            print("\n".join(sorted(page.missing)))
        elif args.check:
            if not path.exists() or path.read_text(encoding="utf-8") != page.render():
                stale.append(name)
        else:
            path.parent.mkdir(exist_ok=True)
            path.write_text(page.render(), encoding="utf-8")
    if stale:
        parser.exit(1, f"Regenerate Chinese pages: {', '.join(stale)}\n")


if __name__ == "__main__":
    main()
