import json
from pathlib import Path
import subprocess
import sys
import unittest

SKILL = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(SKILL / 'scripts'))
import resolve_brand as brands
from validate_manifest import validate


class Profiles(unittest.TestCase):
    def invoke(self, *args):
        return json.loads(subprocess.check_output(
            [sys.executable, str(SKILL / 'scripts/resolve_brand.py'), *args], text=True))

    def test_requests(self):
        self.assertEqual(self.invoke('spec', 'sheet', 'براستي')['brand'], 'Brassty')
        result = self.invoke('spec', 'sheet', 'ventales', 'Atlas', 'Bridge', '--variant', 'Lever')
        self.assertEqual((result['brand'], result['product_query'], result['variant']),
                         ('Vintaless', 'Atlas Bridge', 'Lever'))
        self.assertFalse(result['support_url_verified'])
        self.assertIsNone(result['qr_url'])
        self.assertEqual(brands.resolve('أطلستي')['brand'], 'Atlasty')

    def test_named_parameters(self):
        d = self.invoke('brand=ATLASTY', 'product=Wall Sconce', 'mode=sample', 'units=mixed')
        self.assertEqual((d['brand'], d['product_query'], d['mode'], d['units']),
                         ('Atlasty', 'Wall Sconce', 'sample', 'mixed'))
        with self.assertRaises(subprocess.CalledProcessError):
            subprocess.run([sys.executable, str(SKILL / 'scripts/resolve_brand.py'),
                            'brand=Brassty', 'brand=Atlasty'], capture_output=True, check=True)

    def test_registry(self):
        aliases = set()
        for k, p in brands.PROFILES.items():
            for a in [k, *p['aliases']]:
                self.assertNotIn(brands.normalize(a), aliases)
                aliases.add(brands.normalize(a))
                self.assertEqual(brands.brand_id(a), k)
            self.assertEqual(brands.from_store(p['support_url']), k)
            self.assertEqual(brands.from_store(p['website']), k)
            self.assertEqual(p['logo'], 'assets/logos/'+k+'.png')
            self.assertEqual((SKILL / p['logo']).read_bytes()[:8], b'\x89PNG\r\n\x1a\n')

    def test_url_and_sku(self):
        url = 'https://www.brassty.com/products/example?variant=0051'
        job = self.invoke('--product', '0013', '--source-url', url, '--units', 'mixed', '--language', 'fr')
        self.assertEqual((job['brand'],job['product_query'],job['product_url'],job['units'],job['language']),
                         ('Brassty','0013',url,'mixed','fr'))
        self.assertEqual(self.invoke(url)['brand'], 'Brassty')
        for wrong in ['https://brassty.com.fake.org/a', 'https://other.com/atlasty.com',
                      'https://brassty.com@vintaless.com/a']:
            with self.assertRaises(ValueError):
                brands.resolve(product=wrong)
        with self.assertRaises(ValueError):
            brands.resolve('unknown', url)

    def job(self, url=''):
        d = brands.resolve('Vintaless', source_url=url)
        d.update(product_name='Model',product_source='Owner drawing 1',support_url_verified=True,
                 qr_url=d['support_url'],mode='customer')
        return d

    def errors(self, data):
        return validate(data,SKILL,True)['errors']

    def test_document_only(self):
        d = self.job()
        self.assertFalse(self.errors(d))
        del d['product_source']
        self.assertTrue(self.errors(d))

    def test_cross_brand(self):
        d = self.job('https://brassty.com/products/test')
        self.assertEqual(d['brand'], 'Vintaless')
        self.assertTrue(d['brand_mismatch'])
        self.assertTrue(self.errors(d))
        d['equivalence_source'] = 'Owner confirmed same model and finish'
        self.assertFalse(self.errors(d))
        for key in ['brand_id', 'website', 'support_url', 'logo', 'palette', 'qr_url']:
            self.assertTrue(self.errors(dict(d, **{key:brands.resolve('Atlasty')[key] or 'wrong'})),key)

    def test_sample_never_released(self):
        d = self.job()
        for patch in [dict(mode='sample'),dict(mode='draft'),dict(sample={'power':'4W'})]:
            self.assertTrue(self.errors(dict(d,**patch)))
        d.update(mode='sample',sample={'example':True},support_url_verified=False,qr_url=None)
        self.assertFalse(validate(d,SKILL)['errors'])
