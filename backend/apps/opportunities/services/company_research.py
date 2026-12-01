
import ipaddress
import socket
from urllib.parse import urlparse

import requests
from bs4 import BeautifulSoup

MAX_PAGE_BYTES = 1_000_000
MAX_TEXT_CHARACTERS = 15000


def validate_public_website(url):
    """
    Only allow public HTTP/HTTPS websites.
    Avoid localhost, private networks and unusual ports.
    """
    parsed = urlparse(url)

    if parsed.scheme not in ("http", "https"):
        raise ValueError("Company website must use HTTP or HTTPS.")

    hostname = parsed.hostname

    if not hostname:
        raise ValueError("Company website has no valid hostname.")

    if parsed.username or parsed.password:
        raise ValueError("Website URLs must not contain credentials.")

    if parsed.port and parsed.port not in (80, 443):
        raise ValueError("Website uses an unsupported port.")

    if hostname.lower() in ("localhost",):
        raise ValueError("Local websites are not allowed.")

    try:
        addresses = socket.getaddrinfo(hostname, None)
    except socket.gaierror:
        raise ValueError("Could not resolve the company's website.")

    if not addresses:
        raise ValueError("Could not resolve the company's website.")

    for address in addresses:
        ip = ipaddress.ip_address(address[4][0])

        if not ip.is_global:
            raise ValueError("Private or non-public website addresses are not allowed.")

    return url


def fetch_company_website(url):
    """
    Fetch the company's homepage only.
    Redirects are disabled so a public URL cannot redirect to a private host.
    """
    validate_public_website(url)

    response = requests.get(
        url,
        timeout=(5, 15),
        headers={
            "User-Agent": "RoleRadarResearchBot/1.0",
            "Accept": "text/html",
        },
        allow_redirects=False,
        stream=True,
    )

    if response.status_code in (301, 302, 303, 307, 308):
        raise ValueError("The company website redirected. Add its final URL to the company record.")

    response.raise_for_status()

    content_type = response.headers.get("Content-Type", "").lower()
    if "text/html" not in content_type:
        raise ValueError("The company website did not return an HTML page.")

    chunks = []
    total_bytes = 0

    for chunk in response.iter_content(chunk_size=8192):
        if not chunk:
            continue

        total_bytes += len(chunk)

        if total_bytes > MAX_PAGE_BYTES:
            raise ValueError("The company website page is too large to process.")

        chunks.append(chunk)

    html = b"".join(chunks)
    soup = BeautifulSoup(html, "html.parser")

    for element in soup(["script", "style", "noscript", "svg", "nav", "footer"]):
        element.decompose()

    title = soup.title.get_text(" ", strip=True) if soup.title else ""

    description_tag = soup.find(
        "meta",
        attrs={"name": lambda value: value and value.lower() == "description"},
    )
    description = (
        description_tag.get("content", "")
        if description_tag else ""
    )

    page_text = soup.get_text(" ", strip=True)

    return {
        "url": url,
        "title": title[:300],
        "description": description[:1000],
        "text": page_text[:MAX_TEXT_CHARACTERS],
    }
