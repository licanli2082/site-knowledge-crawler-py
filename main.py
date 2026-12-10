import json, re
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import urljoin, urlparse
from urllib.request import Request, urlopen

class TextExtractor(HTMLParser):
    def __init__(self):
        super().__init__()
        self.skip = 0
        self.parts, self.links = [], []
    def handle_starttag(self, tag, attrs):
        if tag in {'script', 'style', 'noscript'}:
            self.skip += 1
        if tag == 'a' and (href := dict(attrs).get('href')):
            self.links.append(href)
    def handle_endtag(self, tag):
        if tag in {'script', 'style', 'noscript'} and self.skip:
            self.skip -= 1
    def handle_data(self, data):
        if not self.skip and (text := re.sub(r'\s+', ' ', data).strip()):
            self.parts.append(text)

def fetch(url):
    req = Request(url, headers={'User-Agent': 'KnowledgeCrawler/1.0'})
    with urlopen(req, timeout=15) as resp:
        return resp.read().decode('utf-8', errors='ignore')

def crawl(start_url, max_pages=5):
    base = urlparse(start_url)
    queue, seen, pages = [start_url], set(), []
    while queue and len(pages) < max_pages:
        url = queue.pop(0)
        if url in seen or urlparse(url).netloc != base.netloc:
            continue
        seen.add(url)
        try:
            html = fetch(url)
        except Exception as exc:
            print(f'Skip {url}: {exc}')
            continue
        parser = TextExtractor()
        parser.feed(html)
        pages.append({'url': url, 'text': ' '.join(parser.parts)})
        for href in parser.links:
            nxt = urljoin(url, href).split('#')[0]
            if nxt.startswith('http') and nxt not in seen:
                queue.append(nxt)
    return pages

def main():
    pages = crawl('https://example.com')
    out = Path('knowledge/site-knowledge.json')
    out.parent.mkdir(exist_ok=True)
    out.write_text(json.dumps(pages, ensure_ascii=False, indent=2), encoding='utf-8')
    print(f'Wrote {len(pages)} pages to {out}')

if __name__ == '__main__':
    main()