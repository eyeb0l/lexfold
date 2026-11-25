"""Archive the point-in-time legal source material for the place and housing studies.

Run without options to verify local snapshots. Use --refresh to retrieve the cited
legislation XML and regenerate its manifest. External reports and judgments are
cited in the dossiers and checked in the accompanying research notes.
"""
import argparse
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
import gzip
import hashlib
import json
from pathlib import Path
import subprocess
import xml.etree.ElementTree as ET

ROOT = Path(__file__).resolve().parent
ARCHIVE = ROOT / 'evidence'
MANIFEST = ARCHIVE / 'manifest.json'
LEG = '{http://www.legislation.gov.uk/namespaces/legislation}'
DC = '{http://purl.org/dc/elements/1.1/}'


def statutory_urls():
    content = json.loads((ROOT / 'data.json').read_text())
    return sorted({
        url for collection in ('areas', 'dossiers', 'drafts')
        for item in content[collection] for url in item['sources']
        if url.startswith('https://www.legislation.gov.uk/')
        and url.endswith(('/2025-01-01', '/made'))
    })


def fetch(url):
    xml = subprocess.check_output([
        'curl', '--fail', '--silent', '--show-error', '--location',
        '--retry', '2', '--max-time', '35', url + '/data.xml',
    ])
    root = ET.fromstring(xml)
    if root.tag != LEG + 'Legislation':
        raise ValueError(f'Expected legislative XML at {url}')
    name = url.removeprefix('https://www.legislation.gov.uk/').replace('/', '-') + '.xml.gz'
    (ARCHIVE / name).write_bytes(gzip.compress(xml, mtime=0))
    return dict(url=url, title=root.findtext('.//' + DC + 'title'), snapshot=name,
                version='as made' if url.endswith('/made') else 'as at 2025-01-01',
                sha256_xml=hashlib.sha256(xml).hexdigest())


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--refresh', action='store_true')
    options = parser.parse_args()
    if options.refresh:
        ARCHIVE.mkdir(exist_ok=True)
        with ThreadPoolExecutor(max_workers=3) as pool:
            entries = list(pool.map(fetch, statutory_urls()))
        manifest = dict(retrieved_utc=datetime.now(timezone.utc).isoformat(), sources=entries)
        MANIFEST.write_text(json.dumps(manifest, ensure_ascii=False, indent=2) + '\n')
    entries = json.loads(MANIFEST.read_text())['sources']
    if sorted(row['url'] for row in entries) != statutory_urls():
        raise ValueError('Manifest and published statutory sources differ')
    for row in entries:
        xml = gzip.decompress((ARCHIVE / row['snapshot']).read_bytes())
        if hashlib.sha256(xml).hexdigest() != row['sha256_xml']:
            raise ValueError(f"Snapshot digest mismatch: {row['snapshot']}")
    print(f'{len(entries)} official legislative snapshots verified')


if __name__ == '__main__':
    main()
