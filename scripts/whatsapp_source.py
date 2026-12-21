#!/usr/bin/env python3
"""Keep every bfmedi.com WhatsApp jump tagged with a bfmedi.com source intro."""

from __future__ import annotations

import argparse
import re
import sys
from pathlib import Path
from urllib.parse import parse_qs, quote, unquote, urlparse

WA_NUMBER = "85254912867"
WA_BASE = f"https://wa.me/{WA_NUMBER}"
SOURCE_INTRO = "Hi PepTide Pro, I came from bfmedi.com"
CART_INTRO = "Hi PepTide Pro, I came from bfmedi.com. Here is my inquiry list:"
CONTACT_INTRO = "Hi PepTide Pro, I came from bfmedi.com (Contact Form):"

LANG_CODES = {"de", "es", "ru", "kk", "uz", "th", "zh-hant", "vi", "ar"}
PAGE_CONTEXT = {
    "wholesale": "Wholesale",
    "distributor": "Distributor",
    "oem-private-label": "OEM",
    "quality-coa": "Quality & COA",
    "contact": "Contact",
    "company": "Company",
    "applications": "Applications",
    "peptide-information": "Peptide Information",
    "peptide-research": "Peptide Research",
    "privacy-policy": "Privacy Policy",
    "popular-peptides": "Popular Peptides",
}
CATEGORY_SLUGS = {
    "glp-1-weight-management",
    "recovery-repair",
    "cosmetic-skin-peptides",
    "bioregulators",
    "blends",
}

WA_URL_RE = re.compile(r"https://wa\.me/[0-9]+(?:\?[^\"'\s<>]*)?")
HELLO_PREFIX_RE = re.compile(r"^(?:Hello|Hi)\s+PepTide Pro[,:]?\s*", re.I)


def default_public_root() -> Path:
    return Path(__file__).resolve().parents[1] / "public"


def page_context(rel_path: Path) -> str | None:
    parts = rel_path.parts
    if rel_path.name == "404.html" and len(parts) == 1:
        return "404"
    if not parts:
        return None
    if parts[0] in LANG_CODES:
        return f"{parts[0].upper()} homepage"
    if parts[0] in PAGE_CONTEXT:
        return PAGE_CONTEXT[parts[0]]
    if parts[0] == "peptides":
        if len(parts) == 2 and parts[1] == "index.html":
            return "Catalog"
        if len(parts) >= 2 and parts[1] == "page":
            return "Catalog"
        if len(parts) >= 2 and parts[1] not in {"index.html", "page"}:
            slug = parts[1]
            if slug in CATEGORY_SLUGS:
                return slug.replace("-", " ")
            return slug
    if rel_path.name == "index.html" and len(parts) == 1:
        return "Homepage"
    return None


def with_source_intro(message: str, context: str | None = None) -> str:
    original = (message or "").strip()
    if original.startswith(SOURCE_INTRO):
        return original
    intro = SOURCE_INTRO if not context else f"{SOURCE_INTRO} ({context})"
    rest = HELLO_PREFIX_RE.sub("", original).strip()
    if not rest:
        return f"{intro}."
    if rest[0].islower():
        rest = rest[0].upper() + rest[1:]
    return f"{intro}. {rest}"


def wa_href(message: str, context: str | None = None) -> str:
    return f"{WA_BASE}?text={quote(with_source_intro(message, context))}"


def rewrite_whatsapp_url(url: str, context: str | None = None) -> str:
    parsed = urlparse(url)
    number = parsed.path.strip("/")
    if number != WA_NUMBER:
        return url
    query = parse_qs(parsed.query, keep_blank_values=True)
    existing = unquote(query.get("text", [""])[0]) if "text" in query else ""
    return wa_href(existing, context)


def rewrite_html(html_text: str, context: str | None = None) -> str:
    def replace(match: re.Match[str]) -> str:
        return rewrite_whatsapp_url(match.group(0), context)

    return WA_URL_RE.sub(replace, html_text)


def rewrite_public_html(root: Path) -> int:
    changed = 0
    for path in sorted(root.rglob("*.html")):
        original = path.read_text(encoding="utf-8")
        updated = rewrite_html(original, page_context(path.relative_to(root)))
        if updated != original:
            path.write_text(updated, encoding="utf-8")
            changed += 1
    return changed


def rewrite_full_replica_js(js_text: str) -> str:
    js_text = js_text.replace(
        "const message = `Hello PepTide Pro, I would like to enquire about:\\n${summary}`;",
        f"const message = `{CART_INTRO}\\n${{summary}}`;",
    )
    js_text = js_text.replace(
        "const text = `Hello PepTide Pro,\\nName: ${name}\\nCompany/Country: ${company}\\nInquiry type: ${inquiry}\\nMessage: ${message}`;",
        f"const text = `{CONTACT_INTRO}\\nName: ${{name}}\\nCompany/Country: ${{company}}\\nInquiry type: ${{inquiry}}\\nMessage: ${{message}}`;",
    )
    if CART_INTRO not in js_text:
        js_text = re.sub(
            r"const message = `Hello PepTide Pro, I would like to enquire about:\\n\$\{summary\}`;",
            f"const message = `{CART_INTRO}\\n${{summary}}`;",
            js_text,
        )
    if CONTACT_INTRO not in js_text:
        js_text = re.sub(
            r"const text = `Hello PepTide Pro,\\nName: \$\{name\}\\nCompany/Country: \$\{company\}\\nInquiry type: \$\{inquiry\}\\nMessage: \$\{message\}`;",
            f"const text = `{CONTACT_INTRO}\\nName: ${{name}}\\nCompany/Country: ${{company}}\\nInquiry type: ${{inquiry}}\\nMessage: ${{message}}`;",
            js_text,
        )
    return js_text


def rewrite_public_js(root: Path) -> bool:
    path = root / "full-replica.js"
    original = path.read_text(encoding="utf-8")
    updated = rewrite_full_replica_js(original)
    if updated != original:
        path.write_text(updated, encoding="utf-8")
        return True
    return False


def iter_whatsapp_urls(text: str) -> list[str]:
    return WA_URL_RE.findall(text)


def verify_public(root: Path) -> list[str]:
    errors: list[str] = []
    html_files = sorted(root.rglob("*.html"))
    if not html_files:
        errors.append(f"No HTML files found in {root}")
        return errors

    total_links = 0
    for path in html_files:
        rel = path.relative_to(root)
        text = path.read_text(encoding="utf-8")
        urls = iter_whatsapp_urls(text)
        if not urls:
            errors.append(f"{rel}: no WhatsApp links found")
            continue
        for url in urls:
            total_links += 1
            parsed = urlparse(url)
            number = parsed.path.strip("/")
            if number != WA_NUMBER:
                errors.append(f"{rel}: unexpected WhatsApp number in {url}")
                continue
            query = parse_qs(parsed.query, keep_blank_values=True)
            if "text" not in query or not query["text"] or not query["text"][0]:
                errors.append(f"{rel}: bare WhatsApp link without text=: {url}")
                continue
            decoded = unquote(query["text"][0])
            if "bfmedi.com" not in decoded:
                errors.append(f"{rel}: text= missing bfmedi.com: {decoded[:160]}")
                continue
            if "bfmedi.com" not in decoded[:80]:
                errors.append(f"{rel}: bfmedi.com is not at the start of text=: {decoded[:160]}")

    js_path = root / "full-replica.js"
    js = js_path.read_text(encoding="utf-8")
    if CART_INTRO not in js:
        errors.append("full-replica.js: cart inquiry message is missing the bfmedi.com source intro")
    if CONTACT_INTRO not in js:
        errors.append("full-replica.js: contact form message is missing the bfmedi.com source intro")
    if f"https://wa.me/{WA_NUMBER}" not in js:
        errors.append("full-replica.js: WhatsApp base URL is missing 85254912867")
    other_js_numbers = re.findall(r"wa\.me/(\d+)", js)
    if any(number != WA_NUMBER for number in other_js_numbers):
        errors.append(f"full-replica.js: unexpected WhatsApp numbers {other_js_numbers}")

    analytics = (root / "analytics.js").read_text(encoding="utf-8")
    if "G-RSWZGCXPY1" not in analytics:
        errors.append("analytics.js: GA4 measurement ID G-RSWZGCXPY1 is missing")
    if "a[href*='wa.me/']" not in analytics or "whatsapp_click" not in analytics:
        errors.append("analytics.js: WhatsApp click tracking is missing")

    if total_links == 0:
        errors.append("No WhatsApp links found across public HTML")
    return errors


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=default_public_root())
    parser.add_argument("--rewrite", action="store_true", help="Rewrite public HTML and JS WhatsApp messages")
    parser.add_argument("--verify", action="store_true", help="Verify every WhatsApp jump includes bfmedi.com")
    args = parser.parse_args(argv)

    root = args.root.resolve()
    if args.rewrite:
        html_changed = rewrite_public_html(root)
        js_changed = rewrite_public_js(root)
        print(f"rewrote HTML files: {html_changed}")
        print(f"rewrote full-replica.js: {js_changed}")

    if args.verify or not args.rewrite:
        errors = verify_public(root)
        if errors:
            print(f"verification failed ({len(errors)} issues):")
            for error in errors:
                print(f"  - {error}")
            return 1
        html_count = len(list(root.rglob("*.html")))
        link_count = sum(len(iter_whatsapp_urls(path.read_text(encoding="utf-8"))) for path in root.rglob("*.html"))
        print(f"verification passed: {html_count} HTML files, {link_count} WhatsApp links, all include bfmedi.com and 85254912867")
    return 0


if __name__ == "__main__":
    sys.exit(main())
