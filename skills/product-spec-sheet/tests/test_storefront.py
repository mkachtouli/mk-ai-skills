import json
from pathlib import Path
import sys
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT/'scripts'))
from resolve_brand import resolve, from_store
from storefront import public_listing
from validate_manifest import validate

LISTING = 'https://www.etsy.com/fr/listing/123/name?ref=Brassty'
SELLER = 'https://www.etsy.com/shop/Atlasty'
PAGE = """<meta property="og:site_name" content="Etsy">
<style>:root {--color-accent:#FFA500}</style>
<header><img src="/etsy-logo.jpg"></header>
<script type="application/ld+json">
{"@graph":[{"@type":"Organization","name":"Etsy"},
{"@type":"Product","name":"Faucet","offers":[{"seller":{"name":"Atlasty"}}]}]}
</script><a href="/shop/Other">More like this</a>"""


class Discovery(unittest.TestCase):
    def test_marketplace_isolation(self):
        job = resolve(product=LISTING, page=PAGE)
        self.assertEqual(job['brand'], 'Atlasty')
        self.assertFalse(job['detection']['observed'])
        self.assertNotIn('FFA500', json.dumps(job))
        self.assertEqual(job['product_url'], LISTING)
        self.assertEqual(job['brand_kit']['ui']['heading'], 'Poppins, sans-serif')
        self.assertEqual(job['logo'], 'assets/logos/atlasty.png')

    def test_listing_seller_from_web(self):
        self.assertEqual(resolve(product=LISTING,seller_url=SELLER)['brand'],'Atlasty')
        self.assertEqual(resolve(product='https://atlasty.etsy.com/listing/3')['brand'],'Atlasty')
        self.assertEqual(from_store('https://www.etsy.com/uk/shop/Atlasty'), 'atlasty')
        self.assertIsNone(from_store('https://ventales.etsy.com/listing/1'))
        with self.assertRaises(ValueError):
            resolve(product=LISTING, seller_url='https://fake.test/shop/Atlasty')

    def test_mismatched_listing_ids(self):
        with self.assertRaises(ValueError):
            resolve(product=LISTING, seller_url=SELLER+"?listing_id=999")
        self.assertEqual(resolve(product=LISTING, seller_url=SELLER+"?listing_id=123")['brand'], 'Atlasty')

    def test_shop_link_with_opaque_seller_id(self):
        job=resolve(product="https://market.example/item/155", marketplace=True,
                    seller_url="https://market.example/shop/55", seller_name="Brassty")
        self.assertEqual(job["brand"],"Brassty")
        self.assertFalse(job["detection"]["observed"])

    def test_no_guess_from_slug_ad_or_platform(self):
        html = '<meta property="og:site_name" content="Etsy"><a href="/shop/Brassty">Recommended</a>'
        d = resolve(product=LISTING, page=html)
        self.assertTrue(d['needs_brand_review'])
        self.assertIsNone(d['brand_id'])
        self.assertNotIn('logo',d)
        self.assertIsNone(from_store("https://brassty.myshopify.com.fake.example/shop/Brassty"))

    def test_generic_storefront(self):
        html = """<meta property="og:site_name" content="Oak Works">
        <style>:root{--fg: #123; --color-foreground:var(--fg); --color-background:250 240 230;
        --font-heading-family:"Oak", serif;--buttons-radius:4px}</style>
        <a href="/contact">Contact</a><header><img class="logo" src="/mark.png"></header>
        <img src="product.jpg"><script>throw Error()</script>"""
        d=resolve(product='https://oak.example/products/2',page=html,css=':root{--color-accent:#a00000}')
        self.assertEqual(d['brand'],'Oak Works')
        self.assertTrue(d['needs_brand_review'])
        obs=d['detection']['observed']
        self.assertEqual(obs['colors'],dict(ink='#112233',background='#FAF0E6',accent='#A00000'))
        self.assertEqual(obs['ui'],dict(heading='Oak, serif',button_radius='4px'))
        self.assertEqual(obs['logo_candidates'],['https://oak.example/mark.png'])
        self.assertEqual(obs['support_candidates'],['https://oak.example/contact'])

    def test_store_aliases_and_live_design(self):
        for domain,brand in [('2pa00n-yh','vintaless'),('atalsty','atlasty'),('brassty','brassty')]:
            self.assertEqual(from_store('https://'+domain+'.myshopify.com/products/42'),brand)
        d=resolve(product='https://brassty.com/products/3',page='<style>:root{--color-accent:#567}</style>')
        self.assertEqual(d['brand_kit']['colors']['accent'],'#556677')
        self.assertNotEqual(d['palette']['accent'],'#556677')

    def test_no_reseller_styles_and_override_gate(self):
        d=resolve(product='https://market.test/item',marketplace=True,page=PAGE,brand='ventales')
        self.assertTrue(d['brand_mismatch'])
        self.assertEqual(d['brand'],'Vintaless')
        self.assertEqual(d['brand_kit']['source'],'https://vintaless.com')
        d.update(product_name='Example',mode='customer',support_url_verified=True)
        self.assertTrue(validate(d,ROOT)['errors'])
        d['equivalence_source']='Owner matched the variant'
        self.assertFalse(validate(d,ROOT)['errors'])
        d['brand_kit']=resolve('Atlasty')['brand_kit']
        self.assertTrue(validate(d,ROOT)['errors'])

    def test_conflict(self):
        page=PAGE.replace('"name":"Faucet"', '"brand":"Brassty"')
        job=resolve(product=LISTING,page=page)
        self.assertTrue(job['detection']['conflict'])
        self.assertIsNone(job['brand_id'])
        self.assertTrue(job['needs_brand_review'])

    @patch('http.client.HTTPSConnection')
    def test_public_lookup(self, http):
        response=http.return_value.getresponse.return_value
        response.status=200
        response.getheader.return_value='text/html'
        response.read.return_value=PAGE.encode()
        self.assertEqual(public_listing('https://evil.test/listing/12'),'')
        http.assert_not_called()
        self.assertEqual(public_listing(LISTING),PAGE)
        http.assert_called_once_with('www.etsy.com',timeout=8)
        http.return_value.request.assert_called_once_with('GET','/listing/123',headers={'Accept':'text/html'})
        response.status=403
        self.assertEqual(public_listing(LISTING),'')
