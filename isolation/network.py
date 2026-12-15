"""Public HTTP over the isolation pipe.

The host calls fetch() to validate and execute one request at a pinned IP.
The worker calls install() to route its tool through the pipe, including redirects.
"""
from __future__ import annotations

import asyncio
import base64
import http.client
import ipaddress
import json
import os
import re
import socket
import ssl
from typing import BinaryIO
from urllib.parse import urlencode, urljoin, urlsplit

from .protocol import MAX_WIRE
from .provider_policy import PROVIDER_TOOLS, validate as validate_provider

MAX_BYTES = 4 * 1024 * 1024
_SEARCH_TOOLS = frozenset({'web_search', 'pubmed_search'})
NETWORK_TOOLS = PROVIDER_TOOLS | _SEARCH_TOOLS | {'web_fetch', 'pdb_download'}


def _proxy():
    if os.getenv('AGENT_DISABLE_PROXY', '').lower() in {'1', 'true', 'yes'}:
        return ''
    return os.getenv('AGENT_PROXY', '')


def _addresses(host, port):
    try:
        return [str(ipaddress.ip_address(host))]
    except ValueError:
        pass
    # Proxy deployments may have a filtered local DNS resolver. Resolve through
    # TLS-authenticated DNS, then still validate and pin the resulting addresses.
    mode = os.getenv('AGENT_PUBLIC_DNS', 'google' if _proxy() else 'system')
    if mode == 'system':
        return [item[4][0] for item in socket.getaddrinfo(host, port, type=socket.SOCK_STREAM)]
    if mode != 'google':
        raise ValueError('AGENT_PUBLIC_DNS must be system or google.')
    url = urlsplit('https://dns.google/resolve?' + urlencode({'name': host, 'type': 'A'}))
    reply = _exchange(url, 'dns.google', 443, '8.8.8.8')
    if reply['status'] != 200:
        raise ValueError('Public DNS lookup failed.')
    payload = json.loads(base64.b64decode(reply['body']))
    return [item['data'] for item in payload.get('Answer', []) if item.get('type') == 1]


def destination(url: str):
    if not isinstance(url, str) or len(url) > 12000 or any(ord(c) < 33 for c in url):
        raise ValueError('Invalid public URL.')
    parsed = urlsplit(url)
    if (parsed.scheme not in {'http', 'https'} or not parsed.hostname
            or parsed.username is not None or parsed.password is not None
            or parsed.fragment or '%' in parsed.hostname):
        raise ValueError('Only public HTTP(S) URLs without credentials are allowed.')
    port = parsed.port or (443 if parsed.scheme == 'https' else 80)
    if port not in {80, 443}:
        raise ValueError('Public retrieval supports ports 80 and 443 only.')
    host = parsed.hostname.encode('idna').decode('ascii')
    addresses = _addresses(host, port)
    def permitted(address):
        ip = ipaddress.ip_address(address)
        if not ip.is_global:
            return False
        if ip.version == 6:
            return (ip in ipaddress.ip_network('2000::/3') and not ip.sixtofour
                    and not ip.teredo and not ip.ipv4_mapped)
        return True
    if not addresses or not all(permitted(address) for address in addresses):
        raise ValueError('Private and special-purpose addresses are not permitted.')
    return parsed, host, port, addresses[0]


def fetch(url: str | dict, tool: str) -> dict:
    """Validate a single hop on the host and return a bounded JSON reply."""
    if tool not in NETWORK_TOOLS:
        raise ValueError('This tool has no network capability.')
    method, body, content_type = 'GET', None, ''
    if isinstance(url, dict):
        if tool not in PROVIDER_TOOLS or set(url) - {'url', 'method', 'body', 'content_type'}:
            raise ValueError('Invalid provider request.')
        method, body, content_type = url.get('method', 'GET'), url.get('body'), url.get('content_type', '')
        url = url.get('url')
        if method not in {'GET', 'POST'} or (body is not None and (not isinstance(body, str) or len(body.encode()) > 128 * 1024)):
            raise ValueError('Provider request exceeds its method or body limit.')
        if method == 'GET' and body is not None:
            raise ValueError('GET requests cannot carry a body.')
    parsed, host, port, address = destination(url)
    if tool in PROVIDER_TOOLS:
        validate_provider(tool, parsed, method, body, content_type)
    if tool == 'pdb_download' and (parsed.scheme != 'https' or port != 443 or host != 'files.rcsb.org'
            or not re.fullmatch(r'/download/[A-Z0-9]{4}\.(?:cif|pdb|bcif)', parsed.path)
            or parsed.query):
        raise ValueError('PDB retrieval permits only RCSB structure download URLs.')
    if tool == 'web_search' and (host != 'html.duckduckgo.com' or parsed.path != '/html/'):
        raise ValueError('Search endpoint is not permitted.')
    if tool == 'pubmed_search' and (host != 'eutils.ncbi.nlm.nih.gov'
            or parsed.path not in {'/entrez/eutils/esearch.fcgi', '/entrez/eutils/efetch.fcgi'}):
        raise ValueError('Literature endpoint is not permitted.')
    if method == 'POST':
        return _exchange(parsed, host, port, address, method=method, body=body, content_type=content_type)
    return _exchange(parsed, host, port, address)


def _exchange(parsed, host, port, address, *, method='GET', body=None, content_type=''):
    sock = None
    connection = http.client.HTTPConnection(host, port, timeout=20)
    try:
        proxy = _proxy()
        if proxy:
            import socks
            gateway = urlsplit(proxy)
            if gateway.scheme not in {'socks', 'socks5', 'socks5h'} or not gateway.hostname:
                raise ValueError('Public retrieval requires a SOCKS5 AGENT_PROXY or a direct connection.')
            sock = socks.create_connection((address, port), timeout=20, proxy_type=socks.SOCKS5,
                proxy_addr=gateway.hostname, proxy_port=gateway.port or 1080, proxy_rdns=False,
                proxy_username=gateway.username, proxy_password=gateway.password)
        else:
            sock = socket.create_connection((address, port), timeout=20)
        if parsed.scheme == 'https':
            sock = ssl.create_default_context().wrap_socket(sock, server_hostname=host)
        connection.sock = sock
        path = parsed.path or '/'
        if parsed.query:
            path += '?' + parsed.query
        headers = {'User-Agent': 'Pipeline2Agent/1.0', 'Accept-Encoding': 'identity', 'Connection': 'close'}
        if host == 'www.ebi.ac.uk' and parsed.path.startswith('/QuickGO/services/'):
            headers['Accept'] = 'application/json'
        if body is not None:
            headers['Content-Type'] = content_type
        connection.request(method, path, body=body.encode() if body is not None else None, headers=headers)
        response = connection.getresponse()
        data = response.read(MAX_BYTES + 1)
        if len(data) > MAX_BYTES:
            raise ValueError('Public response exceeds 4 MiB.')
        if response.getheader('Content-Encoding', 'identity').lower() != 'identity':
            raise ValueError('Compressed public responses are not supported.')
        # No Set-Cookie, authentication headers, or other ambient capabilities.
        allowed = ('Content-Type', 'Location')
        if host == 'rest.uniprot.org':
            allowed += ('X-Total-Results', 'X-UniProt-Release')
        return {'status': response.status, 'headers': {key: response.getheader(key, '')
                for key in allowed}, 'body': base64.b64encode(data).decode('ascii')}
    finally:
        connection.close()
        if sock is not None:
            sock.close()


def install(module, name: str, reader: BinaryIO, writer: BinaryIO) -> None:
    """Route one disposable worker's tool through its supervisor."""
    client = _WorkerClient(name, reader, writer)
    if name in PROVIDER_TOOLS:
        client.install_provider_transport()
    elif name == 'pdb_download':
        from tools.infrastructure.providers.pdb import client as pdb_client
        pdb_client.request_http = client.structure_request
    elif name == 'web_fetch':
        module._fetch = client.page
    elif name in _SEARCH_TOOLS:
        module.request = client.search
    else:
        raise ValueError('This tool has no network capability.')


class _WorkerClient:
    """Send requests over the worker's bounded JSON pipe."""

    def __init__(self, name: str, reader: BinaryIO, writer: BinaryIO):
        self.name = name
        self.reader = reader
        self.writer = writer

    def request(self, payload: str | dict) -> dict:
        self.writer.write(json.dumps({'network_request': payload}).encode() + b'\n')
        self.writer.flush()
        line = self.reader.readline(MAX_WIRE + 1)
        if len(line) > MAX_WIRE:
            raise ValueError('Broker response exceeds its limit.')
        reply = json.loads(line)
        if 'error' in reply:
            raise ValueError(reply['error'])
        reply['body'] = base64.b64decode(reply['body'], validate=True)
        return reply

    async def search(self, url, params):
        reply = await asyncio.to_thread(self.request, url + '?' + urlencode(params))
        body = reply['body'].decode('utf-8', errors='replace')
        if self.name == 'web_search':
            from tools.infrastructure.tool_support.web import check_search_response
            check_search_response(reply['status'], body)
        elif not 200 <= reply['status'] < 300:
            raise ValueError(f"Search endpoint returned HTTP {reply['status']}.")
        return body

    async def page(self, url):
        from tools.infrastructure.tool_support.web import read_page
        for attempt in range(4):
            reply = await asyncio.to_thread(self.request, url)
            if 300 <= reply['status'] < 400:
                target = reply['headers'].get('Location')
                if not target or attempt == 3:
                    raise ValueError('Web source exceeded three redirects or has no redirect target.')
                url = urljoin(url, target)
                continue
            if not 200 <= reply['status'] < 300:
                raise ValueError(f"Web source returned HTTP {reply['status']}.")
            return read_page(url, reply['headers'].get('Content-Type', ''), reply['body'])
        raise ValueError('Web source could not be fetched.')

    def structure_request(self, method, url, **kwargs):
        import requests

        if method != 'GET':
            raise ValueError('PDB retrieval permits GET only.')
        reply = self.request(url)
        if not 200 <= reply['status'] < 300:
            raise ValueError(f"PDB download returned HTTP {reply['status']}.")
        response = requests.Response()
        response.status_code = reply['status']
        response.url = url
        response.headers.update(reply['headers'])
        response._content = reply['body']
        return response

    def install_provider_transport(self) -> None:
        """Adapt requests.Session inside this worker without sending credentials."""
        import requests

        def provider_request(session, method, url, params=None, data=None, json=None, **kwargs):
            # PreparedRequest handles the provider's query/form encoding. Ambient
            # headers, cookies, proxies and authentication never cross the pipe.
            prepared = requests.Request(method.upper(), url, params=params, data=data, json=json).prepare()
            body = prepared.body
            if isinstance(body, bytes):
                body = body.decode('utf-8')
            for attempt in range(4):
                reply = self.request({
                    'url': prepared.url, 'method': prepared.method, 'body': body,
                    'content_type': prepared.headers.get('Content-Type', ''),
                })
                if 300 <= reply['status'] < 400:
                    if prepared.method != 'GET' or attempt == 3 or not reply['headers'].get('Location'):
                        raise ValueError('Provider redirect cannot be followed.')
                    prepared.url = urljoin(prepared.url, reply['headers']['Location'])
                    continue  # Each redirect is independently validated by the broker.
                response = requests.Response()
                response.status_code, response.url = reply['status'], prepared.url
                response.headers.update(reply['headers'])
                response._content, response._content_consumed = reply['body'], True
                response.encoding = 'utf-8'
                return response
            raise ValueError('Provider redirect limit exceeded.')

        requests.sessions.Session.request = provider_request
