#!/usr/bin/env python3
"""Select one print identity without treating brand defaults as product evidence."""
import argparse
import json
import sys
from pathlib import Path
import unicodedata
from storefront import check_shop_link, etsy, host, inspect_page, shop_name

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
    domain = host(url)
    if not domain:
        return None
    if etsy(url):
        shop = normalize(shop_name(url))
        return shop if shop in PROFILES else None
    return next((key for key, p in PROFILES.items()
                 if domain == host(p["website"]) or domain in p.get("store_hosts", [])), None)


def detect(url, page="", seller_url="", marketplace=False, css="", seller_name=""):
    """Keep the identity evidence apart from the artwork used for printing."""
    platform = marketplace or etsy(url) or bool(seller_url and host(url) != host(seller_url))
    observed = inspect_page(url, page, css, platform) if page else {}
    signals = observed.pop("signals", [])
    if shop_name(url):
        signals.append(("shop", shop_name(url)))
    if seller_name:
        if not seller_url or normalize(seller_name) in {"etsy", "shopify", "ebay", "amazon"}:
            raise ValueError("Use a verified seller name together with its shop link.")
        signals.append(("seller", seller_name.strip()))
    if seller_url:
        check_shop_link(url, seller_url)
        seller = shop_name(seller_url) or from_store(seller_url)
        if seller:
            signals.append(("seller", seller))
    direct = from_store(url)
    if direct:
        signals.append(("store", direct))
    def keys(roles):
        return {normalize(v) for role, v in signals if role in roles}
    strong = keys(("store", "shop", "product", "seller"))
    secondary = keys(("organization", "site")) if not platform else set()
    candidates = strong or secondary
    # A marketplace shop link in recommendations alone never identifies the seller.
    selected = next(iter(candidates)) if len(candidates) == 1 else None
    if (platform and not any(role in ("seller", "shop") for role, _ in signals)
            and not direct):
        selected = None
    if platform or len(candidates) > 1 or (strong and secondary and strong != secondary):
        observed = {}
    return dict(source_brand=selected, signals=signals, seller_url=seller_url or None,
                marketplace=platform, conflict=len(candidates)>1, observed=observed)


def resolve(brand="", product="", *, source_url="", variant="", mode="draft", units="in", language="en",
            page="", seller_url="", marketplace=False, css="", seller_name=""):
    product = product.strip()
    if product.lower().startswith(("https://", "http://")):
        if source_url and source_url != product:
            raise ValueError("Supply one product URL per job.")
        source_url, product = product, ""
    if source_url and not host(source_url):
        raise ValueError("Expected an HTTP(S) product URL without credentials.")
    if not source_url and (page or seller_url or marketplace or css):
        raise ValueError("Brand evidence needs the original product URL.")
    evidence = detect(source_url, page, seller_url, marketplace, css, seller_name)
    store = evidence["source_brand"]
    key = brand_id(brand) if brand else store
    if brand and not key:
        raise ValueError("Unlisted explicit brand. Verify its own artwork independently.")
    if not key and not evidence["signals"] and not page:
        raise ValueError("No verified identity. Inspect the listing seller or official store.")
    job = dict(product_query=product, product_url=source_url or None, variant=variant,
               mode=mode, units=units, language=language, source_brand=store,
               detection=evidence, brand_origin="explicit" if brand else "link",
               brand_mismatch=bool(evidence["conflict"] or (store and store != key)),
               support_url_verified=False, qr_url=None)
    if key not in PROFILES:
        job.update(brand_id=None, needs_brand_review=True,
                   brand=next((v for _,v in evidence["signals"] if normalize(v)==key), None))
        return job
    profile = PROFILES[key]
    if not (ROOT / profile["logo"]).is_file():
        raise ValueError(f"Missing logo for {profile['brand']}")
    # Never transfer a marketplace or reseller theme to a manufacturer.
    kit = {**profile["storefront"], "logo": profile["logo"], "print_palette": profile["palette"]}
    if store == key and host(source_url) == host(profile["website"]):
        if evidence["observed"]:
            kit["observed_on"] = source_url
        for field in ("colors", "ui"):
            kit[field] = {**kit[field], **evidence["observed"].get(field, {})}
    job.update({k:v for k,v in profile.items() if k not in ("aliases", "store_hosts", "storefront")})
    job.update(brand_id=key, brand_kit=kit, needs_brand_review=bool(
        evidence["conflict"] or (source_url and not store)))
    return job


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("words", nargs="*", help="Optional shorthand: [spec sheet] BRAND [PRODUCT]")
    parser.add_argument("--brand", default="")
    parser.add_argument("--product", default="", help="Name, SKU or URL")
    parser.add_argument("--source-url", default="")
    parser.add_argument("--page", type=Path, help="Local product HTML captured by the agent")
    parser.add_argument("--css", type=Path, help="Optional first-party theme CSS")
    parser.add_argument("--offline", action="store_true", help="Skip live Etsy lookup")
    parser.add_argument("--seller-name", default="", help="Verified seller from the linked shop")
    parser.add_argument("--seller-url", default="", help="Listing seller link verified by the agent")
    parser.add_argument("--marketplace", action="store_true", help="Ignore platform identity and design")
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
        for name in ("page", "css"):
            path = opts.pop(name)
            if path:
                opts[name] = path.read_text(encoding="utf-8", errors="replace")
        offline = opts.pop("offline")
        url = opts["source_url"] or opts["product"]
        if (not offline and not opts.get("page") and not opts.get("seller_url")
                and etsy(url) and not shop_name(url)):
            from storefront import public_listing
            opts["page"] = public_listing(url)
        print(json.dumps(resolve(**opts), ensure_ascii=False, indent=2))
    except (ValueError, OSError) as err:
        parser.error(str(err))


if __name__ == "__main__":
    main()
