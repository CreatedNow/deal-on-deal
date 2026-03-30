#!/usr/bin/env python3
"""
Fetch MoneyHero「信用卡排名 / best-deals」頁面，無需手動開 DevTools 抓包。

該頁為 Next.js，伺服器回傳的 HTML 已含大量列表與產品連結（非純空殼 CSR）。
本腳本用 HTTP GET + 正則抽取產品頁與申請連結，供 Deal-on-Deal 或後續 opencli 適配參考。

用法:
  python3 scripts/fetch_moneyhero_best_deals.py
  python3 scripts/fetch_moneyhero_best_deals.py --json
  python3 scripts/fetch_moneyhero_best_deals.py --out data/mh-credit-cards.json

說明:
  - 這不是 opencli 內建命令；若要把結果接到 opencli，可把輸出 JSON 當資料源，
    或在確認 Network 內 JSON API 後再寫 YAML 適配器。
  - 若站方改版 class/DOM，需調整抽取邏輯（與任何 HTML 抓取相同）。
"""

from __future__ import annotations

import argparse
import json
import re
from datetime import datetime, timezone
import sys
import urllib.request

URL = "https://www.moneyhero.com.hk/zh/credit-card/best-deals"
USER_AGENT = (
    "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) "
    "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
)


def fetch_html() -> str:
    req = urllib.request.Request(URL, headers={"User-Agent": USER_AGENT})
    with urllib.request.urlopen(req, timeout=60) as resp:
        return resp.read().decode("utf-8", errors="replace")


BASE = "https://www.moneyhero.com.hk"


def extract_product_links(html: str) -> list[dict[str, str]]:
    """產品詳情頁 /zh/credit-card/products/...（絕對或相對連結）"""
    patterns = [
        re.compile(r'href="(https://www\.moneyhero\.com\.hk/zh/credit-card/products/[^"]+)"'),
        re.compile(r'href="(/zh/credit-card/products/[^"?#]+)"'),
    ]
    seen: set[str] = set()
    out: list[dict[str, str]] = []
    for pat in patterns:
        for m in pat.finditer(html):
            raw = m.group(1)
            u = (BASE + raw if raw.startswith("/") else raw).split("?", 1)[0].rstrip("/")
            if u not in seen:
                seen.add(u)
                slug = u.split("/")[-1]
                out.append({"type": "product", "slug": slug, "url": u})
    return out


def extract_apply_links(html: str) -> list[dict[str, str]]:
    """申請頁 /zh/apply/{id}"""
    patterns = [
        re.compile(r'href="(https://www\.moneyhero\.com\.hk/zh/apply/\d+)"'),
        re.compile(r'href="(/zh/apply/\d+)"'),
    ]
    seen: set[str] = set()
    out: list[dict[str, str]] = []
    for pat in patterns:
        for m in pat.finditer(html):
            raw = m.group(1)
            u = (BASE + raw if raw.startswith("/") else raw).split("?", 1)[0].rstrip("/")
            if u not in seen:
                seen.add(u)
                apply_id = u.split("/")[-1]
                out.append({"type": "apply", "apply_id": apply_id, "url": u})
    return out


def extract_slug_apply_map(html: str) -> dict[str, str]:
    """
    由「快速摘要」表格附近 HTML 還原 slug -> apply_id（與頁面 立即申請 對應）。
    同一 slug 多個申請連結時取第一次出現。
    """
    apply_pat = re.compile(
        r"https://www\.moneyhero\.com\.hk/zh/apply/(\d+)|href=\"(/zh/apply/(\d+))\""
    )
    result: dict[str, str] = {}
    for m in apply_pat.finditer(html):
        aid = m.group(1) or m.group(3)
        if not aid:
            continue
        pre = html[max(0, m.start() - 2800) : m.start()]
        slugs = re.findall(r"credit-card%2Fproducts%2F([a-z0-9-]+)", pre)
        if not slugs:
            slugs = re.findall(r"/zh/credit-card/products/([a-z0-9-]+)[\"\\s?#]", pre)
        if not slugs:
            continue
        slug = slugs[-1]
        if slug not in result:
            result[slug] = aid
    return result


def slug_to_title(slug: str) -> str:
    return " ".join(w[:1].upper() + w[1:] if w else "" for w in slug.replace("-", " ").split())


def build_credit_cards_for_front_end(
    products: list[dict[str, str]], slug_apply: dict[str, str]
) -> list[dict]:
    """供 front-end.html 使用的信用卡列表（含 MoneyHero 真實連結）。"""
    out: list[dict] = []
    for p in products:
        slug = p["slug"]
        product_url = p["url"]
        aid = slug_apply.get(slug)
        apply_url = f"{BASE}/zh/apply/{aid}" if aid else ""
        title = slug_to_title(slug)
        out.append(
            {
                "id": slug,
                "slug": slug,
                "name": title,
                "nameZh": title,
                "productUrl": product_url,
                "applyId": aid or "",
                "applyUrl": apply_url,
            }
        )
    return out


def main() -> None:
    parser = argparse.ArgumentParser(description="Fetch MoneyHero best-deals page snapshot.")
    parser.add_argument("--json", action="store_true", help="Print JSON to stdout")
    parser.add_argument(
        "--out",
        metavar="FILE",
        help="Write front-end bundle JSON (credit_cards + meta) for Deal-on-Deal",
    )
    args = parser.parse_args()

    try:
        html = fetch_html()
    except Exception as e:
        print(f"fetch failed: {e}", file=sys.stderr)
        sys.exit(1)

    products = extract_product_links(html)
    applies = extract_apply_links(html)
    slug_apply = extract_slug_apply_map(html)
    credit_cards = build_credit_cards_for_front_end(products, slug_apply)

    payload = {
        "source_url": URL,
        "html_bytes": len(html.encode("utf-8")),
        "product_links_count": len(products),
        "apply_links_count": len(applies),
        "slug_apply_pairs": len(slug_apply),
        "products": products,
        "apply_links": applies[:50],
    }

    front_bundle = {
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "source_url": URL,
        "slug_apply_count": len(slug_apply),
        "credit_cards": credit_cards,
    }

    if args.out:
        from pathlib import Path

        path = Path(args.out)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps(front_bundle, ensure_ascii=False, indent=2), encoding="utf-8")
        print(f"wrote {path} ({len(credit_cards)} cards)", file=sys.stderr)

    if args.json:
        print(json.dumps(payload, ensure_ascii=False, indent=2))
    else:
        print(f"OK: {len(html):,} chars HTML")
        print(f"  product pages: {len(products)}")
        print(f"  apply links (unique): {len(applies)}")
        print(f"  slug↔apply mapped: {len(slug_apply)}")
        for p in products[:15]:
            print(f"  - {p['slug']}")
        if len(products) > 15:
            print(f"  ... ({len(products) - 15} more)")


if __name__ == "__main__":
    main()
