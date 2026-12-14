"""Bounded public-page retrieval and SEO extraction. No browser execution."""
from __future__ import annotations
import ipaddress
import re
import socket
import time
from dataclasses import dataclass, field, asdict
from urllib.parse import urljoin, urlsplit, urlunsplit
import certifi
import urllib3
from bs4 import BeautifulSoup

MAX_BYTES = 2 * 1024 * 1024
HEADERS = {"User-Agent": "SEOContentAnalyzer/2.0 (portfolio audit)", "Accept": "text/html,application/xhtml+xml", "Accept-Encoding": "identity"}

@dataclass
class PageData:
    url: str
    title: str = ""
    meta_description: str = ""
    h1: list[str] = field(default_factory=list)
    h2: list[str] = field(default_factory=list)
    h3: list[str] = field(default_factory=list)
    body_text: str = ""
    word_count: int = 0
    images_total: int = 0
    images_missing_alt: int = 0
    internal_links: int = 0
    external_links: int = 0
    def to_dict(self): return asdict(self)


def resolve_public(url):
    """Reject ambiguous URLs and all non-global DNS answers; return a pinned IP."""
    if not isinstance(url, str) or len(url) > 2048 or any(ord(c) <= 32 or ord(c)==127 for c in url) or "\\" in url:
        raise ValueError("Invalid URL.")
    if "://" not in url: url = "https://" + url
    p = urlsplit(url)
    if p.scheme not in ("http", "https") or not p.hostname or p.username is not None or p.password is not None:
        raise ValueError("Only public HTTP/HTTPS URLs without credentials are allowed.")
    host = p.hostname.rstrip('.').encode('idna').decode('ascii').lower()
    if not re.fullmatch(r"[a-z0-9.-]+", host) or '.' not in host or host.endswith(('.local','.localhost','.internal','.home.arpa')):
        raise ValueError("A public DNS hostname is required.")
    try: ipaddress.ip_address(host)
    except ValueError: pass
    else: raise ValueError("IP literals are not supported.")
    port = 443 if p.scheme=='https' else 80
    if p.port not in (None,port): raise ValueError("Non-standard ports are blocked.")
    try: answers = socket.getaddrinfo(host,port,type=socket.SOCK_STREAM)
    except OSError: raise ValueError("Could not resolve website.") from None
    addresses = sorted({a[4][0] for a in answers})
    if not addresses: raise ValueError("No website address found.")
    for addr in addresses:
        ip=ipaddress.ip_address(addr)
        if not ip.is_global or ip.is_multicast or ip.is_reserved or (ip.version==6 and (ip.ipv4_mapped or ip.sixtofour or ip.teredo)):
            raise ValueError("Non-public network destination blocked.")
    # Only IPv4 for this local prototype; no ambiguous IPv6 transition routes.
    ipv4=[a for a in addresses if ipaddress.ip_address(a).version==4]
    if not ipv4: raise ValueError("IPv4 public DNS address required.")
    return urlunsplit((p.scheme,host,p.path or '/',p.query,'')),host,port,ipv4[0]


def fetch_html(url, use_browser=False):
    """Return final URL and HTML; pin connection to verified address on every hop."""
    if use_browser: raise ValueError("Live browser rendering is disabled. Upload saved HTML instead.")
    deadline=time.monotonic()+30
    for hop in range(5):
        url,host,port,ip=resolve_public(url)
        p=urlsplit(url); target=urlunsplit(('','',p.path,p.query,''))
        remaining=deadline-time.monotonic()
        if remaining<=0: raise ValueError("Website retrieval timed out.")
        opts=dict(port=port,timeout=urllib3.Timeout(connect=min(5,remaining),read=min(5,remaining)),retries=False)
        pool=urllib3.HTTPSConnectionPool(ip,assert_hostname=host,server_hostname=host,cert_reqs='CERT_REQUIRED',ca_certs=certifi.where(),**opts) if p.scheme=='https' else urllib3.HTTPConnectionPool(ip,**opts)
        response=None
        try:
            response=pool.request('GET',target,headers={**HEADERS,'Host':host},redirect=False,preload_content=False,retries=False)
            if response.status in (301,302,303,307,308):
                location=response.headers.get('Location')
                if not location: raise ValueError("Invalid redirect.")
                new=urljoin(url,location)
                if p.scheme=='https' and urlsplit(new).scheme!='https': raise ValueError("HTTPS downgrade blocked.")
                url=new; continue
            if response.status!=200: raise ValueError(f"Website returned HTTP {response.status}.")
            if response.headers.get('Content-Type','').split(';')[0].strip().lower() not in ('text/html','application/xhtml+xml'):
                raise ValueError("Only HTML responses are supported.")
            if response.headers.get('Content-Encoding','identity').lower()!='identity': raise ValueError("Compressed responses are not supported.")
            raw=bytearray()
            while True:
                if time.monotonic()>deadline: raise ValueError("Website retrieval timed out.")
                chunk=response.read(65536,decode_content=False)
                if not chunk: break
                raw.extend(chunk)
                if len(raw)>MAX_BYTES: raise ValueError("HTML exceeds 2 MB limit.")
            return url,bytes(raw).decode('utf-8',errors='replace')
        except urllib3.exceptions.HTTPError: raise ValueError("Website connection failed.") from None
        finally:
            if response is not None: response.close()
            pool.close()
    raise ValueError("Too many redirects.")


def parse_html(url, html, max_chars=12000):
    if len(html.encode('utf-8'))>MAX_BYTES: raise ValueError("HTML exceeds 2 MB limit.")
    soup=BeautifulSoup(html,'html.parser')
    for tag in soup(['script','style','noscript','svg','iframe','template']): tag.decompose()
    data=PageData(url=url)
    data.title=soup.title.get_text(' ',strip=True)[:1000] if soup.title else ''
    meta=soup.find('meta',attrs={'name':re.compile('^description$',re.I)})
    data.meta_description=str(meta.get('content','')).strip()[:2000] if meta else ''
    for name in ('h1','h2','h3'): setattr(data,name,[h.get_text(' ',strip=True)[:300] for h in soup.find_all(name)[:100]])
    images=soup.find_all('img'); data.images_total=len(images)
    # Missing attribute differs from intentionally empty decorative alt text.
    data.images_missing_alt=sum(not img.has_attr('alt') for img in images)
    domain=urlsplit(url).hostname
    for a in soup.find_all('a',href=True):
        href=a['href'].strip()
        if not href or href.startswith('#'): continue
        try: link=urlsplit(urljoin(url,href))
        except ValueError: continue
        if link.scheme not in ('http','https') or not link.hostname: continue
        if link.hostname==domain: data.internal_links+=1
        else: data.external_links+=1
    main=soup.find('main') or soup.find('article') or soup.body or soup
    text=re.sub(r'\s+',' ',main.get_text(' ',strip=True)); data.word_count=len(text.split()); data.body_text=text[:max_chars]
    return data


def scrape(url,use_browser=False):
    final,html=fetch_html(url,use_browser); return parse_html(final,html)
