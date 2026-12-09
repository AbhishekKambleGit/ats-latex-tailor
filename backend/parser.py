"""Conservative, line-oriented parser for standard and common resume macros."""
import re
from html.parser import HTMLParser

SECTIONS = ("Header", "Education", "Experience", "Projects", "Skills")
ALIASES = {"work experience": "Experience", "professional experience": "Experience",
           "technical skills": "Skills", "personal projects": "Projects"}
HEADING = re.compile(r"\\section\*?\s*\{([^{}]+)\}")
BULLET = re.compile(r"^\s*\\(?:item\b|resumeItem\b)(.*)$")


class JobText(HTMLParser):
    def __init__(self):
        super().__init__()
        self.parts = []
        self.hidden = 0

    def handle_starttag(self, tag, attrs):
        if tag in ("script", "style"):
            self.hidden += 1
        if tag in ("p", "br", "li", "div"):
            self.parts.append("\n")

    def handle_endtag(self, tag):
        if tag in ("script", "style"):
            self.hidden = max(0, self.hidden - 1)

    def handle_data(self, data):
        if not self.hidden:
            self.parts.append(data)


def jd_text(source):
    parser = JobText()
    parser.feed(source)
    parser.close()
    return "".join(parser.parts).strip()


def uncomment(line):
    return re.split(r"(?<!\\)%", line, maxsplit=1)[0]


def plain(source):
    source = re.sub(r"\\(?:begin|end)\{[^{}]*\}", " ", source)
    source = re.sub(r"\\href\{[^{}]*\}", "", source)
    source = re.sub(r"\\(?:[A-Za-z@]+\*?|\[|\])", " ", source)
    source = re.sub(r"\\([%&#_$])", r"\1", source)
    return " ".join(source.replace("{", " ").replace("}", " ").split())


def parse_resume(source):
    sections = {name: [] for name in SECTIONS}
    bullets = []
    lines = source.splitlines()
    cleaned = [uncomment(line) for line in lines]
    active = not any(r"\begin{document}" in line for line in cleaned)
    section = "Header"
    for index, line in enumerate(cleaned):
        if r"\begin{document}" in line:
            active = True
            line = line.split(r"\begin{document}", 1)[1]
        if not active:
            continue
        line, end, _ = line.partition(r"\end{document}")
        heading = HEADING.search(line)
        if heading:
            title = heading[1].strip().casefold()
            section = ALIASES.get(title, title.title())
            sections.setdefault(section, [])
            line = line[heading.end():]
        content = plain(line)
        if content:
            sections[section].append(content)
        match = BULLET.match(line)
        if match and content:
            bullets.append({"section": section, "line": index + 1, "text": content})
        if end:
            break
    return {"sections": sections, "bullets": bullets}
