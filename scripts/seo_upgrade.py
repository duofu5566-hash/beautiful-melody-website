#!/usr/bin/env python3
"""Generate PepTide Pro B2B SEO pages and patch the existing storefront."""

from __future__ import annotations

import html
import json
import re
import shutil
from collections import defaultdict
from pathlib import Path
from urllib.parse import quote

from whatsapp_source import (
    CART_INTRO,
    rewrite_full_replica_js,
    rewrite_public_html,
    wa_href,
    with_source_intro,
)

ROOT = Path("/workspace/public")
if not ROOT.exists():
    ROOT = Path(__file__).resolve().parents[1] / "public"
SITE = "https://bfmedi.com"
WA = "https://wa.me/85254912867"
WA_DISPLAY = "+852 5491 2867"
BRAND = "PepTide Pro"
TODAY = "2026-12-21"

CATEGORY_PAGES = {
    "glp-1-weight-management": {
        "name": "GLP-1 / Weight Management",
        "title": "GLP-1 Peptide Wholesale | Tirzepatide, Semaglutide, Retatrutide | PepTide Pro",
        "h1": "GLP-1 and Weight Management Peptide Wholesale Supply",
        "desc": "Factory-direct wholesale supply of GLP-1 research peptides including Tirzepatide, Semaglutide, Retatrutide, Cagrilintide and related analogues. HPLC ≥99%, COA, bulk MOQ and global shipping for B2B buyers.",
        "copy": "PepTide Pro supplies lyophilized GLP-1 and metabolic research peptides to wholesale buyers, regional distributors and OEM partners. Each listing is packed for laboratory and B2B procurement, with batch COA documentation and export coordination.",
    },
    "recovery-repair": {
        "name": "Recovery & Repair",
        "title": "Recovery Peptide Wholesale | BPC-157, TB-500, KPV | PepTide Pro",
        "h1": "Recovery and Repair Peptide Wholesale Catalog",
        "desc": "Wholesale BPC-157, TB-500, KPV, LL-37 and related recovery research peptides with HPLC purity data, COA packs, kit MOQ and worldwide B2B shipping from PepTide Pro.",
        "copy": "This category covers recovery and tissue-research peptides requested by distributors and laboratory buyers. PepTide Pro provides vial specifications, purity documentation and factory-direct bulk quotations.",
    },
    "cosmetic-skin-peptides": {
        "name": "Cosmetic / Skin Peptides",
        "title": "Cosmetic Peptide Wholesale | GHK-Cu, AHK-Cu, Snap-8 | PepTide Pro",
        "h1": "Cosmetic and Skin Peptide Wholesale Supply",
        "desc": "B2B wholesale supply of cosmetic research peptides including GHK-Cu, AHK-Cu, Snap-8 and related skin peptides. HPLC ≥99%, COA, private-label options and global shipping.",
        "copy": "Cosmetic and skin peptide materials are supplied as lyophilized research ingredients for qualified B2B, OEM and distributor programs. Documentation and bulk packing are confirmed on WhatsApp.",
    },
    "bioregulators": {
        "name": "Bioregulators",
        "title": "Bioregulator Peptide Wholesale | Epitalon, Pinealon, Vilon | PepTide Pro",
        "h1": "Bioregulator Peptide Wholesale Catalog",
        "desc": "Wholesale bioregulator peptides including Epitalon, Pinealon, Vilon, Vesugen and related Khavinson-class research peptides with COA, MOQ and global B2B shipping.",
        "copy": "PepTide Pro lists short-chain bioregulator peptides for research procurement. Distributors can request mixed-SKU quotations, COA packs and territory supply terms.",
    },
    "blends": {
        "name": "Blends",
        "title": "Peptide Blend Wholesale | CJC-1295 Ipamorelin, BPC TB-500 | PepTide Pro",
        "h1": "Peptide Blend Wholesale and OEM Supply",
        "desc": "Factory-direct peptide blends for wholesale and OEM buyers, including CJC-1295/Ipamorelin, BPC-157/TB-500 and multi-peptide research blends with COA and global shipping.",
        "copy": "Blend SKUs are packed as lyophilized kits for B2B buyers who need combined research materials or private-label programs. Ratio, fill and documentation are confirmed per order.",
    },
}

RESERVED_SLUGS = set(CATEGORY_PAGES) | {"page"}

NAME_FIXES = [
    (r"Retatrutid\b", "Retatrutide"),
    (r"Tirzepatid\b", "Tirzepatide"),
    (r"Semaglutid\b", "Semaglutide"),
    (r"Tesamoreli\b", "Tesamorelin"),
    (r"Teriparatid\b", "Teriparatide"),
    (r"FOX04", "FOXO4"),
    (r"MOTS-c", "MOTS-C"),
    (r"SS31", "SS-31"),
    (r"BPC 157", "BPC-157"),
    (r"BPC157", "BPC-157"),
    (r"TB 500", "TB-500"),
    (r"TB500", "TB-500"),
    (r"CJC 1295", "CJC-1295"),
    (r"CJC1295", "CJC-1295"),
    (r"AHK-CU", "AHK-Cu"),
    (r"AOD 9604", "AOD-9604"),
    (r"Ghrp-2", "GHRP-2"),
    (r"Ghrp-6", "GHRP-6"),
    (r"PT141", "PT-141"),
    (r"Melanota\b", "Melanotan"),
]

PRODUCT_BLURBS = {
    "Tirzepatide": "Tirzepatide is a high-demand dual GIP/GLP-1 research peptide supplied as lyophilized powder for wholesale, distributor and OEM programs.",
    "Semaglutide": "Semaglutide is a core GLP-1 research peptide offered in multiple vial strengths for factory-direct B2B procurement.",
    "Retatrutide": "Retatrutide is a triple-agonist research peptide stocked for wholesale buyers who need documented HPLC purity and kit packaging.",
    "BPC-157": "BPC-157 is a widely requested recovery research peptide available in lyophilized vials with COA documentation.",
    "TB-500": "TB-500 (Thymosin Beta-4 fragment research material) is supplied for wholesale recovery-peptide programs.",
    "CJC-1295 No DAC": "CJC-1295 without DAC is a GHRH analogue research peptide offered for laboratory and distributor supply.",
    "CJC-1295 with DAC": "CJC-1295 with DAC is listed for buyers who need the DAC variant with batch documentation.",
    "Ipamorelin": "Ipamorelin is a selective ghrelin-receptor research peptide available for wholesale and blend programs.",
    "GHK-Cu": "GHK-Cu copper peptide is supplied as lyophilized cosmetic/research material for B2B and private-label buyers.",
    "MOTS-C": "MOTS-C is a mitochondrial-derived research peptide offered in multiple vial strengths with HPLC documentation.",
    "Epitalon": "Epitalon is a tetrapeptide bioregulator supplied for research wholesale and distributor catalogs.",
}

CATEGORY_RULES = [
    ("blends", re.compile(r"blend|cjc-1295,ipamorelin|bpc-157,tb-500|tesamorelin,ipamorelin|coremend|klow|glow|illumineuro", re.I)),
    ("glp-1-weight-management", re.compile(r"tirzepatide|semaglutide|retatrutide|cagrilintide|mazdutide|survodutide|aod-9604|adipotide|5-amino-1mq|hgh 176", re.I)),
    ("cosmetic-skin-peptides", re.compile(r"ghk-cu|ahk-cu|snap-8|melanotan|glutathione", re.I)),
    ("bioregulators", re.compile(r"epitalon|vilon|vesugen|vesilute|bronchogen|cardiogen|cartalax|chonluten|cortagen|crystagen|livagen|ovagen|pancragen|pinealon|prostamax|testagen|thymogen|thymulin", re.I)),
    ("recovery-repair", re.compile(r"bpc-157|tb-500|kpv|ll-37|ara-290|\bvip\b|thymosin alpha", re.I)),
]


def esc(value: str) -> str:
    return html.escape(value or "", quote=True)


def slugify(name: str) -> str:
    text = name.lower()
    text = text.replace("，", "-").replace(",", "-").replace("/", "-").replace("+", "-")
    text = re.sub(r"[^a-z0-9]+", "-", text)
    return text.strip("-")


def wa_link(message: str) -> str:
    return wa_href(with_source_intro(message))


def apply_name_fixes(name: str) -> str:
    for pattern, repl in NAME_FIXES:
        name = re.sub(pattern, repl, name)
    return name


def canonical_product(card_name: str, image: str) -> str:
    image_l = image.lower()
    if "melanotan-1" in image_l:
        return "Melanotan 1"
    if "melanotan-2" in image_l:
        return "Melanotan 2"
    if "semax-800" in image_l or card_name.lower().startswith("sema "):
        return "Semax"
    if "na-semax" in image_l or card_name.lower().startswith("na sema"):
        return "N-Acetyl Semax"
    if "na-selank" in image_l or card_name.lower().startswith("na selank"):
        return "N-Acetyl Selank"
    name = apply_name_fixes(card_name)
    name = re.sub(r"\s+\d+(\.\d+)?\s*(mg|mcg|iu|ml)\b.*$", "", name, flags=re.I)
    name = re.sub(r"\s+\d+/\d+.*$", "", name)
    name = re.sub(r"\s*\(blend\)\s*$", " Blend", name, flags=re.I)
    name = name.replace("（Blend）", " Blend").replace("(Blend)", " Blend")
    name = re.sub(r"\s+", " ", name).strip(" -")
    if name.lower().startswith("bac water"):
        return "BAC Water"
    if name.lower().startswith("glow"):
        return "Glow Blend"
    if name.lower().startswith("klow"):
        return "Klow Blend"
    return name


def category_for(name: str) -> str:
    for slug, rule in CATEGORY_RULES:
        if rule.search(name):
            return slug
    return "recovery-repair" if re.search(r"bpc|tb-500", name, re.I) else ""


def catalog_pages() -> list[Path]:
    pages = [ROOT / "index.html", ROOT / "peptides" / "index.html", ROOT / "popular-peptides" / "index.html"]
    pages += [ROOT / "peptides" / "page" / str(i) / "index.html" for i in range(2, 7)]
    return [p for p in pages if p.exists()]


def extract_cards(page: Path) -> list[dict]:
    html_text = page.read_text(encoding="utf-8")
    cards = []
    for match in re.finditer(r'<div class="target-product-card[\s\S]*?</div></div></div>', html_text):
        block = match.group(0)
        name = re.search(r'alt="([^"]+)"', block)
        image = re.search(r'src="([^"]+)"', block)
        spec = re.search(r"<p>([^<]+)</p>", block)
        price = re.search(r"\$[\d.]+", block)
        if not name:
            continue
        cards.append(
            {
                "card_name": html.unescape(name.group(1)),
                "image": image.group(1) if image else "/logo.png",
                "spec": html.unescape(spec.group(1)) if spec else "",
                "price": price.group(0) if price else "",
            }
        )
    return cards


def build_catalog() -> dict[str, dict]:
    grouped: dict[str, dict] = {}
    seen_variants = set()
    for page in catalog_pages():
        for card in extract_cards(page):
            product_name = canonical_product(card["card_name"], card["image"])
            slug = slugify(product_name)
            if slug in RESERVED_SLUGS:
                slug = f"{slug}-peptide"
            item = grouped.setdefault(
                slug,
                {
                    "slug": slug,
                    "name": product_name,
                    "category": category_for(product_name),
                    "image": card["image"],
                    "variants": [],
                    "card_names": set(),
                },
            )
            item["card_names"].add(card["card_name"])
            key = (card["card_name"], card["spec"], card["price"], card["image"])
            if key not in seen_variants:
                item["variants"].append(card)
                seen_variants.add(key)
            if not item["image"]:
                item["image"] = card["image"]
    for item in grouped.values():
        item["card_names"] = sorted(item["card_names"])
        if not item["category"]:
            item["category"] = "recovery-repair" if "blend" not in item["name"].lower() else "blends"
    return grouped


HEADER = f"""<header class="sticky top-0 z-50 w-full bg-white shadow-sm"><div class="bg-white border-b border-gray-200"><div class="mx-auto flex max-w-7xl items-center justify-between px-4 py-3"><a class="flex items-center" href="/"><img src="/logo.png" alt="{BRAND}" class="h-20 w-auto"/></a><div class="hidden items-center gap-4 md:flex"><div class="relative flex items-center"><input type="text" placeholder=" Search" class="rounded border-0 bg-gray-100 py-1.5 pl-3 pr-9 text-sm text-gray-900 placeholder-gray-500 outline-none focus:bg-gray-200" value=""/><button aria-label="Search" class="absolute right-2 top-1/2 -translate-y-1/2 text-gray-500 hover:text-gray-900 transition"><svg xmlns="http://www.w3.org/2000/svg" width="24" height="24" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" class="lucide lucide-search h-4 w-4" aria-hidden="true"><path d="m21 21-4.34-4.34"></path><circle cx="11" cy="11" r="8"></circle></svg></button></div><details class="bf-language-menu">
  <summary aria-label="Select language">EN</summary>
  <div class="bf-language-list">
    <a href="/" hreflang="en" class="active">English <strong>EN</strong></a>
    <a href="/de/" hreflang="de">Deutsch <strong>DE</strong></a>
    <a href="/es/" hreflang="es">Español <strong>ES</strong></a>
    <a href="/ru/" hreflang="ru">Русский <strong>RU</strong></a>
    <a href="/kk/" hreflang="kk">Қазақша <strong>KK</strong></a>
    <a href="/uz/" hreflang="uz">O'zbekcha <strong>UZ</strong></a>
    <a href="/th/" hreflang="th">ไทย <strong>TH</strong></a>
    <a href="/zh-hant/" hreflang="zh-hant">繁體中文 <strong>繁中</strong></a>
    <a href="/vi/" hreflang="vi">Tiếng Việt <strong>VI</strong></a>
    <a href="/ar/" hreflang="ar">العربية <strong>AR</strong></a>
  </div>
</details>
<nav class="bf-language-fallback sr-only" aria-label="Language navigation">
  <a href="/" hreflang="en">English</a>
  <a href="/de/" hreflang="de">Deutsch</a>
  <a href="/es/" hreflang="es">Español</a>
  <a href="/ru/" hreflang="ru">Русский</a>
  <a href="/kk/" hreflang="kk">Қазақша</a>
  <a href="/uz/" hreflang="uz">O'zbekcha</a>
  <a href="/th/" hreflang="th">ไทย</a>
  <a href="/zh-hant/" hreflang="zh-hant">繁體中文</a>
  <a href="/vi/" hreflang="vi">Tiếng Việt</a>
  <a href="/ar/" hreflang="ar">العربية</a>
</nav><a class="text-sm text-[rgb(23,23,23)] transition hover:text-gray-600" href="{wa_link("Hello PepTide Pro, please send price, MOQ, COA and product documents.")}">Get Price List</a><button id="bf-cart-toggle" type="button" aria-label="Open enquiry cart" class="relative text-[rgb(23,23,23)] transition hover:text-gray-600"><svg xmlns="http://www.w3.org/2000/svg" width="24" height="24" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" class="lucide lucide-shopping-cart h-5 w-5" aria-hidden="true"><circle cx="8" cy="21" r="1"></circle><circle cx="19" cy="21" r="1"></circle><path d="M2.05 2.05h2l2.66 12.42a2 2 0 0 0 2 1.58h9.78a2 2 0 0 0 1.95-1.57l1.65-7.43H5.12"></path></svg></button></div><button id="bf-mobile-toggle" type="button" class="text-[rgb(23,23,23)] md:hidden" aria-label="Toggle menu" aria-expanded="false"><svg xmlns="http://www.w3.org/2000/svg" width="24" height="24" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" class="lucide lucide-menu h-6 w-6" aria-hidden="true"><path d="M4 5h16"></path><path d="M4 12h16"></path><path d="M4 19h16"></path></svg></button></div></div><nav class="hidden bg-white border-b border-gray-200 md:block"><div class="mx-auto flex max-w-7xl items-center px-4 overflow-x-auto"><div class="flex items-center gap-1"><a class="whitespace-nowrap px-3 py-2.5 text-[16px] text-[rgb(23,23,23)] transition hover:text-gray-500" href="/peptides/">Peptides</a><a class="whitespace-nowrap px-3 py-2.5 text-[16px] text-[rgb(23,23,23)] transition hover:text-gray-500" href="/popular-peptides/">Popular Peptides</a><a class="whitespace-nowrap px-3 py-2.5 text-[16px] text-[rgb(23,23,23)] transition hover:text-gray-500" href="/wholesale/">Wholesale</a><a class="whitespace-nowrap px-3 py-2.5 text-[16px] text-[rgb(23,23,23)] transition hover:text-gray-500" href="/distributor/">Distributors</a><a class="whitespace-nowrap px-3 py-2.5 text-[16px] text-[rgb(23,23,23)] transition hover:text-gray-500" href="/oem-private-label/">OEM</a><a class="whitespace-nowrap px-3 py-2.5 text-[16px] text-[rgb(23,23,23)] transition hover:text-gray-500" href="/quality-coa/">Quality &amp; COA</a><a class="whitespace-nowrap px-3 py-2.5 text-[16px] text-[rgb(23,23,23)] transition hover:text-gray-500" href="/peptide-information/">Peptide Information</a><a class="whitespace-nowrap px-3 py-2.5 text-[16px] text-[rgb(23,23,23)] transition hover:text-gray-500" href="/applications/">Applications</a></div><div class="flex-1"></div><div class="flex items-center gap-1"><a class="whitespace-nowrap px-3 py-2.5 text-[16px] text-[rgb(23,23,23)] transition hover:text-gray-500" href="/company/">Our Company</a><a class="whitespace-nowrap px-3 py-2.5 text-[16px] text-[rgb(23,23,23)] transition hover:text-gray-500" href="/contact/">Contact Us</a></div></div></nav></header>"""

FOOTER = f"""<footer id="contact" class="bg-white text-[rgb(33,36,42)]"><div class="mx-auto max-w-7xl px-4 py-12"><div class="grid gap-8 sm:grid-cols-2 lg:grid-cols-4"><div><img src="/logo.png" alt="{BRAND}" class="mb-2 h-10 w-auto"/><a class="text-lg font-bold text-[rgb(23,23,23)]" href="/">{BRAND}</a><p class="mt-3 text-sm leading-relaxed text-gray-600">Global B2B peptide manufacturer and wholesale supplier. HPLC ≥99% purity, COA documentation, factory-direct bulk pricing and worldwide shipping.</p></div><div><h3 class="mb-3 text-xl font-bold uppercase tracking-wider text-[rgb(33,36,42)]">Catalog</h3><ul class="space-y-2"><li><a class="text-sm text-gray-700 transition hover:text-[#4da6ff]" href="/">Home</a></li><li><a class="text-sm text-gray-700 transition hover:text-[#4da6ff]" href="/peptides/">Peptides</a></li><li><a class="text-sm text-gray-700 transition hover:text-[#4da6ff]" href="/popular-peptides/">Popular Peptides</a></li><li><a class="text-sm text-gray-700 transition hover:text-[#4da6ff]" href="/peptides/glp-1-weight-management/">GLP-1 Peptides</a></li><li><a class="text-sm text-gray-700 transition hover:text-[#4da6ff]" href="/peptides/recovery-repair/">Recovery Peptides</a></li><li><a class="text-sm text-gray-700 transition hover:text-[#4da6ff]" href="/peptides/cosmetic-skin-peptides/">Cosmetic Peptides</a></li><li><a class="text-sm text-gray-700 transition hover:text-[#4da6ff]" href="/peptides/bioregulators/">Bioregulators</a></li><li><a class="text-sm text-gray-700 transition hover:text-[#4da6ff]" href="/peptides/blends/">Blends</a></li></ul></div><div><h3 class="mb-3 text-xl font-bold uppercase tracking-wider text-[rgb(33,36,42)]">B2B Programs</h3><ul class="space-y-2"><li><a class="text-sm text-gray-700 transition hover:text-[#4da6ff]" href="/wholesale/">Wholesale Supply</a></li><li><a class="text-sm text-gray-700 transition hover:text-[#4da6ff]" href="/distributor/">Distributor Program</a></li><li><a class="text-sm text-gray-700 transition hover:text-[#4da6ff]" href="/oem-private-label/">OEM / Private Label</a></li><li><a class="text-sm text-gray-700 transition hover:text-[#4da6ff]" href="/quality-coa/">Quality, COA &amp; Shipping</a></li><li><a class="text-sm text-gray-700 transition hover:text-[#4da6ff]" href="/company/">Our Company</a></li><li><a class="text-sm text-gray-700 transition hover:text-[#4da6ff]" href="/contact/">Contact Us</a></li><li><a class="text-sm text-gray-700 transition hover:text-[#4da6ff]" href="/privacy-policy/">Privacy Policy</a></li></ul></div><div><h3 class="mb-3 text-xl font-bold uppercase tracking-wider text-[rgb(33,36,42)]">Contact Us</h3><ul class="space-y-2 text-sm text-[rgb(33,36,42)]"><li><span class="font-medium">WhatsApp:</span> <a href="{wa_link("Hello PepTide Pro, please send price, MOQ, COA and product documents.")}" target="_blank" rel="noopener noreferrer" class="hover:underline">{WA_DISPLAY}</a></li><li><span class="font-medium">Sales:</span> <a href="{wa_link("Hello PepTide Pro, I am a wholesale buyer and need the current price list.")}" target="_blank" rel="noopener noreferrer" class="hover:underline">Wholesale enquiries</a></li><li><span class="font-medium">Partners:</span> <a href="{wa_link("Hello PepTide Pro, I want distributor or regional agent terms.")}" target="_blank" rel="noopener noreferrer" class="hover:underline">Distributor / agent desk</a></li><li><span class="font-medium">Documents:</span> COA and MOQ on WhatsApp request</li></ul><p class="mt-4 text-xs text-gray-600">For Research &amp; B2B Supply Only. Not for human or veterinary use.</p></div></div></div><div class="border-t border-gray-200"><div class="mx-auto flex max-w-7xl items-center justify-between px-4 py-4"><p class="text-xs text-gray-500">© 2026 {BRAND}. All rights reserved.</p><p class="text-xs text-gray-500"><a class="text-gray-500 hover:text-gray-700" href="/sitemap.xml">Sitemap</a> | <a class="text-gray-500 hover:text-gray-700" href="/privacy-policy/">Privacy Policy</a> | For Research &amp; B2B Supply Only.</p></div></div></footer>"""


def page_shell(title: str, description: str, canonical: str, body: str, jsonld: list[dict] | None = None, robots: str = "index,follow") -> str:
    jsonld = jsonld or []
    ld_html = "\n".join(
        f'    <script type="application/ld+json">{json.dumps(block, ensure_ascii=False)}</script>' for block in jsonld
    )
    og_image = f"{SITE}/assets/images/agency-support.png"
    return f"""<!doctype html>
<html lang="en">
<head>
    <meta charset="utf-8" />
    <meta name="viewport" content="width=device-width, initial-scale=1" />
    <meta name="robots" content="{robots}" />
    <title>{esc(title)}</title>
    <meta name="description" content="{esc(description)}" />
    <link rel="canonical" href="{esc(canonical)}" />
    <meta property="og:type" content="website" />
    <meta property="og:title" content="{esc(title)}" />
    <meta property="og:description" content="{esc(description)}" />
    <meta property="og:url" content="{esc(canonical)}" />
    <meta property="og:image" content="{og_image}" />
    <meta name="twitter:card" content="summary_large_image" />
    <meta name="twitter:title" content="{esc(title)}" />
    <meta name="twitter:description" content="{esc(description)}" />
    <meta name="twitter:image" content="{og_image}" />
{ld_html}
    <link rel="stylesheet" href="/_next/static/css/94d09609ce7bad81.css" />
    <link rel="stylesheet" href="/full-replica.css" />
    <link rel="stylesheet" href="/seo-pages.css" />
</head>
<body class="bf-target-replica">
<div class="bf-compliance-banner">For Research &amp; B2B Supply Only — not for human or veterinary use.</div>
{HEADER}
<main class="min-h-screen">
{body}
</main>
{FOOTER}
<script src="/analytics.js" defer></script>
<script src="/full-replica.js" defer></script>
</body>
</html>
"""


def disclaimer_html() -> str:
    return (
        '<div class="seo-disclaimer"><strong>For Research &amp; B2B Supply Only.</strong> '
        "PepTide Pro supplies lyophilized peptide materials to qualified wholesale buyers, distributors, laboratories and OEM partners. "
        "Products are not medicines, are not intended for human or veterinary use, and are not offered to diagnose, treat, cure or prevent any disease. "
        "Buyers are responsible for destination-market import rules and lawful research or manufacturing use.</div>"
    )


def price_number(price: str) -> float | None:
    if not price:
        return None
    try:
        return float(price.replace("$", ""))
    except ValueError:
        return None


def write_product_pages(catalog: dict[str, dict]) -> None:
    products = list(catalog.values())
    for product in products:
        related = [p for p in products if p["slug"] != product["slug"] and p["category"] == product["category"]][:6]
        if len(related) < 4:
            related += [p for p in products if p["slug"] != product["slug"] and p not in related][: 6 - len(related)]
        prices = [price_number(v["price"]) for v in product["variants"] if price_number(v["price"]) is not None]
        rows = "".join(
            f"<tr><td>{esc(v['card_name'])}</td><td>{esc(v['spec'] or 'Lyophilized vial / kit')}</td><td>{esc(v['price'] or 'Quote on WhatsApp')}</td></tr>"
            for v in product["variants"]
        )
        related_html = "".join(
            f'<a href="/peptides/{p["slug"]}/"><img src="{esc(p["image"])}" alt="{esc(p["name"])}"/><strong>{esc(p["name"])}</strong></a>'
            for p in related
        )
        cat = CATEGORY_PAGES.get(product["category"])
        cat_link = f'/peptides/{product["category"]}/' if cat else "/peptides/"
        cat_name = cat["name"] if cat else "Peptide catalog"
        blurb = PRODUCT_BLURBS.get(
            product["name"],
            f"{product['name']} is supplied by PepTide Pro as a lyophilized research peptide for wholesale, distributor and OEM procurement.",
        )
        title = f"{product['name']} Wholesale | HPLC ≥99% Peptide Supplier | PepTide Pro"
        desc = (
            f"Buy {product['name']} wholesale from PepTide Pro. Lyophilized vials, HPLC ≥99% purity, COA documentation, "
            f"factory-direct bulk pricing, MOQ support and global shipping for B2B buyers and distributors."
        )
        canonical = f"{SITE}/peptides/{product['slug']}/"
        offer = {
            "@type": "AggregateOffer",
            "priceCurrency": "USD",
            "availability": "https://schema.org/InStock",
            "url": canonical,
            "offerCount": max(len(product["variants"]), 1),
        }
        if prices:
            offer["lowPrice"] = f"{min(prices):.2f}"
            offer["highPrice"] = f"{max(prices):.2f}"
        jsonld = [
            {
                "@context": "https://schema.org",
                "@type": "Product",
                "name": product["name"],
                "image": SITE + product["image"] if product["image"].startswith("/") else product["image"],
                "description": desc,
                "sku": product["slug"],
                "brand": {"@type": "Brand", "name": BRAND},
                "category": cat_name,
                "offers": offer,
            },
            {
                "@context": "https://schema.org",
                "@type": "BreadcrumbList",
                "itemListElement": [
                    {"@type": "ListItem", "position": 1, "name": "Home", "item": f"{SITE}/"},
                    {"@type": "ListItem", "position": 2, "name": "Peptides", "item": f"{SITE}/peptides/"},
                    {"@type": "ListItem", "position": 3, "name": product["name"], "item": canonical},
                ],
            },
        ]
        body = f"""
<article class="seo-wrap">
  <p class="seo-kicker"><a href="/peptides/">Peptide catalog</a> · <a href="{cat_link}">{esc(cat_name)}</a></p>
  <div class="seo-product-hero">
    <img src="{esc(product['image'])}" alt="{esc(product['name'])} lyophilized peptide vial" />
    <div>
      <h1>{esc(product['name'])} Wholesale Supply</h1>
      <p class="seo-lead">{esc(blurb)} PepTide Pro provides factory-direct B2B quotations with HPLC purity data, COA packs and export coordination.</p>
      <div class="seo-cta">
        <a class="seo-btn primary" href="{wa_link(f"Hello PepTide Pro, I want wholesale price, MOQ, COA and shipping for {product['name']}.")}" target="_blank" rel="noopener">WhatsApp wholesale inquiry</a>
        <a class="seo-btn secondary" href="/wholesale/">Wholesale program</a>
        <a class="seo-btn secondary" href="/distributor/">Distributor program</a>
      </div>
    </div>
  </div>
  <div class="seo-grid two">
    <section class="seo-card">
      <h2>Vial specifications</h2>
      <table class="seo-specs"><thead><tr><th>Catalog listing</th><th>Pack</th><th>Listed kit price</th></tr></thead><tbody>{rows}</tbody></table>
      <p>Listed kit prices are catalog references. Final wholesale, distributor and OEM pricing depends on quantity, destination and documentation.</p>
    </section>
    <section class="seo-card">
      <h2>Quality, packing and shipping</h2>
      <ul>
        <li>HPLC purity target ≥99% with batch Certificate of Analysis</li>
        <li>Lyophilized powder in sealed vials, typically supplied as 10-vial kits</li>
        <li>MOQ confirmed per SKU for wholesale and distributor orders</li>
        <li>Global shipping for qualified B2B buyers, with tracking after dispatch</li>
        <li>OEM / private-label packing available for approved partners</li>
      </ul>
      <p><a href="/quality-coa/">HPLC, COA and shipping FAQ</a> · <a href="/oem-private-label/">OEM manufacturing</a></p>
    </section>
  </div>
  <section class="seo-card" style="margin-top:24px">
    <h2>Related peptides</h2>
    <div class="seo-related">{related_html}</div>
  </section>
  {disclaimer_html()}
</article>
"""
        out = ROOT / "peptides" / product["slug"] / "index.html"
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(page_shell(title, desc, canonical, body, jsonld), encoding="utf-8")


def write_category_pages(catalog: dict[str, dict]) -> None:
    for slug, meta in CATEGORY_PAGES.items():
        items = [p for p in catalog.values() if p["category"] == slug]
        cards = "".join(
            f'<a href="/peptides/{p["slug"]}/"><img src="{esc(p["image"])}" alt="{esc(p["name"])}"/><strong>{esc(p["name"])}</strong><div>{len(p["variants"])} catalog listing(s)</div></a>'
            for p in sorted(items, key=lambda x: x["name"])
        )
        canonical = f"{SITE}/peptides/{slug}/"
        jsonld = [
            {
                "@context": "https://schema.org",
                "@type": "CollectionPage",
                "name": meta["h1"],
                "url": canonical,
                "description": meta["desc"],
            }
        ]
        body = f"""
<section class="seo-wrap">
  <p class="seo-kicker">B2B peptide category</p>
  <h1>{esc(meta['h1'])}</h1>
  <p class="seo-lead">{esc(meta['copy'])}</p>
  <div class="seo-cta">
    <a class="seo-btn primary" href="{wa_link(f"Hello PepTide Pro, please send wholesale pricing for {meta['name']} peptides.")}" target="_blank" rel="noopener">Request category price list</a>
    <a class="seo-btn secondary" href="/peptides/">Full catalog</a>
  </div>
  <div class="seo-cat-grid">{cards}</div>
  {disclaimer_html()}
</section>
"""
        out = ROOT / "peptides" / slug / "index.html"
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(page_shell(meta["title"], meta["desc"], canonical, body, jsonld), encoding="utf-8")


def write_b2b_pages() -> None:
    pages = {
        "wholesale": {
            "title": "Global Peptide Wholesale & Bulk Supply | PepTide Pro",
            "h1": "Global Peptide Wholesale and Bulk Supply",
            "desc": "PepTide Pro supplies factory-direct wholesale peptides worldwide: HPLC ≥99% purity, COA documentation, kit and bulk MOQ, lyophilized packing and export shipping for B2B buyers.",
            "body": f"""
<section class="seo-wrap">
  <p class="seo-kicker">B2B wholesale</p>
  <h1>Global Peptide Wholesale and Bulk Supply</h1>
  <p class="seo-lead">PepTide Pro is a global B2B peptide manufacturer and wholesale supplier for importers, laboratories, clinic-supply companies and regional distributors. We quote factory-direct bulk pricing on lyophilized research peptides with HPLC documentation.</p>
  <div class="seo-grid two">
    <div class="seo-card"><h2>What wholesale buyers receive</h2><ul><li>HPLC ≥99% purity target and batch COA</li><li>Lyophilized powder vials and 10-vial kits</li><li>Mixed-SKU quotations and repeat-order planning</li><li>Export packing and tracked global shipping</li><li>WhatsApp sales desk: {WA_DISPLAY}</li></ul></div>
    <div class="seo-card"><h2>How to request a quote</h2><ol class="seo-steps"><li>Send company name, destination country and SKU list.</li><li>Confirm MOQ, documentation and packing.</li><li>Receive wholesale pricing and lead time.</li><li>Approve the order and shipping method.</li></ol></div>
  </div>
  <div class="seo-cta"><a class="seo-btn primary" href="{wa_link("Hello PepTide Pro, I am a wholesale buyer. Please send bulk pricing, MOQ and COA.")}" target="_blank" rel="noopener">WhatsApp wholesale desk</a><a class="seo-btn secondary" href="/peptides/">Browse catalog</a></div>
  {disclaimer_html()}
</section>
""",
        },
        "distributor": {
            "title": "Peptide Distributor & Regional Agent Program | PepTide Pro",
            "h1": "Global Peptide Distributor and Regional Agent Program",
            "desc": "Become a PepTide Pro peptide distributor or regional agent. Territory support, wholesale margins, MOQ guidance, COA documentation, onboarding steps and global supply for qualified B2B partners.",
            "body": f"""
<section class="seo-wrap">
  <p class="seo-kicker">Distributor / agent recruitment</p>
  <h1>Global Peptide Distributor and Regional Agent Program</h1>
  <p class="seo-lead">PepTide Pro recruits qualified regional distributors and agents who can serve wholesale peptide demand in their market. Partners receive catalog access, documentation support and factory-direct supply terms.</p>
  <div class="seo-grid two">
    <div class="seo-card"><h2>Program support</h2><ul><li>Territory discussion for qualified B2B partners</li><li>Wholesale margin structure based on volume and market</li><li>MOQ guidance for starter and replenishment orders</li><li>COA, packing photos and catalog assets</li><li>OEM / private-label path after onboarding</li></ul></div>
    <div class="seo-card"><h2>Onboarding steps</h2><ol class="seo-steps"><li>Submit company profile, country and sales channels on WhatsApp.</li><li>Review catalog, compliance rules and starter MOQ.</li><li>Confirm first order, documents and shipping lane.</li><li>Launch local wholesale or agent sales with replenishment support.</li></ol></div>
  </div>
  <div class="seo-cta"><a class="seo-btn primary" href="{wa_link("Hello PepTide Pro, I want to become a regional peptide distributor or agent. Please send territory and margin terms.")}" target="_blank" rel="noopener">Apply as distributor / agent</a><a class="seo-btn secondary" href="/wholesale/">Wholesale supply</a></div>
  {disclaimer_html()}
</section>
""",
        },
        "oem-private-label": {
            "title": "Peptide OEM, White-Label & Private Label Manufacturing | PepTide Pro",
            "h1": "Peptide OEM, White-Label and Private Label Manufacturing",
            "desc": "PepTide Pro provides peptide OEM, white-label and private-label manufacturing for qualified B2B partners: lyophilized vials, custom packing, COA documentation, MOQ and global shipping.",
            "body": f"""
<section class="seo-wrap">
  <p class="seo-kicker">OEM / private label</p>
  <h1>Peptide OEM, White-Label and Private Label Manufacturing</h1>
  <p class="seo-lead">Qualified brands and distributors can request private-label lyophilized peptide packing, custom kit configuration and documentation support. PepTide Pro confirms feasibility, MOQ and artwork requirements before production.</p>
  <div class="seo-grid two">
    <div class="seo-card"><h2>OEM options</h2><ul><li>White-label vial and kit packing</li><li>Private-label carton and insert coordination</li><li>Selected catalog peptides and blend SKUs</li><li>Batch COA supplied with production lots</li><li>Export packing for the destination market</li></ul></div>
    <div class="seo-card"><h2>Project checklist</h2><ul><li>Target SKUs and fill strengths</li><li>Annual or first-order volume</li><li>Label language and market</li><li>Required documents and shipping terms</li></ul></div>
  </div>
  <div class="seo-cta"><a class="seo-btn primary" href="{wa_link("Hello PepTide Pro, I need OEM / private label peptide manufacturing. Please send MOQ and packing options.")}" target="_blank" rel="noopener">Discuss OEM project</a><a class="seo-btn secondary" href="/quality-coa/">Quality and COA</a></div>
  {disclaimer_html()}
</section>
""",
        },
        "quality-coa": {
            "title": "HPLC Purity Testing, COA Documentation & Global Shipping FAQ | PepTide Pro",
            "h1": "HPLC Purity Testing, COA Documentation and Global Shipping",
            "desc": "PepTide Pro quality FAQ: HPLC ≥99% purity testing, Certificate of Analysis packs, lyophilized peptide handling, wholesale MOQ and global shipping for B2B buyers and distributors.",
            "body": f"""
<section class="seo-wrap">
  <p class="seo-kicker">Quality and logistics</p>
  <h1>HPLC Purity Testing, COA Documentation and Global Shipping</h1>
  <p class="seo-lead">B2B buyers and distributors use this page to confirm how PepTide Pro documents peptide batches, packs lyophilized vials and coordinates export shipping.</p>
  <div class="seo-grid two">
    <div class="seo-card"><h2>Quality documents</h2><ul><li>HPLC purity target ≥99% on catalog peptides</li><li>Certificate of Analysis available per batch</li><li>Identity and appearance checks before dispatch</li><li>COA copies sent with wholesale document packs</li></ul></div>
    <div class="seo-card"><h2>Shipping FAQ</h2><ul><li>Lyophilized powder is packed in sealed vials and kits</li><li>Global shipping is arranged for qualified B2B orders</li><li>Tracking is shared after dispatch</li><li>Destination import rules remain the buyer's responsibility</li><li>MOQ and lead time are confirmed on WhatsApp</li></ul></div>
  </div>
  <div class="seo-cta"><a class="seo-btn primary" href="{wa_link("Hello PepTide Pro, please send COA samples, HPLC information and shipping options.")}" target="_blank" rel="noopener">Request COA and shipping details</a><a class="seo-btn secondary" href="/wholesale/">Wholesale supply</a></div>
  {disclaimer_html()}
</section>
""",
        },
    }
    for slug, meta in pages.items():
        canonical = f"{SITE}/{slug}/"
        jsonld = [{"@context": "https://schema.org", "@type": "WebPage", "name": meta["h1"], "url": canonical, "description": meta["desc"]}]
        out = ROOT / slug / "index.html"
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(page_shell(meta["title"], meta["desc"], canonical, meta["body"], jsonld), encoding="utf-8")


def write_privacy_and_404() -> None:
    privacy_body = f"""
<section class="seo-wrap">
  <p class="seo-kicker">Legal</p>
  <h1>Privacy Policy</h1>
  <p class="seo-lead">This policy explains how PepTide Pro handles information submitted through bfmedi.com. WhatsApp is the primary contact channel. The website does not operate a customer email inbox.</p>
  <div class="seo-card">
    <h2>Information we receive</h2>
    <p>If you use the contact form, your browser opens WhatsApp with the name, company or country, inquiry type and message you entered. WhatsApp then processes that message under its own terms. We use inquiry details only to answer wholesale, distributor, OEM or documentation requests.</p>
    <h2>Analytics</h2>
    <p>The site uses Google Analytics 4 measurement ID G-RSWZGCXPY1 to understand page visits and WhatsApp click events. Analytics data is used to improve the B2B website.</p>
    <h2>Cookies and logs</h2>
    <p>Standard hosting and analytics cookies or similar technologies may be used to operate the site and measure traffic. We do not sell personal information.</p>
    <h2>Contact</h2>
    <p>Privacy questions can be sent on WhatsApp at <a href="{wa_link("Hello PepTide Pro, I have a privacy question about bfmedi.com.")}">{WA_DISPLAY}</a>.</p>
  </div>
</section>
"""
    (ROOT / "privacy-policy").mkdir(parents=True, exist_ok=True)
    (ROOT / "privacy-policy" / "index.html").write_text(
        page_shell(
            "Privacy Policy | PepTide Pro",
            "Privacy Policy for PepTide Pro bfmedi.com, covering WhatsApp inquiries, contact-form data and Google Analytics.",
            f"{SITE}/privacy-policy/",
            privacy_body,
            [{"@context": "https://schema.org", "@type": "WebPage", "name": "Privacy Policy", "url": f"{SITE}/privacy-policy/"}],
        ),
        encoding="utf-8",
    )
    not_found = page_shell(
        "Page not found | PepTide Pro",
        "The requested PepTide Pro page was not found. Browse the peptide catalog, wholesale program or contact WhatsApp.",
        f"{SITE}/404.html",
        f"""
<section class="seo-wrap">
  <p class="seo-kicker">404</p>
  <h1>Page not found</h1>
  <p class="seo-lead">This URL is not a PepTide Pro page. Use the catalog or WhatsApp desk to continue.</p>
  <div class="seo-cta">
    <a class="seo-btn primary" href="/">Homepage</a>
    <a class="seo-btn secondary" href="/peptides/">Peptide catalog</a>
    <a class="seo-btn secondary" href="{wa_link("Hello PepTide Pro, I need help finding the right page.")}" target="_blank" rel="noopener">WhatsApp {WA_DISPLAY}</a>
  </div>
</section>
""",
        robots="noindex,follow",
    )
    (ROOT / "404.html").write_text(not_found, encoding="utf-8")


INNER_SEO = {
    "peptides/index.html": (
        "Wholesale Peptide Catalog | Research Peptides for B2B Buyers | PepTide Pro",
        "Browse the PepTide Pro wholesale peptide catalog: GLP-1, recovery, cosmetic, bioregulator and blend peptides with HPLC ≥99%, COA, MOQ and global shipping.",
        f"{SITE}/peptides/",
    ),
    "peptides/page/2/index.html": (
        "Peptide Catalog Page 2 | Wholesale Research Peptides | PepTide Pro",
        "Page 2 of the PepTide Pro wholesale peptide catalog for B2B buyers, distributors and OEM partners.",
        f"{SITE}/peptides/page/2/",
    ),
    "peptides/page/3/index.html": (
        "Peptide Catalog Page 3 | Wholesale Research Peptides | PepTide Pro",
        "Page 3 of the PepTide Pro wholesale peptide catalog with lyophilized research peptides, COA and bulk supply.",
        f"{SITE}/peptides/page/3/",
    ),
    "peptides/page/4/index.html": (
        "Peptide Catalog Page 4 | Wholesale Research Peptides | PepTide Pro",
        "Page 4 of the PepTide Pro wholesale peptide catalog for international B2B procurement.",
        f"{SITE}/peptides/page/4/",
    ),
    "peptides/page/5/index.html": (
        "Peptide Catalog Page 5 | Wholesale Research Peptides | PepTide Pro",
        "Page 5 of the PepTide Pro wholesale peptide catalog covering additional research peptide SKUs.",
        f"{SITE}/peptides/page/5/",
    ),
    "peptides/page/6/index.html": (
        "Peptide Catalog Page 6 | Wholesale Research Peptides | PepTide Pro",
        "Page 6 of the PepTide Pro wholesale peptide catalog for factory-direct B2B supply.",
        f"{SITE}/peptides/page/6/",
    ),
    "popular-peptides/index.html": (
        "Popular Wholesale Peptides | Tirzepatide, Semaglutide, BPC-157 | PepTide Pro",
        "Popular PepTide Pro wholesale peptides including high-demand GLP-1, recovery and research SKUs with COA, MOQ and global shipping.",
        f"{SITE}/popular-peptides/",
    ),
    "company/index.html": (
        "About PepTide Pro | Global B2B Peptide Manufacturer and Supplier",
        "Learn about PepTide Pro, a global B2B peptide manufacturer and wholesale supplier offering HPLC-tested lyophilized peptides, COA documentation and distributor programs.",
        f"{SITE}/company/",
    ),
    "contact/index.html": (
        "Contact PepTide Pro | WhatsApp Wholesale and Distributor Desk",
        "Contact PepTide Pro on WhatsApp +852 5491 2867 for wholesale pricing, distributor programs, OEM projects, COA and MOQ. No email inbox is used.",
        f"{SITE}/contact/",
    ),
    "applications/index.html": (
        "Peptide Research Application Areas | B2B Catalog Guide | PepTide Pro",
        "Overview of PepTide Pro peptide research application areas for B2B catalog planning, including metabolic, recovery, cosmetic and laboratory supply categories.",
        f"{SITE}/applications/",
    ),
    "peptide-information/index.html": (
        "Peptide Information for Wholesale Buyers | PepTide Pro",
        "Peptide information for PepTide Pro wholesale buyers: lyophilized handling, documentation, catalog structure and B2B procurement notes.",
        f"{SITE}/peptide-information/",
    ),
    "peptide-research/index.html": (
        "Peptide Research Supply Notes | PepTide Pro B2B Catalog",
        "Research-use notes for PepTide Pro catalog peptides, including documentation, packing and B2B compliance for laboratories and distributors.",
        f"{SITE}/peptide-research/",
    ),
}


def seo_head_inject(html_text: str, title: str, desc: str, canonical: str) -> str:
    html_text = re.sub(r'\s*<meta name="robots" content="noindex,follow"\s*/>', "", html_text)
    html_text = re.sub(r"<title>.*?</title>", f"<title>{esc(title)}</title>", html_text, count=1, flags=re.S)
    injection = f"""
    <meta name="robots" content="index,follow" />
    <meta name="description" content="{esc(desc)}" />
    <link rel="canonical" href="{esc(canonical)}" />
    <meta property="og:type" content="website" />
    <meta property="og:title" content="{esc(title)}" />
    <meta property="og:description" content="{esc(desc)}" />
    <meta property="og:url" content="{esc(canonical)}" />
    <meta property="og:image" content="{SITE}/assets/images/agency-support.png" />
    <meta name="twitter:card" content="summary_large_image" />
    <meta name="twitter:title" content="{esc(title)}" />
    <meta name="twitter:description" content="{esc(desc)}" />
"""
    if 'name="description"' not in html_text:
        html_text = html_text.replace("</title>", "</title>" + injection, 1)
    if "/seo-pages.css" not in html_text:
        html_text = html_text.replace("</head>", '    <link rel="stylesheet" href="/seo-pages.css" />\n  </head>', 1)
    return html_text


NAV_OLD = '<a class="whitespace-nowrap px-3 py-2.5 text-[16px] text-[rgb(23,23,23)] transition hover:text-gray-500" href="/popular-peptides/">Popular Peptides</a>'
NAV_NEW = NAV_OLD + '<a class="whitespace-nowrap px-3 py-2.5 text-[16px] text-[rgb(23,23,23)] transition hover:text-gray-500" href="/wholesale/">Wholesale</a><a class="whitespace-nowrap px-3 py-2.5 text-[16px] text-[rgb(23,23,23)] transition hover:text-gray-500" href="/distributor/">Distributors</a><a class="whitespace-nowrap px-3 py-2.5 text-[16px] text-[rgb(23,23,23)] transition hover:text-gray-500" href="/oem-private-label/">OEM</a><a class="whitespace-nowrap px-3 py-2.5 text-[16px] text-[rgb(23,23,23)] transition hover:text-gray-500" href="/quality-coa/">Quality &amp; COA</a>'

FOOTER_LINKS_OLD = '<li><a class="text-sm text-gray-700 transition hover:text-[#4da6ff]" href="/contact/">Contact Us</a></li></ul></div>'
FOOTER_LINKS_NEW = (
    '<li><a class="text-sm text-gray-700 transition hover:text-[#4da6ff]" href="/wholesale/">Wholesale</a></li>'
    '<li><a class="text-sm text-gray-700 transition hover:text-[#4da6ff]" href="/distributor/">Distributors</a></li>'
    '<li><a class="text-sm text-gray-700 transition hover:text-[#4da6ff]" href="/oem-private-label/">OEM / Private Label</a></li>'
    '<li><a class="text-sm text-gray-700 transition hover:text-[#4da6ff]" href="/quality-coa/">Quality &amp; COA</a></li>'
    '<li><a class="text-sm text-gray-700 transition hover:text-[#4da6ff]" href="/contact/">Contact Us</a></li>'
    '<li><a class="text-sm text-gray-700 transition hover:text-[#4da6ff]" href="/privacy-policy/">Privacy Policy</a></li></ul></div>'
)


def patch_brand(html_text: str) -> str:
    replacements = [
        ("PEPTI SOURCE™", BRAND),
        ("PEPTI SOURCE", BRAND),
        ("PeptiSources", BRAND),
        ("PeptiSource", BRAND),
        ("Peptisource™", BRAND),
        ("Peptisource Co., Ltd.", BRAND),
        ("Peptisource", BRAND),
        ("peptisource", "peptide-pro"),
    ]
    for old, new in replacements:
        html_text = html_text.replace(old, new)
    html_text = html_text.replace('alt="PepTide Pro"', f'alt="{BRAND}"')
    html_text = html_text.replace('href="/contact/">Privacy Policy', 'href="/privacy-policy/">Privacy Policy')
    html_text = html_text.replace("mailto:COA and MOQ on request", WA)
    return html_text


def patch_product_links(html_text: str, catalog: dict[str, dict]) -> str:
    card_map = {}
    for product in catalog.values():
        for card_name in product["card_names"]:
            card_map[card_name] = f"/peptides/{product['slug']}/"

    def replace_card(match: re.Match) -> str:
        block = match.group(0)
        alt = re.search(r'alt="([^"]+)"', block)
        if not alt:
            return block
        href = card_map.get(html.unescape(alt.group(1)))
        if not href:
            return block
        return block.replace('href="/contact/"', f'href="{href}"')

    html_text = re.sub(r'<div class="target-product-card[\s\S]*?</div></div></div>', replace_card, html_text)

    def replace_hero(match: re.Match) -> str:
        name = html.unescape(match.group(2))
        product_name = canonical_product(name, "")
        slug = slugify(product_name)
        href = f"/peptides/{slug}/" if slug in catalog else "/peptides/"
        return f'{match.group(1)}{href}{match.group(3)}'

    html_text = re.sub(
        r'(<a class="line-clamp-1 text-sm font-semibold text-white hover:text-teal-accent" href=")\/contact\/(">.*?<\/a>)',
        lambda m: m.group(1) + (f"/peptides/{slugify(canonical_product(html.unescape(re.sub('<[^>]+>', '', m.group(0).split('>')[1].split('<')[0])), ''))}/" if True else "/peptides/") + m.group(2)[0:0] + '">' + m.group(0).split(">", 1)[1],
        html_text,
    )
    # simpler hero replacement
    html_text = html_text.replace(
        'href="/contact/">Retatrutide 60mg',
        'href="/peptides/retatrutide/">Retatrutide 60mg',
    )
    html_text = html_text.replace(
        'href="/contact/">Retatrutid 60mg',
        'href="/peptides/retatrutide/">Retatrutide 60mg',
    )
    return html_text


def patch_popular_home(html_text: str) -> str:
    mapping = {
        "Semaglutide 10mg": "/peptides/semaglutide/",
        "Semaglutide 5mg": "/peptides/semaglutide/",
        "Semaglutide 20mg": "/peptides/semaglutide/",
        "Tirzepatide 45mg": "/peptides/tirzepatide/",
        "Tirzepatide 10mg": "/peptides/tirzepatide/",
        "BPC-157 10mg": "/peptides/bpc-157/",
    }
    for alt, href in mapping.items():
        html_text = html_text.replace(
            f'<img alt="{alt}"',
            f'<a href="{href}"><img alt="{alt}"',
        )
        html_text = html_text.replace(
            f'<p class="text-[#1a2332] font-medium text-sm text-center">{alt.split()[0]}</p>',
            f'<p class="text-[#1a2332] font-medium text-sm text-center"><a href="{href}">{alt.split()[0]}</a></p>',
        )
    return html_text


def patch_homepage(html_text: str) -> str:
    title = "Global B2B Peptide Manufacturer &amp; Wholesale Supplier | PepTide Pro"
    desc = "PepTide Pro is a global B2B peptide manufacturer, wholesale supplier and OEM partner. HPLC ≥99% purity, COA documentation, factory-direct bulk pricing, worldwide shipping and distributor recruitment."
    html_text = re.sub(r"<title>.*?</title>", f"<title>{title}</title>", html_text, count=1, flags=re.S)
    html_text = re.sub(
        r'<meta name="description" content="[^"]*"\s*/>',
        f'<meta name="description" content="{desc}" />',
        html_text,
        count=1,
    )
    html_text = html_text.replace("PepTide Pro | Peptide Supplier USA", "PepTide Pro | Global B2B Peptide Manufacturer")
    html_text = html_text.replace("Peptide Supplier USA &amp; Lyophilized Peptide Powder | PepTide Pro", "Global B2B Peptide Manufacturer &amp; Wholesale Supplier | PepTide Pro")
    html_text = html_text.replace("Peptide Supplier USA \\u0026 Lyophilized Peptide Powder | PepTide Pro", "Global B2B Peptide Manufacturer \\u0026 Wholesale Supplier | PepTide Pro")
    html_text = html_text.replace("peptide supplier USA", "global peptide wholesale supplier")
    html_text = html_text.replace("for US B2B and private inquiries", "for international wholesale buyers and regional distributors")
    html_text = html_text.replace("for US B2B buyers and private inquiries", "for international wholesale buyers and distributors")
    html_text = html_text.replace('"United States",\n                       "Worldwide"', '"Worldwide"')
    html_text = html_text.replace(
        '<h1 class="mb-4 text-[43px] font-normal leading-tight tracking-tight"><span class="text-white">PEPTI</span><span class="text-[#4da6ff]">SOURCE™</span></h1>',
        '<h1 class="mb-4 text-[43px] font-normal leading-tight tracking-tight"><span class="text-white">PepTide </span><span class="text-[#4da6ff]">Pro</span></h1>',
    )
    html_text = html_text.replace(
        '<h1 class="mb-4 text-[43px] font-normal leading-tight tracking-tight"><span class="text-white">PepTide </span><span class="text-[#4da6ff]">Pro</span></h1>',
        '<h1 class="mb-4 text-[43px] font-normal leading-tight tracking-tight">Global B2B Peptide Manufacturer, Wholesale Supplier and Distributor Partner</h1>',
    )
    html_text = html_text.replace("Premium Research Peptides", "Global B2B Peptide Supply")
    html_text = html_text.replace(
        "A top global source supplier for researching peptide products",
        "Factory-direct wholesale peptides for international buyers, distributors and OEM partners",
    )
    html_text = html_text.replace(
        "High-purity peptide products with strict quality standards, third-party testing and reliable global delivery",
        "HPLC ≥99% purity, COA documentation, bulk pricing, global shipping and regional agent programs",
    )
    html_text = html_text.replace(">Learn More<svg", ">Distributor Program<svg")
    html_text = html_text.replace(
        '<a class="inline-flex items-center gap-2 rounded-[100px] border border-white/30 px-6 py-3 text-[13px] font-medium text-white transition hover:bg-white/10" href="/peptides/">Distributor Program',
        '<a class="inline-flex items-center gap-2 rounded-[100px] border border-white/30 px-6 py-3 text-[13px] font-medium text-white transition hover:bg-white/10" href="/distributor/">Distributor Program',
    )
    html_text = html_text.replace("The Highest Quality Peptides", "Wholesale Peptide Catalog")
    html_text = html_text.replace("About PepTide Pro", "About PepTide Pro")
    html_text = html_text.replace(
        "Your Premier Source for High-Purity Peptides with Unmatched Quality Assurance",
        "Factory-Direct Peptide Supply with HPLC Documentation and Global B2B Support",
    )
    strip = """<section class="bf-b2b-strip"><div class="inner"><a href="/wholesale/"><strong>Wholesale &amp; bulk supply</strong><span>Factory-direct pricing, MOQ and mixed-SKU quotations.</span></a><a href="/distributor/"><strong>Distributors &amp; agents</strong><span>Regional partner program with territory and margin support.</span></a><a href="/oem-private-label/"><strong>OEM / private label</strong><span>White-label lyophilized packing for qualified brands.</span></a><a href="/quality-coa/"><strong>HPLC, COA &amp; shipping</strong><span>Purity documentation and global B2B logistics FAQ.</span></a></div></section>"""
    if "bf-b2b-strip" not in html_text:
        html_text = html_text.replace("</section><section id=\"products\"", "</section>" + strip + "<section id=\"products\"", 1)
    if "For Research &amp; B2B Supply Only" not in html_text:
        html_text = html_text.replace("<body class=\"bf-target-replica\">", "<body class=\"bf-target-replica\"><div class=\"bf-compliance-banner\">For Research &amp; B2B Supply Only — not for human or veterinary use.</div>", 1)
    if "/seo-pages.css" not in html_text:
        html_text = html_text.replace("</head>", '    <link rel="stylesheet" href="/seo-pages.css" />\n  </head>', 1)
    html_text = html_text.replace(
        '{"@type": "ListItem", "position": 1, "name": "Research peptides", "url": "https://bfmedi.com/#products"}',
        '{"@type": "ListItem", "position": 1, "name": "Wholesale peptide catalog", "url": "https://bfmedi.com/peptides/"}',
    )
    return html_text


CONTACT_FORM = f"""<form class="space-y-5" id="bf-contact-form">
<div class="grid gap-5 sm:grid-cols-2">
<div><label for="name" class="mb-1 block text-sm font-medium text-gray-700">Name</label><input id="name" type="text" required placeholder="Your name" class="w-full border-none bg-gray-100 px-3 text-sm outline-none focus:ring-1 focus:ring-teal-accent h-[52px]" name="name"/></div>
<div><label for="company" class="mb-1 block text-sm font-medium text-gray-700">Company / Country</label><input id="company" type="text" required placeholder="Company and country" class="w-full border-none bg-gray-100 px-3 text-sm outline-none focus:ring-1 focus:ring-teal-accent h-[52px]" name="company"/></div>
</div>
<div><label for="inquiry" class="mb-1 block text-sm font-medium text-gray-700">Inquiry type</label>
<select id="inquiry" name="inquiry" required class="w-full border-none bg-gray-100 px-3 text-sm outline-none focus:ring-1 focus:ring-teal-accent h-[52px]">
<option value="Wholesale Buyer">Wholesale Buyer</option>
<option value="Regional Distributor">Regional Distributor</option>
<option value="OEM Private Label">OEM Private Label</option>
</select></div>
<div><label for="comment" class="mb-1 block text-sm font-medium text-gray-700">Message</label><textarea id="comment" name="comment" rows="5" required placeholder="Products, MOQ, destination and documentation needed" class="w-full border-none bg-gray-100 px-3 text-sm outline-none focus:ring-1 focus:ring-teal-accent resize-none py-3"></textarea></div>
<p class="text-sm text-gray-600">Submitting opens WhatsApp with your inquiry pre-filled. PepTide Pro does not use email for sales contact.</p>
<button type="submit" class="rounded-lg bg-[rgb(26,92,226)] px-6 py-3 font-medium text-white transition hover:opacity-90">Send on WhatsApp</button>
</form>"""


def patch_contact(html_text: str) -> str:
    html_text = re.sub(r"<form class=\"space-y-5\">[\s\S]*?</form>", CONTACT_FORM, html_text, count=1)
    html_text = re.sub(
        r'<li><p class="text-xl font-bold text-\[rgb\(23,23,23\)\]">Email</p><a href="[^"]+" class="text-base text-\[rgb\(26,92,226\)\] hover:underline">COA and MOQ on request</a></li>',
        f'<li><p class="text-xl font-bold text-[rgb(23,23,23)]">Primary channel</p><p class="text-base text-gray-600">WhatsApp {WA_DISPLAY} — wholesale, distributor and OEM inquiries.</p></li>',
        html_text,
        count=1,
    )
    html_text = html_text.replace(
        '<a href="mailto:COA and MOQ on request" class="text-base text-[rgb(26,92,226)] hover:underline">COA and MOQ on request</a>',
        f'<a href="{wa_link("Hello PepTide Pro, please send price, MOQ, COA and product documents.")}" class="text-base text-[rgb(26,92,226)] hover:underline">WhatsApp {WA_DISPLAY}</a>',
    )
    return html_text


LANG_NAV = {
    "de": ('<a href="/peptides/">Katalog</a><a href="/wholesale/">Großhandel</a><a href="/distributor/">Distributoren</a>', "WhatsApp"),
    "es": ('<a href="/peptides/">Catálogo</a><a href="/wholesale/">Mayorista</a><a href="/distributor/">Distribuidores</a>', "WhatsApp"),
    "ru": ('<a href="/peptides/">Каталог</a><a href="/wholesale/">Опт</a><a href="/distributor/">Дистрибьюторы</a>', "WhatsApp"),
    "kk": ('<a href="/peptides/">Каталог</a><a href="/wholesale/">Көтерме</a><a href="/distributor/">Дистрибьюторлар</a>', "WhatsApp"),
    "uz": ('<a href="/peptides/">Katalog</a><a href="/wholesale/">Ulgurji</a><a href="/distributor/">Distribyutorlar</a>', "WhatsApp"),
    "th": ('<a href="/peptides/">แคตตาล็อก</a><a href="/wholesale/">ขายส่ง</a><a href="/distributor/">ผู้จัดจำหน่าย</a>', "WhatsApp"),
    "zh-hant": ('<a href="/peptides/">產品目錄</a><a href="/wholesale/">批發</a><a href="/distributor/">經銷商</a>', "WhatsApp"),
    "vi": ('<a href="/peptides/">Danh mục</a><a href="/wholesale/">Bán sỉ</a><a href="/distributor/">Nhà phân phối</a>', "WhatsApp"),
    "ar": ('<a href="/peptides/">الكتالوج</a><a href="/wholesale/">الجملة</a><a href="/distributor/">الموزعون</a>', "WhatsApp"),
}


def patch_language_page(path: Path) -> None:
    html_text = path.read_text(encoding="utf-8")
    html_text = patch_brand(html_text)
    lang = path.parent.name
    extra, _ = LANG_NAV[lang]
    if 'href="/peptides/"' not in html_text:
        html_text = html_text.replace('<nav class="nav-links" aria-label="Main navigation">', f'<nav class="nav-links" aria-label="Main navigation">{extra}', 1)
        html_text = html_text.replace('<div class="mobile-menu" id="mobileMenu">', f'<div class="mobile-menu" id="mobileMenu">{extra}', 1)
    html_text = html_text.replace("https://bfmedi.com/assets/logo.svg", f"{SITE}/assets/logo.svg")
    path.write_text(html_text, encoding="utf-8")


def patch_replica_pages(catalog: dict[str, dict]) -> None:
    replica = [
        ROOT / "index.html",
        ROOT / "peptides" / "index.html",
        ROOT / "popular-peptides" / "index.html",
        ROOT / "company" / "index.html",
        ROOT / "contact" / "index.html",
        ROOT / "applications" / "index.html",
        ROOT / "peptide-information" / "index.html",
        ROOT / "peptide-research" / "index.html",
        *[ROOT / "peptides" / "page" / str(i) / "index.html" for i in range(2, 7)],
    ]
    for path in replica:
        html_text = path.read_text(encoding="utf-8")
        rel = str(path.relative_to(ROOT))
        html_text = patch_brand(html_text)
        if NAV_NEW not in html_text:
            html_text = html_text.replace(NAV_OLD, NAV_NEW)
        if "/wholesale/" not in html_text.split("<footer", 1)[-1]:
            html_text = html_text.replace(FOOTER_LINKS_OLD, FOOTER_LINKS_NEW)
        html_text = patch_product_links(html_text, catalog)
        if rel in INNER_SEO:
            title, desc, canonical = INNER_SEO[rel]
            html_text = seo_head_inject(html_text, title, desc, canonical)
        if rel == "index.html":
            html_text = patch_homepage(html_text)
            html_text = patch_popular_home(html_text)
        if rel == "contact/index.html":
            html_text = patch_contact(html_text)
        if rel != "index.html" and "bf-compliance-banner" not in html_text:
            html_text = html_text.replace(
                '<body class="bf-target-replica">',
                '<body class="bf-target-replica"><div class="bf-compliance-banner">For Research &amp; B2B Supply Only — not for human or veterinary use.</div>',
                1,
            )
        # unique h1 already present; add catalog category links on peptides index
        if rel == "peptides/index.html" and "GLP-1 / Weight Management" not in html_text:
            links = "".join(
                f'<a class="seo-btn secondary" href="/peptides/{slug}/">{esc(meta["name"])}</a>'
                for slug, meta in CATEGORY_PAGES.items()
            )
            html_text = html_text.replace(
                "<main class=\"min-h-screen\">",
                f'<main class="min-h-screen"><div class="seo-wrap" style="padding-bottom:0"><p class="seo-kicker">Catalog categories</p><div class="seo-cta">{links}</div></div>',
                1,
            )
        path.write_text(html_text, encoding="utf-8")


def write_sitemap(catalog: dict[str, dict]) -> None:
    urls = [
        "/",
        "/de/",
        "/es/",
        "/ru/",
        "/kk/",
        "/uz/",
        "/th/",
        "/zh-hant/",
        "/vi/",
        "/ar/",
        "/peptides/",
        "/peptides/page/2/",
        "/peptides/page/3/",
        "/peptides/page/4/",
        "/peptides/page/5/",
        "/peptides/page/6/",
        "/popular-peptides/",
        "/company/",
        "/contact/",
        "/applications/",
        "/peptide-information/",
        "/peptide-research/",
        "/wholesale/",
        "/distributor/",
        "/oem-private-label/",
        "/quality-coa/",
        "/privacy-policy/",
    ]
    urls += [f"/peptides/{slug}/" for slug in CATEGORY_PAGES]
    urls += [f"/peptides/{slug}/" for slug in sorted(catalog)]
    lines = [
        '<?xml version="1.0" encoding="UTF-8"?>',
        '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">',
    ]
    for url in urls:
        priority = "1.0" if url == "/" else "0.8" if url.count("/") <= 2 else "0.7"
        lines.append(
            f"  <url><loc>{SITE}{url}</loc><lastmod>{TODAY}</lastmod><changefreq>weekly</changefreq><priority>{priority}</priority></url>"
        )
    lines.append("</urlset>")
    (ROOT / "sitemap.xml").write_text("\n".join(lines) + "\n", encoding="utf-8")
    (ROOT / "robots.txt").write_text(
        "User-agent: *\nAllow: /\n\nSitemap: https://bfmedi.com/sitemap.xml\n",
        encoding="utf-8",
    )


def patch_js_css() -> None:
    js_path = ROOT / "full-replica.js"
    js = js_path.read_text(encoding="utf-8")
    js = js.replace("PeptiSources", BRAND)
    js = js.replace("Peptisource", BRAND)
    js = js.replace(
        "const message = `Hello PepTide Pro, I would like to enquire about:\\n${summary}`;",
        f"const message = `{CART_INTRO}\\n${{summary}}`;",
    )
    js = rewrite_full_replica_js(js)
    if "bf-contact-form" not in js:
        js = js.replace(
            "  document.querySelectorAll('a[href^=\"#\"]').forEach(link => {",
            """  const contactForm = document.getElementById('bf-contact-form');
  if (contactForm) {
    contactForm.addEventListener('submit', event => {
      event.preventDefault();
      const data = new FormData(contactForm);
      const name = String(data.get('name') || '').trim();
      const company = String(data.get('company') || '').trim();
      const inquiry = String(data.get('inquiry') || '').trim();
      const message = String(data.get('comment') || '').trim();
      if (!name || !company || !inquiry || !message) return;
      const text = `Hi PepTide Pro, I came from bfmedi.com (Contact Form):\\nName: ${name}\\nCompany/Country: ${company}\\nInquiry type: ${inquiry}\\nMessage: ${message}`;
      window.open(`${whatsappBase}?text=${encodeURIComponent(text)}`, '_blank', 'noopener');
    });
  }

  document.querySelectorAll('a[href^="#"]').forEach(link => {""",
        )
    js_path.write_text(js, encoding="utf-8")
    css_path = ROOT / "full-replica.css"
    css = css_path.read_text(encoding="utf-8")
    css = css.replace("PeptiSources", BRAND).replace("Peptisource", BRAND)
    css_path.write_text(css, encoding="utf-8")


def main() -> None:
    catalog = build_catalog()
    print(f"catalog products: {len(catalog)}")
    write_product_pages(catalog)
    write_category_pages(catalog)
    write_b2b_pages()
    write_privacy_and_404()
    patch_replica_pages(catalog)
    for lang in LANG_NAV:
        patch_language_page(ROOT / lang / "index.html")
    write_sitemap(catalog)
    patch_js_css()
    rewrite_public_html(ROOT)
    wrangler_path = Path("/workspace/wrangler.toml")
    if not wrangler_path.parent.exists():
        wrangler_path = Path(__file__).resolve().parents[1] / "wrangler.toml"
    wrangler_path.write_text(
        'name = "beautiful-melody-site"\n'
        'compatibility_date = "2026-06-02"\n'
        "workers_dev = true\n\n"
        "[assets]\n"
        'directory = "./public"\n'
        'not_found_handling = "404-page"\n',
        encoding="utf-8",
    )
    print("done")


if __name__ == "__main__":
    main()
