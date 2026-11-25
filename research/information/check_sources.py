"""Refresh the focused statutory evidence inventory from National Archives XML."""
from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
from datetime import datetime, timezone
import json
from pathlib import Path
import subprocess
from xml.etree import ElementTree as ET

BASE = "https://www.legislation.gov.uk/"
DATE = "2025-01-01"
SELECTION = {
    'ukpga/2000/36/section/': '1 8 10 12 17 39 40 45 50',
    'uksi/2004/3391/regulation/': '1 2 3 5 7 11 12 13 14 18',
    'ssi/2004/520/regulation/': '2 5 16',
    'ukpga/2018/12/schedule/': '2',
    'ukpga/1974/39/section/': '12 75',
    'eur/2016/679/article/': '5 12 15',
    'ukpga/2015/15/section/': '2 3 19 20 21 22 23 24 31 100',
    'uksi/2015/1630/article/': '3 6',
    'uksi/2013/3134/regulation/': '6 28 29 30 34',
    'ukpga/2006/46/section/': '15 16 382 383 384 477 478 479',
    'ukpga/2000/8/section/': '19 22 39 55A 347',
}
L = '{http://www.legislation.gov.uk/namespaces/legislation}'
ROOT = Path(__file__).resolve().parent
def inspect(path):
    uri = BASE + path
    response = subprocess.check_output(['curl','-fLsS','--retry','3','--max-time','70',uri+'/data.xml'])
    root = ET.fromstring(response)
    slug = path.split('/')[3:-1]
    p = root.find(".//*[@id='"+'-'.join(slug)+"']")
    if p is None:
        # Some statutory instruments use the internal designation "article".
        p = root.find(".//*[@id='"+'-'.join(['article',slug[-1]])+"']")
    if p is None:
        raise ValueError('No target element: '+uri)
    name = lambda tag: tag.rsplit('}', 1)[-1]
    dated_effects = [node for node in p.iter() if any(k.startswith('Restrict') for k in node.attrib)]
    return dict(url=uri,element=p.get('id'),document_uri=root.get('DocumentURI'),
                root_version={k:v for k,v in root.attrib.items() if k.startswith('Restrict')},
                nested_version_markers=len(dated_effects),
                markup_features=sorted({name(n.tag) for n in p.iter()} &
                                       {'Addition','Repeal','Substitution','IncludedDocument','Table','table','Version'}),
                observed_utc=datetime.now(timezone.utc).isoformat(),
                xml_sha256=sha256(response).hexdigest())
if __name__=='__main__':
    paths = [k+n+'/'+DATE for k,nums in SELECTION.items() for n in nums.split()]
    with ThreadPoolExecutor(max_workers=3) as pool:
        results=list(pool.map(inspect,paths))
    out=ROOT/'evidence'/'provisions.json'
    out.write_text(json.dumps(results,indent=2,ensure_ascii=False)+'\n')
