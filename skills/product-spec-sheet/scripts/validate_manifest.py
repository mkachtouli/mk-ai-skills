#!/usr/bin/env python3
"""Check guide inputs and references; does not certify engineering accuracy."""
import argparse
import json
from pathlib import Path
from urllib.parse import urlparse

from resolve_brand import PROFILES, brand_id, from_store


def validate(data, base, customer=False):
    errors, warnings = [], []
    def url(value):
        try:
            p = urlparse(str(value or ''))
            return p.scheme in ('https', 'http') and bool(p.hostname) and p.username is None
        except ValueError:
            return False
    mode = data.get('mode')
    customer = customer or mode == 'customer'
    if mode is not None and mode not in ('draft', 'sample', 'customer'):
        errors.append('Unknown edition mode')
    if customer and (mode in ('sample', 'draft') or data.get('sample')):
        errors.append('Remove illustrative values and verify the job before customer release')
    source = data.get('product_url')
    if source:
        if not url(source):
            errors.append('product_url: valid HTTP(S) URL required')
    elif not str(data.get('product_source') or '').strip():
        errors.append('Provide a product URL or an identified product document or owner source')
    if not url(data.get('support_url')):
        errors.append('support_url: valid HTTP(S) URL required')

    key = brand_id(str(data.get('brand', '')))
    if data.get('brand_id') and data['brand_id'] != key:
        errors.append('Brand ID conflicts with the selected brand')
    if customer and data.get("needs_brand_review"):
        errors.append("Resolve the source brand and record its evidence before release")
    if key:
        profile = PROFILES[key]
        for field in ('brand', 'support_url', 'website', 'logo', 'palette'):
            if field in data and data[field] != profile[field]:
                errors.append(f'{field} does not match the {profile["brand"]} profile')
        if customer and not data.get('logo'):
            errors.append('Include the selected profile logo in the manifest')
        if not (Path(__file__).resolve().parents[1] / profile['logo']).is_file():
            errors.append('Profile logo is missing')
        store = from_store(source) if source and url(source) else None
        source_brand = data.get("source_brand")
        kit = data.get("brand_kit") or {}
        if kit and (not isinstance(kit, dict) or kit.get("source") != profile["website"]
                    or kit.get("logo") != profile["logo"] or kit.get("print_palette") != profile["palette"]):
            errors.append("Brand kit conflicts with the output profile")
        if data.get("brand_mismatch") or (store and key != store) or (source_brand and key != source_brand):
            message = 'Different source and output brands. Record evidence of exact product equivalence'
            if customer and not str(data.get('equivalence_source') or '').strip():
                errors.append(message)
            elif not customer:
                warnings.append(message)
    for key in ('product_name', 'brand'):
        if not str(data.get(key) or '').strip():
            errors.append(f'{key}: required')
    if customer and data.get('support_url_verified') is not True:
        errors.append('Verify the support URL before using it in a customer PDF')
    if not customer and data.get('qr_url') and data.get('support_url_verified') is not True:
        warnings.append('Omit the QR until its support destination is verified')
    if data.get('qr_url') and data['qr_url'] != data.get('support_url'):
        errors.append('Support QR must point to support_url')
    if not isinstance(data.get('page_limit', 2), int) or isinstance(data.get('page_limit'), bool) or data.get('page_limit', 2) < 1:
        errors.append('page_limit must be a positive integer')
    if data.get('units', 'in') not in ('in', 'mm', 'cm', 'mixed'):
        errors.append('units must be in, mm, cm or mixed')
    refs = []
    images = []
    for group in ('facts', 'parts', 'configurations', 'illustrations'):
        rows = data.get(group, [])
        if not isinstance(rows, list):
            errors.append(f'{group}: list required')
            continue
        for i, row in enumerate(rows):
            at = f'{group}[{i}]'
            if not isinstance(row, dict):
                errors.append(f'{at}: object required')
                continue
            status = row.get('status')
            if status not in ('sourced', 'user-confirmed', 'unknown'):
                errors.append(f'{at}: invalid status')
            elif status == 'unknown':
                if customer:
                    errors.append(f'{at}: unresolved data must be resolved or omitted from customer inputs')
                else:
                    warnings.append(f'{at}: unresolved' + (' critical fact' if row.get('critical') else ''))
            elif not str(row.get('source', '')).strip():
                errors.append(f'{at}: evidence source required')
            if group == 'facts':
                if not row.get('key') or not row.get('label') or row.get('value') in (None, ''):
                    errors.append(f'{at}: key, label and value required')
            elif group == 'parts':
                ref = str(row.get('ref', '')).strip()
                if not ref:
                    errors.append(f'{at}: part reference required')
                refs.append(ref)
                q = row.get('quantity')
                if not isinstance(q, int) or isinstance(q, bool) or q < 1:
                    errors.append(f'{at}: quantity must be a positive integer')
                if not row.get('name'):
                    errors.append(f'{at}: part name required')
            elif group == 'configurations':
                if not row.get('name') or not isinstance(row.get('included'), list) or not row.get('included'):
                    errors.append(f'{at}: configuration name and included items required')
            elif group == 'illustrations':
                path = row.get('path')
                if not path or not (base / path).is_file():
                    errors.append(f'{at}: missing local illustration')
                if row.get('role') not in ('components', 'dimensions', 'product'):
                    errors.append(f'{at}: unknown illustration role')
                if customer and row.get('role') in ('components', 'dimensions') and row.get('geometry_checked') is not True:
                    errors.append(f'{at}: source geometry must be checked')
                images.append(row)
    if len(set(refs)) != len(refs):
        errors.append('Duplicate parts table references')
    for row in images:
        if row.get('role') == 'components':
            callouts = row.get('callouts', [])
            if not isinstance(callouts, list) or set(map(str, callouts)) != set(refs):
                errors.append('Components drawing callouts do not match parts table references')
    if refs and not any(row.get('role') == 'components' for row in images):
        warnings.append('Parts table supplied without a components illustration; verify source references')
    return {'errors': errors, 'warnings': warnings, 'engineering_accuracy_verified': False}


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('manifest', type=Path)
    p.add_argument('--customer', action='store_true')
    args = p.parse_args()
    try:
        data = json.loads(args.manifest.read_text())
        if not isinstance(data, dict):
            raise ValueError('manifest must be a JSON object')
        report = validate(data, args.manifest.resolve().parent, args.customer)
    except (OSError, ValueError, TypeError) as exc:
        report = {'errors': [str(exc)], 'warnings': [], 'engineering_accuracy_verified': False}
    print(json.dumps(report, indent=2))
    return 1 if report['errors'] else 0

if __name__ == '__main__':
    raise SystemExit(main())
