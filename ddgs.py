import re
import urllib.parse
import requests


class DDGS:
    def __init__(self, *args, **kwargs):
        self.headers = {"User-Agent": "Mozilla/5.0 (Linux; Android 13)"}

    def text(self, query, max_results=5, region=None, safesearch=None, timelimit=None, **kwargs):
        if not query or not str(query).strip():
            return []
        q = str(query).strip()
        try:
            r = requests.post("https://html.duckduckgo.com/html/", data={"q": q}, headers=self.headers, timeout=10)
            r.raise_for_status()
            links = re.findall(r'<a[^>]*class="[^"]*result__a[^"]*"[^>]*href="([^"]+)"[^>]*>(.*?)</a>', r.text, flags=re.S | re.I)
            out = []
            for href, title in links[:max_results]:
                clean_title = re.sub(r"\s+", " ", re.sub(r"<[^>]+>", "", title)).strip()
                clean_href = urllib.parse.unquote(href.strip())
                if "uddg=" in clean_href:
                    qs = urllib.parse.parse_qs(urllib.parse.urlparse(clean_href).query)
                    if "uddg" in qs:
                        clean_href = qs["uddg"][0]
                out.append({"title": clean_title or clean_href, "href": clean_href, "body": ""})
            return out
        except Exception:
            return []
