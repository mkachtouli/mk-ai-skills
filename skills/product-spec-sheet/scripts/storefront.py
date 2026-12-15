"""Inspect public page snapshots as data. No execution of remote scripts or CSS."""
from html.parser import HTMLParser
import json
import re
from urllib.parse import parse_qs, urljoin, urlsplit


def host(url):
    u = urlsplit(url)
    if u.scheme not in ('http', 'https') or u.username is not None:
        return ''
    return (u.hostname or '').removeprefix('www.')


def etsy(url):
    h = host(url)
    return h == 'etsy.com' or h.endswith('.etsy.com')


def shop_name(url):
    if not etsy(url):
        return ''
    u = urlsplit(url)
    match = re.match(r'^/(?:[a-z]{2}(?:-[a-z]{2})?/)?shop/([a-z0-9_]+)(?:/|$)', u.path, re.I)
    if match:
        return match.group(1)
    sub = re.fullmatch(r'([a-z0-9_]+)\.etsy\.com', host(url))
    if sub and sub.group(1) not in ('help', 'community', 'accounts', 'api', 'm', 'blog'):
        return sub.group(1)
    return ''


def link(base, value):
    if isinstance(value, dict):
        value = value.get('url') or value.get('contentUrl')
    if not isinstance(value, str) or not value.strip():
        return ''
    try:
        url = urljoin(base, value.strip())
        return url if host(url) and url.startswith('https://') else ''
    except ValueError:
        return ''


def color(value):
    value = value.strip()
    if re.fullmatch(r'#[0-9a-fA-F]{3}', value):
        value = '#' + ''.join(ch*2 for ch in value[1:])
    if re.fullmatch(r'#[0-9a-fA-F]{6}', value):
        return value.upper()
    rgb = re.fullmatch(r'(?:rgb\()?\s*(\d{1,3})[, ]+([0-9]{1,3})[, ]+([0-9]{1,3})\s*\)?', value)
    if rgb and max(map(int, rgb.groups())) <= 255:
        return '#' + ''.join(f'{int(n):02X}' for n in rgb.groups())


def design(css, theme=''):
    """Capture candidates from the first theme scheme, not arbitrary product swatches."""
    variables = {}
    for key, value in re.findall(r'--([\w-]+)\s*:\s*([^;{}]{1,160})', re.sub(r'/\*.*?\*/','',css,flags=re.S)):
        variables.setdefault(key, value.strip())

    def lookup(keys):
        for key in keys.split():
            value = variables.get(key, '')
            for _ in range(4):
                ref = re.fullmatch(r'var\(--([\w-]+)\)', value)
                if not ref:
                    break
                value = variables.get(ref.group(1), '')
            if value:
                return value
        return ''

    palette = {}
    for role, keys in {'ink':'color-foreground text-color color-text', 'accent':'color-accent color-primary primary-color brand-color color-button',
                       'background':'color-background background-color', 'link':'color-link', 'theme':'theme-color'}.items():
        val = color(theme if role == 'theme' else lookup(keys))
        if val:
            palette[role] = val
    ui = {}
    for key, keys in {'heading':'font-heading-family heading-font font-heading', 'body':'font-body-family body-font font-body',
                      'heading_weight':'font-heading-weight','body_weight':'font-body-weight',
                      'button_radius':'buttons-radius radius-button button-radius','border_width':'buttons-border-width',
                      'card_radius':'product-card-corner-radius card-radius','heading_scale':'font-heading-scale'}.items():
        value = lookup(keys).replace('"','').replace("'",'')
        if re.fullmatch(r'[\w .,%+-]{1,80}', value):
            ui[key] = value
    return {'colors':palette, 'ui':ui}


class Snapshot(HTMLParser):
    def __init__(self, url, html):
        super().__init__()
        self.url = url
        self.meta, self.css, self.nodes = {}, [], []
        self.logos, self.contacts, self.sellers, self.shop_links = [], [], [], []
        self.header = False
        self.capture = ''
        self.feed(html)
        self.close()

    def handle_starttag(self, tag, attrs):
        a = {k:v or '' for k,v in attrs}
        if tag == 'header':
            self.header = True
        if tag == 'style' or (tag == 'script' and a.get('type','').lower() == 'application/ld+json'):
            self.capture = tag
        if tag == 'meta':
            self.meta.setdefault(a.get('property') or a.get('name'), a.get('content',''))
        if tag == 'img':
            src = link(self.url, a.get('src') or a.get('data-src'))
            hints = ' '.join([a.get('class',''),a.get('id',''),src]).lower()
            if src and ('logo' in hints or 'wordmark' in hints) and (self.header or 'header' in hints):
                self.logos.append(src)
        if tag == 'a':
            dest = link(self.url,a.get('href'))
            if dest and host(dest)==host(self.url) and re.search(r'/(?:contact(?:-us)?|support)/?$',urlsplit(dest).path,re.I):
                self.contacts.append(dest)
            if etsy(self.url) and shop_name(dest):
                self.shop_links.append(shop_name(dest))
                if any(k in a for k in ('data-shop-name','data-shop-home-link','data-seller-link')):
                    self.sellers.append(shop_name(dest))

    def handle_endtag(self, tag):
        if tag == 'header':
            self.header = False
        if tag == self.capture:
            self.capture = ''

    def handle_data(self, data):
        if self.capture == 'style':
            self.css.append(data)
        if self.capture == 'script':
            try:
                items = json.loads(data)
            except (ValueError, RecursionError):
                return
            for item in items if isinstance(items,list) else [items]:
                if isinstance(item,dict):
                    self.nodes.append(item)
                    if isinstance(item.get('@graph'),list):
                        self.nodes.extend(x for x in item['@graph'] if isinstance(x,dict))


def names(value):
    for v in value if isinstance(value,list) else [value]:
        if isinstance(v,dict):
            v = v.get('name')
        if isinstance(v,str) and 0 < len(v.strip()) < 120:
            yield v.strip()


def inspect_page(url, html, css='', marketplace=False):
    page = Snapshot(url, html)
    marketplace = marketplace or etsy(url)
    signals = []
    def add(role, value):
        for name in names(value):
            if name.casefold() not in ('etsy','shopify','amazon','ebay','etsy.com') and (role,name) not in signals:
                signals.append((role,name))
    for node in page.nodes:
        kind = node.get('@type')
        types = kind if isinstance(kind,list) else [kind]
        if 'Product' in types or 'ProductGroup' in types:
            add('product',node.get('brand'))
            offers = node.get('offers',[])
            for offer in [node] + (offers if isinstance(offers,list) else [offers]):
                if isinstance(offer,dict):
                    add('seller',offer.get('seller'))
        if not marketplace and ('Organization' in types or 'OnlineStore' in types):
            add('organization',node.get('name'))
            logo = link(url,node.get('logo'))
            if logo:
                page.logos.append(logo)
    add('product',page.meta.get('product:brand'))
    if marketplace:
        add('seller',page.sellers)
        if not page.sellers and len(set(page.shop_links)) == 1:
            add('shop_link',page.shop_links[0])
        return {'signals':signals}
    add('site',page.meta.get('og:site_name'))
    page.contacts.sort(key=lambda u: bool(urlsplit(u).query))
    return dict(signals=signals, logo_candidates=list(dict.fromkeys(page.logos))[:4],
                support_candidates=list(dict.fromkeys(page.contacts))[:4],
                **design('\n'.join(page.css)+'\n'+css, page.meta.get('theme-color','')))


def etsy_id(url):
    if not etsy(url):
        return None
    match = re.match(r'^/(?:[a-z]{2}(?:-[a-z]{2})?/)?listing/([0-9]+)(?:/|$)', urlsplit(url).path, re.I)
    return match.group(1) if match else None


def check_shop_link(url, seller_url):
    if not host(seller_url):
        raise ValueError("The seller link must be a public HTTP(S) URL.")
    if etsy(url):
        if not shop_name(seller_url):
            raise ValueError("Provide the Etsy seller's shop URL from this listing.")
        ids = parse_qs(urlsplit(seller_url).query).get("listing_id")
        if ids and etsy_id(url) and ids != [etsy_id(url)]:
            raise ValueError("Seller link refers to a different listing.")


def public_listing(url):
    """Read only the canonical public Etsy listing ID. Never replay user query parameters."""
    from http.client import HTTPSConnection, HTTPException
    if host(url) != 'etsy.com':
        return ''
    listing = etsy_id(url)
    if not listing:
        return ''
    conn = HTTPSConnection('www.etsy.com', timeout=8)
    try:
        conn.request('GET', '/listing/' + listing, headers={'Accept':'text/html'})
        response = conn.getresponse()
        if response.status == 200 and 'text/html' in response.getheader('Content-Type',''):
            return response.read(5_000_000).decode('utf-8', errors='replace')
    except (OSError, HTTPException):
        pass
    finally:
        conn.close()
    return ''
