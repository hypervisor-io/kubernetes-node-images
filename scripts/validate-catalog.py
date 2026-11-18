#!/usr/bin/env python3
"""Validate catalog/versions.json. CI-free: python3 standard library only.

  validate-catalog.py [--offline] [--full-sha256] [path]

Checks the schema fields, that upgrade-from names only versions in the file, and (unless --offline) that every image
URL answers HEAD with the listed size and every autoscaler digest resolves on ghcr.io. --full-sha256 downloads each
image once (streamed, nothing kept) and compares the hash.
"""
import hashlib, json, re, sys, urllib.request

args = [a for a in sys.argv[1:] if not a.startswith('--')]
offline = '--offline' in sys.argv
full = '--full-sha256' in sys.argv
path = args[0] if args else 'catalog/versions.json'
errors = []
def bad(msg): errors.append(msg)

doc = json.load(open(path))
if doc.get('schema') != 1 or doc.get('purpose') != 'hks-kubernetes-version-catalogue': bad('schema/purpose')
if not isinstance(doc.get('revision'), int) or doc['revision'] < 1: bad('revision')
semver = re.compile(r'^\d+\.\d+\.\d+$')
seen = [v.get('semantic_version') for v in doc.get('versions', [])]
if len(seen) != len(set(seen)): bad('duplicate version')
for v in doc.get('versions', []):
    n = v.get('semantic_version', '?')
    if not semver.match(n): bad(f'{n}: semantic_version')
    if v.get('state') not in ('active', 'deprecated', 'eol'): bad(f'{n}: state')
    if not re.match(r'^\d{4}-\d{2}-\d{2}$', v.get('eol_date') or ''): bad(f'{n}: eol_date')
    for u in v.get('supported_upgrade_from', []):
        if u not in seen: bad(f'{n}: upgrade-from {u} is not in the catalogue')
    ca = v.get('cluster_autoscaler_image', '')
    m = re.match(r'^ghcr\.io/hypervisor-io/([a-z0-9._-]+):([A-Za-z0-9._-]+)@(sha256:[0-9a-f]{64})$', ca)
    if not m: bad(f'{n}: cluster_autoscaler_image'); 
    elif not offline:
        try:
            tok = json.load(urllib.request.urlopen(f'https://ghcr.io/token?service=ghcr.io&scope=repository:hypervisor-io/{m.group(1)}:pull', timeout=20))['token']
            req = urllib.request.Request(f'https://ghcr.io/v2/hypervisor-io/{m.group(1)}/manifests/{m.group(2)}', method='HEAD', headers={'Authorization': 'Bearer ' + tok, 'Accept': 'application/vnd.oci.image.index.v1+json, application/vnd.docker.distribution.manifest.list.v2+json, application/vnd.oci.image.manifest.v1+json, application/vnd.docker.distribution.manifest.v2+json'})
            got = urllib.request.urlopen(req, timeout=20).headers.get('Docker-Content-Digest')
            if got != m.group(3): bad(f'{n}: autoscaler digest {m.group(3)} but registry says {got}')
        except Exception as e: bad(f'{n}: autoscaler lookup failed: {e}')
    for role in ('control_plane', 'worker'):
        i = v.get('images', {}).get(role, {})
        if not re.match(r'^[0-9a-f]{64}$', i.get('sha256', '')): bad(f'{n} {role}: sha256')
        if i.get('sha256_source') not in ('published', 'self-computed'): bad(f'{n} {role}: sha256_source')
        if not isinstance(i.get('size'), int) or i['size'] < 1: bad(f'{n} {role}: size')
        if not str(i.get('url', '')).startswith('https://') or not i['url'].endswith('.qcow2'): bad(f'{n} {role}: url')
        if offline: continue
        try:
            r = urllib.request.urlopen(urllib.request.Request(i['url'], method='HEAD', headers={'User-Agent': 'curl/8'}), timeout=30)
            if int(r.headers.get('Content-Length', -1)) != i['size']: bad(f'{n} {role}: size differs from Content-Length')
        except Exception as e: bad(f'{n} {role}: HEAD failed: {e}'); continue
        if full:
            h = hashlib.sha256()
            with urllib.request.urlopen(urllib.request.Request(i['url'], headers={'User-Agent': 'curl/8'}), timeout=60) as s:
                while (b := s.read(1 << 20)): h.update(b)
            if h.hexdigest() != i['sha256']: bad(f'{n} {role}: sha256 differs from the file')
print('FAIL' if errors else 'OK', *errors, sep='\n' if errors else ' ')
sys.exit(1 if errors else 0)
