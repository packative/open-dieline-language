"""MkDocs hooks: publish the documentation in forms that AI agents can read directly.

After the HTML build this writes, into the site:

- ``llms.txt``       an index of every page with a one-line description (llmstxt.org format)
- ``llms-full.txt``  the whole documentation as one Markdown file
- ``<page>/index.md`` each page as plain Markdown, snippets expanded, links absolute
- ``grammar/odl.lark``, ``schema/odl-resolved.schema.json``, ``examples/*.odl``  the raw files

Every page must carry a ``description`` in its front matter; the build fails without it.
"""
from __future__ import annotations

import posixpath
import re
import shutil
import subprocess
import sys
import tempfile
import odl_lang
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SNIPPET = re.compile(r'^([ \t]*)--8<-- "([^"]+)"[ \t]*$', re.M)
LINK = re.compile(r"\]\((?!https?://|mailto:|#)([^)#\s]+\.md)(#[^)\s]*)?\)")
# Files written into the site by on_post_build, linked from pages with raw HTML.
GENERATED = re.compile(r'href="((?:\.\./)*)(odl-skill\.zip)"')
OPTIONAL_SECTIONS = {"Project"}

_pages: dict[str, dict] = {}
_nav = None


def on_nav(nav, config, files):
    """Add the browser playground after Home. The docs workflow builds it into site/playground/.

    It is added here, after mkdocs has validated the nav, because it is not a page."""
    global _nav
    from mkdocs.structure.nav import Link
    nav.items.insert(1, Link("Playground", "playground/"))
    _nav = nav
    return nav


def on_page_markdown(markdown, page, config, files):
    description = (page.meta or {}).get("description")
    if not description:
        raise SystemExit(f"docs: {page.file.src_uri} has no `description` in its front matter")
    _pages[page.file.src_uri] = {"markdown": markdown, "description": " ".join(str(description).split())}
    return markdown


def _expand_snippets(text: str) -> str:
    def repl(match: re.Match) -> str:
        indent, rel = match.group(1), match.group(2)
        rel, _, section = rel.partition(":")
        body = (ROOT / rel).read_text(encoding="utf-8")
        if section:
            # A named section, as pymdownx.snippets reads it: between the start and
            # end markers, without the marker lines.
            start, end = f"--8<-- [start:{section}]", f"--8<-- [end:{section}]"
            body = body.split(start, 1)[1].split("\n", 1)[1].split(end, 1)[0]
            body = body.rsplit("\n", 1)[0]
        body = body.rstrip("\n")
        return "\n".join(indent + line if line else line for line in body.split("\n"))
    return SNIPPET.sub(repl, text)


def _absolute_links(text: str, src_uri: str, site_url: str, urls: dict[str, str]) -> str:
    base = posixpath.dirname(src_uri)

    def repl(match: re.Match) -> str:
        target = posixpath.normpath(posixpath.join(base, match.group(1)))
        if target not in urls:
            return match.group(0)
        return f"]({site_url}{urls[target]}{match.group(2) or ''})"
    text = LINK.sub(repl, text)
    return GENERATED.sub(lambda m: f'href="{site_url}{m.group(2)}"', text)


def _sections(items, title="Documentation"):
    """Yield (section title, [pages]) for the top-level navigation entries."""
    loose = []
    for item in items:
        if item.is_page:
            loose.append(item)
        elif item.is_section:
            yield item.title, _flatten(item)
    if loose:
        yield title, loose


def _flatten(section):
    out = []
    for child in section.children:
        if child.is_page:
            out.append(child)
        elif child.is_section:
            out.extend(_flatten(child))
    return out


def on_post_build(config):
    site = Path(config["site_dir"])
    site_url = config["site_url"].rstrip("/") + "/"
    urls = {p.file.src_uri: p.url for p in _nav.pages}

    def page_markdown(page) -> str:
        text = _expand_snippets(_pages[page.file.src_uri]["markdown"])
        return _absolute_links(text, page.file.src_uri, site_url, urls).strip() + "\n"

    # Bundle the same references as the local installer without duplicating examples.
    with tempfile.TemporaryDirectory() as folder:
        subprocess.run([sys.executable, str(ROOT / "tools/agents/install.py"), folder], check=True)
        shutil.make_archive(str(site / "odl-skill"), "zip", folder, "odl")

    # raw files
    for rel in ["grammar/odl.lark", "schema/odl-resolved.schema.json"]:
        (site / rel).parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(ROOT / rel, site / rel)
    examples = sorted((ROOT / "examples").glob("*.odl"))
    for path in examples:
        (site / "examples").mkdir(parents=True, exist_ok=True)
        shutil.copyfile(path, site / "examples" / path.name)

    # one Markdown file per page
    for page in _nav.pages:
        target = site / page.url / "index.md"
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(page_markdown(page), encoding="utf-8")

    # llms.txt
    lines = [
        "# ODL: Open Dieline Language",
        "",
        "> " + " ".join(config["site_description"].split()),
        "",
        f"ODL {odl_lang.VERSION}. The reference processor checks syntax, resolves geometry and writes DXF.",
        "To write ODL, read the Spec Card first. It fits",
        "in a prompt. Every page below is plain Markdown. The whole documentation as one file:",
        f"[llms-full.txt]({site_url}llms-full.txt).",
        f"[Installable ODL skill]({site_url}odl-skill.zip).",
        "",
    ]
    optional = []
    for title, pages in _sections(_nav.items):
        block = [f"## {title}", ""]
        for page in pages:
            info = _pages[page.file.src_uri]
            block.append(f"- [{page.title}]({site_url}{page.url}index.md): {info['description']}")
        block.append("")
        (optional if title in OPTIONAL_SECTIONS else lines).extend(block)
    lines += [
        "## Machine-readable files",
        "",
        f"- [Grammar]({site_url}grammar/odl.lark): the normative LALR(1) grammar, Lark syntax",
        f"- [Resolved dieline schema]({site_url}schema/odl-resolved.schema.json): JSON Schema of the evaluation result",
    ]
    lines += [f"- [{p.name}]({site_url}examples/{p.name}): example program" for p in examples]
    lines.append("")
    if optional:
        lines += ["## Optional", ""] + [l for l in optional if l and not l.startswith("## ")] + [""]
    (site / "llms.txt").write_text("\n".join(lines), encoding="utf-8")

    # llms-full.txt
    parts = ["# ODL: Open Dieline Language — full documentation", "",
             "> " + " ".join(config["site_description"].split()), ""]
    for page in _nav.pages:
        parts += ["", "---", "", f"<!-- page: {page.title} | {site_url}{page.url} -->", "", page_markdown(page)]
    (site / "llms-full.txt").write_text("\n".join(parts), encoding="utf-8")
