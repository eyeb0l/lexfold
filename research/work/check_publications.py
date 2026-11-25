"""Recheck selected publication-level findings. Python 3 and curl; no credentials."""
from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
from html.parser import HTMLParser
import json
from pathlib import Path
import subprocess
import sys
from xml.etree import ElementTree as ET

L = 'https://www.legislation.gov.uk/'
G = 'https://www.gov.uk/api/content/'
SOURCES = {
    'rule': L + 'uksi/1998/3132/rule/6.26/2025-01-01/data.xml',
    'amendment': L + 'uksi/2011/88/rule/4/made/data.xml',
    'court_rules': 'https://www.justice.gov.uk/courts/procedure-rules/civil/rules/part06',
    'gate': L + 'ukpga/1970/9/section/59A/2025-01-01/data.xml',
    'original': L + 'uksi/1996/1654/made/data.xml',
    'money_change': L + 'uksi/2008/838/made/data.xml',
    'fraction_change': L + 'uksi/1997/2491/made/data.xml',
    'effects': L + 'changes/affected/uksi/1996/1654/data.feed',
    'sam': G + 'hmrc-internal-manuals/self-assessment-manual/sam121490',
    'salf': G + 'hmrc-internal-manuals/self-assessment-legal-framework/salf303',
    'cest': G + 'government/publications/check-employment-status-for-tax-cest-2019-enhancement/check-employment-status-for-tax-cest-usage-data',
}


class VisibleText(HTMLParser):
    def __init__(self):
        super().__init__()
        self.values = []

    def handle_data(self, value):
        self.values.append(value)


def compact(text):
    return ' '.join(text.split())


def fetch(key):
    address = SOURCES[key]
    raw = subprocess.check_output(['curl', '--fail', '--silent', '--show-error', '--location',
                                   '--max-time', '45', '--retry', '2', address])
    digest = sha256(raw).hexdigest()
    details = {}
    if key == 'effects':
        rows = ET.fromstring(raw).findall('.//{*}Effect')
        effects = [dict(source=r.get('AffectingURI'), target=r.get('AffectedProvisions'),
                        authority=r.get('AffectingProvisions'), applied=r.get('Applied')) for r in rows]
        details['effects'] = effects
        content = str(effects)
    elif address.endswith('.xml'):
        root = ET.fromstring(raw)
        body = root.find('.//{*}Body')
        if body is None:
            raise ValueError('No legislation body at ' + address)
        content = compact(' '.join(body.itertext()))
    else:
        text = raw.decode('utf8')
        if address.startswith(G):
            item = json.loads(raw)
            text = item['details']['body']
            details.update({k:item.get(k) for k in ['first_published_at', 'public_updated_at']})
        parser = VisibleText()
        parser.feed(text)
        content = compact(' '.join(parser.values))
    return key, {'url':address, 'bytes_sha256':digest, **details},content


def check():
    with ThreadPoolExecutor(max_workers=3) as workers:
        items = list(workers.map(fetch, SOURCES))
    documents = {key:content for key, _, content in items}
    receipts = {key:receipt for key, receipt, _ in items}
    probes = {
        'rule': ['other than a claim form within the United Kingdom , served'],
        'amendment':['after “claim form, served” insert “within the United Kingdom”'],
        'court_rules':['other than a claim form, served within the United Kingdom'],
        'gate':['is not less than such amount','is not less than such proportion'],
        'original':['£500','one to four'],
        'money_change':['for “£500” substitute “£1,000”'],
        'fraction_change':['for the word “four” there shall be substituted the word “five”'],
        'sam':['80 per cent or more'],
        'salf':['more than 80%'],
        'cest':['558,346 333,431 233,631 1,125,408','392,706 176,452 142,922 712,080'],
    }
    for key, needles in probes.items():
        receipts[key]['matches'] = {needle:needle in documents[key] for needle in needles}
    failures = [key for key, info in receipts.items() if False in info.get('matches', {}).values()]
    # A duplicate effect row is a source observation, not a general rule of law.
    effect_rows = receipts['effects']['effects']
    unique = {(r['source'], r['authority'], r['target']) for r in effect_rows}
    snapshot = dict(scope='Selected publication observations; live source bytes may change.',
                    receipts=receipts, effect_rows=len(effect_rows),
                    distinct_amendment_target_triples=len(unique), unmatched=failures)
    print(json.dumps(snapshot, ensure_ascii=False, indent=2))
    return bool(failures)


if __name__ == '__main__':
    sys.exit(check())
