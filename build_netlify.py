from argparse import ArgumentParser
import json
import os
from pathlib import Path
from shutil import copytree, copy2, rmtree
from urllib.parse import urlsplit
from html import escape
from server import DATA_ROOT, ROOT, STATIC_ROOT, TYPES, SECURITY_HEADERS, page

parser = ArgumentParser(description='Build the Netlify site into a new directory.')
parser.add_argument('--output', type=Path, default=ROOT / 'dist')
parser.add_argument('--url')
args = parser.parse_args()
if args.url is None:
    # Netlify's URL variable can use http:// when HTTPS is not flagged on the
    # project, although Netlify serves the site over HTTPS. Canonical URLs and
    # the sitemap must use HTTPS, so upgrade the scheme instead of failing.
    env_url = os.environ.get('URL', '').strip()
    if env_url.lower().startswith('http://'):
        env_url = 'https://' + env_url[len('http://'):]
    args.url = env_url
base = args.url.rstrip('/')
if base:
    origin = urlsplit(base)
    if origin.scheme != 'https' or not origin.netloc or origin.path or origin.query or origin.fragment:
        parser.error('--url must be the HTTPS site origin, without a path.')
output = args.output.resolve()
default_output = (ROOT / 'dist').resolve()
if output == default_output and output.is_dir():
    # dist is generated build output (ignored by git), so replace a stale copy
    # left by an earlier build. A custom --output directory is never removed.
    rmtree(output)
output.mkdir(parents=True, exist_ok=False)
data = json.loads((DATA_ROOT / 'catalogue.json').read_text(encoding='utf-8-sig'))
routes = ['/', '/catalogue', '/about', '/contact', '/quote', '/calculator']
routes.extend('/category/' + key for key in TYPES)
routes.extend('/product/' + product['slug'] for product in data if product['category'] and not product['review'])
for route in [*routes, '/404']:
    target = output / (route.lstrip('/') + '.html' if route != '/' else 'index.html')
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(page(route, base), encoding='utf-8')
copytree(STATIC_ROOT, output / 'static', ignore=lambda _, names: {'foundry-hero.mp4'}.intersection(names))
copy2(STATIC_ROOT / 'images' / 'favicon.webp', output / 'favicon.webp')
redirects = json.loads((DATA_ROOT / 'redirects.json').read_text(encoding='utf-8-sig'))
for origin, destination in redirects.items():
    if urlsplit(destination).path not in routes:
        raise ValueError(f'Invalid redirect: {origin} → {destination}')
(output / '_redirects').write_text(''.join(f'{src} {dest} 301\n' for src, dest in redirects.items()), encoding='utf-8')
headers = dict(SECURITY_HEADERS)
headers['Strict-Transport-Security'] = 'max-age=31536000'
(output / '_headers').write_text(
    '/*\n' + ''.join(f'  {name}: {value}\n' for name, value in headers.items())
    + '/static/*\n  Cache-Control: public, max-age=86400\n', encoding='utf-8')
robots = 'User-agent: *\nAllow: /\n'
if base:
    robots += f'Sitemap: {base}/sitemap.xml\n'
    sitemap = ''.join(f'<url><loc>{escape(base + route)}</loc></url>\n' for route in routes)
    (output / 'sitemap.xml').write_text('<?xml version="1.0" encoding="UTF-8"?>\n'
        '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n' + sitemap + '</urlset>\n', encoding='utf-8')
(output / 'robots.txt').write_text(robots, encoding='utf-8')
print(f'Built {len(routes)} pages and {len(redirects)} redirects in {output}.')
