# MK AI Skills

A growing library of reusable skills for Codex. Each skill lives in its own folder and contains the instructions, references, scripts, and assets needed for that workflow.

This repository currently includes Etsy Free SEO, Atlasty Etsy, Studio Image, Lifestyle Image, Product Finish, Hatch Pet, Carrier Invoice, Product Spec Sheet, 3D Object, and Product Video. Future skills can cover workflows such as Etsy-to-Shopify listing migration, listing SEO checks, product content, and store operations.

## Skill catalog

| Skill | Purpose | Main invocation |
| --- | --- | --- |
| [atlasty-etsy](skills/atlasty-etsy/) | Prepare Atlasty Etsy listings for US buyers using verified specs, free keyword research, and an internal quality review | `$atlasty-etsy <listing-url>` |
| [etsy-free-seo](skills/etsy-free-seo/) | Prepare brand-neutral Etsy titles, structured descriptions, 13 tags and market prices from free Google and Etsy research | `$etsy-free-seo <product-url-or-photo>` |
| [studio-image](skills/studio-image/) | Apply the saved white reflective studio theme while preserving each product's design and existing finish, without watermarks | `$studio-image` |
| [lifestyle-image](skills/lifestyle-image/) | Generate three faithful product scenes using a supplied room or three verified real web environments | `$lifestyle-image` |
| [product-finish](skills/product-finish/) | Convert product photos to nine finishes with saved material references and source-locked geometry | `$product-finish` |
| [hatch-pet](skills/hatch-pet/) | Create, repair, validate, and package animated Codex pets | `$hatch-pet` |
| [carrier-invoice](skills/carrier-invoice/) | Extract tracking-level shipping and DDP costs from carrier invoices into CSV | `$carrier-invoice /DSL-INVOICE` |
| [3d-object](skills/3d-object/) | Reconstruct or correct a real product model with confirmed scale, source-faithful finish and GLB review | `$3d-object` |
| [product-video](skills/product-video/) | Create product clips or prompts and sync multilingual voice-over to shots and music | `$product-video` |
| [product-spec-sheet](skills/product-spec-sheet/) | Create a technical PDF by brand and product from URLs, SKUs, photos or drawings | `$product-spec-sheet brand=Brassty product="Bridge Faucet"` |

The catalog will grow as new skills are added. A planned workflow should become a real folder only when its `SKILL.md` and required resources are ready.

## Repository structure

```text
mk-ai-skills/
├── README.md                 Library catalog, installation, and usage
├── CONTRIBUTING.md           Rules for adding and updating skills
├── CHANGELOG.md              Repository-wide changes
└── skills/
    ├── studio-image/
    │   ├── SKILL.md
    │   ├── agents/
    │   └── references/
    ├── lifestyle-image/
    │   ├── SKILL.md
    │   ├── agents/
    │   └── references/
    ├── product-finish/
    │   ├── SKILL.md          Required skill instructions
    │   ├── agents/           Optional Codex interface metadata
    │   └── references/       Approved finish references
    ├── hatch-pet/
    │   ├── SKILL.md
    │   ├── agents/
    │   ├── references/
    │   ├── scripts/
    │   └── tests/
    ├── carrier-invoice/
    │   ├── SKILL.md
    │   └── references/
    ├── 3d-object/
    │   ├── SKILL.md
    │   ├── agents/
    │   ├── references/
    │   ├── scripts/
    │   └── tests/
    ├── product-video/
    │   ├── SKILL.md
    │   ├── agents/
    │   ├── references/
    │   ├── scripts/
    │   └── tests/
    └── future-skill-name/
        ├── SKILL.md
        └── optional resources only when needed
```

Every folder directly inside `skills/` is an independent installable skill. Use lowercase, action-oriented names with hyphens, such as `etsy-to-shopify` or `etsy-seo-audit`.

## Install in Codex

### Clone the library

```bash
git clone https://github.com/mkachtouli/mk-ai-skills.git
cd mk-ai-skills
```

### Install one skill on macOS or Linux

```bash
mkdir -p "$HOME/.agents/skills"
cp -R skills/product-finish "$HOME/.agents/skills/"
```

Replace `product-finish` with the folder name shown in the catalog.

### Install all skills on macOS or Linux

```bash
mkdir -p "$HOME/.agents/skills"
cp -R skills/* "$HOME/.agents/skills/"
```

### Install one skill on Windows PowerShell

```powershell
New-Item -ItemType Directory -Force "$HOME/.agents/skills" | Out-Null
Copy-Item -Recurse skills/product-finish "$HOME/.agents/skills/"
```

### Install all skills on Windows PowerShell

```powershell
New-Item -ItemType Directory -Force "$HOME/.agents/skills" | Out-Null
Copy-Item -Recurse skills/* "$HOME/.agents/skills/"
```

### Install without Git

1. Select **Code → Download ZIP** on this repository.
2. Extract the archive.
3. Create `.agents/skills` inside your user folder.
4. Copy the complete folders you want from `skills/` into `.agents/skills/`.
5. Start a new Codex session. Restart Codex if the skills do not appear.

Copy the complete skill folder, not only `SKILL.md`. Some skills depend on bundled references, scripts, tests, or assets.

### Confirm installation

Start a new Codex chat and ask:

```text
What personal skills are available?
```

Installed skills should appear by name. Invoke one explicitly with `$skill-name`, or describe a matching task and let Codex select it automatically.

Availability of image generation, internet access, connected apps, and other tools depends on the user's Codex environment and permissions.

## Update installed skills

Pull the latest repository changes:

```bash
cd mk-ai-skills
git pull
```

Then copy the updated skill folder to `.agents/skills/` again and start a new Codex session. Save any private edits made inside an installed copy before replacing it.

## Etsy Free SEO

Provide a product URL or attach a product photo:

```text
$etsy-free-seo Research this product for the US market using free Google and Etsy sources.
```

The skill uses verified non-sponsored Google Search and free Shopping listings, Autocomplete, Trends, organic Etsy Search and public competitors to prepare one title, a consistent sectioned description, 13 tags and a market-based price recommendation. It defaults to US English, USD and inches, with user overrides. If Google US Search or Shopping is unavailable, it uses built-in web search and/or US-region Bing or DuckDuckGo, with Yahoo as an optional last fallback, and logs actual settings and limitations. Relevant organic US results from Amazon, Wayfair, Home Depot and Lowe's supplement Etsy keyword and regular-price evidence. Unavailable Google Trends data is disclosed, never fabricated. Brand mentions stay editable as `[BRAND_NAME]`. Warranty terms are never assumed: include only current user-confirmed terms, or explicit policy variables when a reusable warranty template is requested. Replace variables before publishing. Research distinguishes visible wording and relative interest from unavailable traffic or monthly search counts. Exact description headings, linked source evidence and reproducible price comparisons are required; unconfirmed shipping or warranty promises are omitted. Outputs are local text, JSON and research notes; it does not publish listings, generate images or use paid SEO tools by default.

## Studio Image

Attach a real product photograph and use:

```text
$studio-image
```

Studio Image carries the bundled white studio backdrop, softbox highlights and restrained surface reflection across faucets, shower systems, wall-mounted fittings and other products. It preserves the target's existing finish, including Antique Copper, Polished Nickel and Lacquered Brass, and omits the reference's lower-left Brassty watermark. Wall-mounted and tall products retain their actual mounting and proportions; reflections adapt to physically plausible surfaces.

For a batch:

```text
$studio-image Process every product photo in this folder. Preserve each existing finish.
```

Request a finish conversion explicitly if needed. The original target controls metal hue, saturation and undertone; studio edits must not add warmth or gold grading. The reference supplies photographic direction, not a gold finish for every product. The complete skill folder includes the saved reference so it remains usable across chats. Built-in image generation is required; each result is visually reviewed, but generative edits cannot guarantee pixel-identical product geometry or color. The skill saves images and does not publish listings.

## Lifestyle Image

Before generation, check original physical dimensions against the basin/site and match the room camera to a real product view. Reject incompatible environments; never shrink the product to make it fit. After every generation/correction, audit physical dimensions and component proportions from the returned image; unsupported dimensional claims stay unresolved.

Supply one product photo, multiple photos of the same product, or a product-page URL:

```text
$lifestyle-image https://example.com/product-page
```

The skill retrieves the gallery views it needs, keeps the exact product variant and every small detail fixed, and creates **three separate candidates** for user selection. If an environment photo is supplied, all three attempts use that room. If none is supplied, the skill searches for three real photographed environments, checks their source/project photography evidence and physical/camera compatibility, and generates one integration in each. AI-generated rooms, renders, virtual staging and uncertain-provenance images are excluded. It proceeds through discovery and generation unless the user explicitly asks to choose environments first.

```text
$lifestyle-image
These are photos of the same product. Use the attached kitchen photograph and create three separate integration candidates.
```

The environment controls lighting; product geometry, proportions, microdetails and physical finish remain authoritative. Known detail changes or implausible perspective fail review even when the image looks attractive. The three-candidate default does not authorize filler images with known defects: rejected slots are identified honestly. The skill uses the built-in image editor, preserves originals, records sources/prompts/review per candidate and does not publish listings. Generative editing cannot guarantee pixel-identical preservation.

## Product Finish

Attach a brass product photograph and use one of these instructions:

| Shortcut | Result |
| --- | --- |
| `/PN-FINISH` | Polished Nickel |
| `/AC-FINISH` | Antique Copper |
| `/ORB-FINISH` | Oil-Rubbed Bronze using the approved reference set |
| `/UB-FINISH` | Unlacquered Brass |
| `/AB-FINISH` | Antique Brass |
| `/BB-FINISH` | Brushed Brass |
| `/BN-FINISH` | Brushed Nickel |
| `/PC-FINISH` | Polished Copper |
| `/PRG-FINISH` | Polished Rose Gold |
| `/ALL-FINISH` | Nine separate finish images: UB, PN, AC, AB, ORB, BB, BN, PC, PRG |

Example:

```text
$product-finish /PN-FINISH
```

For several attached photos:

```text
$product-finish /ALL-FINISH
Process every attached product photo. Start each finish from the original.
```

For an Etsy or Shopify product page:

```text
$product-finish https://example.com/product-page /AC-FINISH
Process all editable product photos from the listing gallery.
```

The finish shortcuts are aliases defined by the skill, not application slash commands. Use `FINISH`; the retired `FINCH` spelling is not the current standard.

The skill includes the approved material references and preserves product geometry, background, crop, lighting direction, and non-brass components. Generated images should have consistent material direction, but they will not be pixel-identical between runs. Product-page access requires internet permission. The skill produces edited files and does not update a live Etsy or Shopify listing.

## Hatch Pet

Examples:

```text
$hatch-pet Create a small friendly copper robot named Pip.
```

```text
$hatch-pet Turn the attached character art into an animated Codex pet. Preserve its face and colors.
```

The skill creates a Codex-compatible v2 pet package with an 8 × 11 sprite atlas, standard animation rows, look directions, and review previews. It requires image generation and the bundled runtime used by its scripts.

## Carrier Invoice

Attach DHL, Aramex, or FedEx carrier invoices and invoke:

```text
$carrier-invoice /DSL-INVOICE
```

The skill produces a CSV containing only `carrier`, `tracking_number`, `shipping_cost`, `ddp_cost`, `shipping_invoice_number`, and `ddp_invoice_number`. It reconciles invoice totals and pauses when a tax or charge cannot be assigned to a shipment reliably. `/DSL-INVOICE` is a text alias, not an application-registered slash command. The examined DHL layout is validated; the examined Aramex layout has invoice-level VAT that requires a business rule; FedEx requires a sample invoice before validation.

## 3D Object

Attach product photographs and confirmed dimensions, or supply a product URL:

```text
$3d-object Create a GLB of this product. Preserve the actual handles, body proportions and finish. Separate confirmed dimensions from estimated details.
```

The skill produces an editable product model, a portable GLB and an actual-model review. It distinguishes source evidence from construction-only examples, keeps measurements and their endpoints explicit, and checks exported vertex bounds. A single photo cannot establish exact hidden geometry or calibrated material reflectance. Modelling requires an available 3D tool/runtime; the bundled standard-library GLB inspector does not reconstruct a product by itself.

## Product Video

```text
$product-video Create a useful 14-second listing video from this original photo. Show the handles and body in close-up, then explain the confirmed dimensions with animated arrows. Preserve the finish and design.
```

```text
$product-video Render this accepted GLB from several angles and add the confirmed dimensions.
```

```text
$product-video Write an English prompt for an external video generator using these product references and confirmed specifications.
```

The skill chooses actual-model rendering, source-photo editing or a prompt handoff to match the request. It avoids invented single-image orbits and preserves source colour. The reusable encoder needs Python 3.8+ and FFmpeg with H.264 support; its integration test uses `FFMPEG_BINARY` when FFmpeg is not on PATH. Validate current platform requirements before an upload. Creating media does not itself publish or attach it to a live listing.

### Optional voice-over

Attach the approved video or identify the edit. Use a named preset, an installed voice or supplied narration in the desired language. See the [timing and mixing workflow](skills/product-video/references/voice-over.md).

```text
$product-video voice_over=on language=en-US voice=private-suite music=keep
$product-video voice_over=on language=fr-FR voice=Thomas speed=0.95
```

## Product Spec Sheet

Use the same skill for Brassty, Vintaless and Atlasty. Attach the product, identify it in the current conversation or supply a name, SKU or link.

```text
spec sheet براستي
spec sheet ventales
$product-spec-sheet brand=Atlasty product="Pierced Brass Wall Sconce" mode=sample units=mixed
$product-spec-sheet https://example.com/products/model
```

The selected profile supplies the logo, colors, website and support destination. Paste a product URL without a brand to [discover the seller and print identity](skills/product-spec-sheet/references/link-branding.md). Shopify domains, Etsy seller links and product metadata can identify the brand. Storefront colors, typography and UI inform the print design. An explicit brand still takes priority. Each guide fits on one or two A4 pages, with English and inches as defaults. Product photos serve as references only. The PDF uses 2D drawings or illustrated 3D views, with Blender when available and helpful. Check the product silhouette and logo at print size, and include applicable installation, care and verified support details. An explicit sample keeps hypothetical values separate from customer specifications. See [brand parameters and examples](skills/product-spec-sheet/references/brands.md). The skill creates local PDFs and does not publish them.

## Add another skill

Follow [CONTRIBUTING.md](CONTRIBUTING.md). In brief:

1. Create `skills/<skill-name>/`.
2. Add a complete `SKILL.md` with `name` and `description` frontmatter.
3. Add only the references, scripts, assets, tests, or agent metadata the workflow actually needs.
4. Validate the skill and test meaningful behavior.
5. Add the skill to the catalog above and record the change in `CHANGELOG.md`.

Keep Etsy-to-Shopify migration and SEO auditing as separate skills because they have different triggers, inputs, tools, and outputs. They can cooperate when a user asks for both workflows.

## Compatibility

These folders are standalone skills for Codex desktop, CLI, and IDE environments that support personal skills. ChatGPT browser distribution requires packaging skills in a compatible plugin; cloning this repository alone does not install them in ChatGPT web.

## Repository

Maintained at [mkachtouli/mk-ai-skills](https://github.com/mkachtouli/mk-ai-skills). Automatic background synchronization is not enabled.

### Product Finish palette

`/ALL-FINISH` produces nine separate images: Unlacquered Brass (UB), Polished Nickel (PN), Antique Copper (AC), Antique Brass (AB), Oil-Rubbed Bronze (ORB), Brushed Brass (BB), Brushed Nickel (BN), Polished Copper (PC), and Polished Rose Gold (PRG). Request a subset with its finish names or individual `/XX-FINISH` shortcuts. Existing UB can remain unchanged. Explicit legacy three-finish jobs keep their requested scope. ORB follows the darker October 17 reference; PN and AC retain their calibrated references.
