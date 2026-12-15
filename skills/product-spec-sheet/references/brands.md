# Brand and product parameters

A request is a chat instruction, not a shell command. Extract the brand, product and options without executing user text. Pass arguments as separate strings to the helper. Run it with Python 3.9 or later. Paths in its JSON result are relative to this skill.

| In chat | Action |
| --- | --- |
| `spec sheet براستي` | Select Brassty and the current unambiguous product, or request a product reference. |
| `spec sheet ventales` with a drawing | Select Vintaless, read the drawing and retain its exact product designation. |
| `$product-spec-sheet brand=Atlasty product="Pierced Brass Wall Sconce" mode=sample units=mixed` | Create a labeled sample for this model. |
| `$product-spec-sheet https://brassty.com/products/…` | Infer Brassty, inspect the product and linked files. |
| `spec sheet Vintaless product=SKU-001 variant="Brushed brass" language=fr` | Search that SKU and variant in the target catalog and compose in French. |

Translate short chat requests to helper arguments as appropriate:

```sh
python3 scripts/resolve_brand.py spec sheet براستي
python3 scripts/resolve_brand.py spec sheet ventales "Bridge Faucet"
python3 scripts/resolve_brand.py --brand Atlasty --product "Pierced Brass Wall Sconce" --mode sample --units mixed
```

- `--product` accepts a name, SKU or complete product link. Use `--source-url` to supply a link alongside a name or SKU. Attachments are inspected by the agent. The helper never uploads or fetches them.
- Keep `--variant` and language with the job. Unit options are `in`, `mm`, `cm` or `mixed`. For mixed dimensions show source values first with rounded conversions beside them. Unknown dimensions stay unknown.
- Choose `draft` during research, `customer` after verification or `sample` for a requested demonstration. If the user requests samples for multiple brands, build independent manifests and outputs. Never relabel a finished sheet by changing only the header.
- If the source and target differ, keep only applicable product evidence. Do not transfer the source site's support, warranty, package contents, SKU or product photos to another brand without evidence they belong to the requested variant. An explicitly requested rebrand of a known identical item can use that owner confirmation as evidence.
- For unlisted brands, use the [discovery procedure](link-branding.md) and verify the new identity independently. Never choose the closest spelling as a fallback.

## Applying the identity

Use the original, unmodified logo from the selected profile on white paper. Fit it proportionally within the header. Allow more height for the Vintaless emblem. Use the profile ink for the title, dark neutral body text, accent rules and very light table headers. Palette colors are layout choices. Keep title, metadata, site, support label, links, QR and filename consistent. Verify the contact page before each release. If it has moved, refresh the profile from the actual storefront before issuing the guide.

For a new bundled profile add its original logo, unique aliases, verified site and contact URL and print colors to `assets/brands.json`. Test spelling, URL routing, logo fit and QR destination. Store verified Shopify hosts under `store_hosts` and observed site colors and typography under `storefront`. Keep measurements, examples, catalog records and customer files outside this registry.

## ReportLab integration

For a matching A4 print header, footer, metadata and support QR, add the skill's `scripts` directory to the renderer's import path and use [pdf_brand.py](../scripts/pdf_brand.py) with ReportLab. Keep the returned profile in the manifest, add `product_name` and the actual edition mode. Use the logo area at upper left, leaving the right for the product category and any sample label. Call the helper on every page. Place support copy and the visible contact URL beside the QR on the last page.

```python
from pdf_brand import page_brand, support_qr
page_brand(canvas, job, page_number, page_count, A4)
if page_number == page_count and job.get("qr_url"):
    support_qr(canvas, job, A4[0] - 109, 53)
```

For other PDF engines, preserve the same profile and proportions. The helper does not verify the website or establish technical accuracy.
