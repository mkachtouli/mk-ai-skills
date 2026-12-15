#!/usr/bin/env python3
"""Select one print identity without treating brand defaults as product evidence."""
import argparse
import json
import sys
from pathlib import Path
import unicodedata
from urllib.parse import urlsplit

ROOT = Path(__file__).resolve().parents[1]
PROFILES = json.loads((ROOT / "assets/brands.json").read_text(encoding="utf-8"))


def normalize(value):
    return unicodedata.normalize("NFKC", value).strip().casefold()


def brand_id(value):
    for key, profile in PROFILES.items():
        if normalize(value) in {normalize(a) for a in [key, profile["brand"], *profile["aliases"]]}:
            return key
    return None


def from_store(url):
    parsed = urlsplit(url)
    if parsed.scheme not in ("https", "http") or not parsed.hostname:
        return None
    host = parsed.hostname.removeprefix("www.")
    return next((key for key, p in PROFILES.items()
                 if urlsplit(p["website"]).hostname.removeprefix("www.") == host), None)


def resolve(brand="", product="", *, source_url="", variant="", mode="draft", units="in", language="en"):
    product = product.strip()
    if product.lower().startswith(("https://", "http://")):
        if source_url and source_url != product:
            raise ValueError("Supply one product URL per job.")
        source_url, product = product, ""
    if source_url:
        u = urlsplit(source_url)
        if u.scheme not in ("https", "http") or not u.hostname or u.username is not None:
            raise ValueError("Expected an HTTP(S) product URL without credentials.")
    store = from_store(source_url)
    key = brand_id(brand) if brand else store
    if not key:
        raise ValueError("No matching profile. Verify the brand before selecting its artwork.")
    profile = PROFILES[key]
    if not (ROOT / profile["logo"]).is_file():
        raise ValueError(f"Missing logo for {profile['brand']}")
    return dict({k:v for k,v in profile.items() if k != "aliases"}, brand_id=key, product_query=product, product_url=source_url or None,
                variant=variant, mode=mode, units=units, language=language,
                source_brand=store, brand_mismatch=bool(store and store != key),
                support_url_verified=False, qr_url=None)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("words", nargs="*", help="Optional shorthand: [spec sheet] BRAND [PRODUCT]")
    parser.add_argument("--brand", default="")
    parser.add_argument("--product", default="", help="Name, SKU or URL")
    parser.add_argument("--source-url", default="")
    parser.add_argument("--variant", default="")
    parser.add_argument("--mode", choices=["draft", "sample", "customer"], default="draft")
    parser.add_argument("--units", choices=["in", "mm", "cm", "mixed"], default="in")
    parser.add_argument("--language", default="en")
    # Permit the same key=value tokens as the chat examples; keep URLs (including ?variant=) intact.
    argv = []
    seen = set()
    for token in sys.argv[1:]:
        key, sep, value = token.partition("=")
        if sep and key in {"brand", "product", "variant", "mode", "language", "units", "source_url"}:
            token = "--" + key.replace("_", "-") + "=" + value
        flag = token.partition("=")[0]
        if flag in ("--brand", "--product", "--source-url"):
            if flag in seen:
                parser.error("Provide a single " + flag + " per job.")
            seen.add(flag)
        argv.append(token)
    opts = vars(parser.parse_args(argv))
    words = opts.pop("words")
    if list(map(normalize, words[:2])) == ["spec", "sheet"]:
        words = words[2:]
    if words and not opts["brand"] and brand_id(words[0]):
        opts["brand"] = words.pop(0)
    if words:
        if opts["product"] or brand_id(words[0]):
            parser.error("Ambiguous request. Specify one --brand and one --product.")
        opts["product"] = " ".join(words)
    try:
        print(json.dumps(resolve(**opts), ensure_ascii=False, indent=2))
    except ValueError as err:
        parser.error(str(err))


if __name__ == "__main__":
    main()
