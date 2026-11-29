"""Tell Bing and the other IndexNow search engines (Yandex, Seznam, Naver) about every page on the site.

    python3 tools/indexnow.py      (run after a deploy is live, e.g. after adding or rewriting a page)

Bing's index also feeds ChatGPT search, Microsoft Copilot, DuckDuckGo and Yahoo. Google doesn't take IndexNow:
for Google, the site is registered in Google Search Console (see README, "Showing up in search").

The key is public by design. IndexNow checks that https://brianyue.me/<KEY>.txt contains it, which proves the
request comes from whoever runs the site. Keep that file in the repository root.
"""
import json, re, sys, urllib.request

SITE, HOST = 'https://brianyue.me', 'brianyue.me'
KEY = 'e145e00d3f1ab9206c096895a8642965'


def main():
    urls = re.findall(r'<loc>([^<]+)</loc>', urllib.request.urlopen(SITE + '/sitemap.xml', timeout=30).read().decode())
    body = json.dumps({'host': HOST, 'key': KEY, 'keyLocation': f'{SITE}/{KEY}.txt', 'urlList': urls}).encode()
    req = urllib.request.Request('https://api.indexnow.org/indexnow', data=body, method='POST',
                                 headers={'Content-Type': 'application/json; charset=utf-8'})
    try:
        with urllib.request.urlopen(req, timeout=30) as r:
            print(f'IndexNow: {r.status} for {len(urls)} pages (200 = accepted, 202 = accepted, key check pending)')
    except urllib.error.HTTPError as e:
        print(f'IndexNow refused it: {e.code} {e.read().decode(errors="replace")[:300]}')
        sys.exit(1)


if __name__ == '__main__':
    main()
