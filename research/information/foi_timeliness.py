"""Reproduce the two-stratum FOI composition analysis with the Python standard library.

Use --refresh to regenerate the two-quarter extract from the release accompanying
the December 2024 bulletin. Without arguments the analysis runs fully offline.
"""
import argparse
import csv
from decimal import Decimal
from hashlib import sha256
from io import StringIO
import json
from pathlib import Path
import subprocess

HERE = Path(__file__).resolve().parent
EXTRACT = HERE / 'evidence' / 'foi-timeliness.csv'
SOURCE = 'https://assets.publishing.service.gov.uk/media/67570940f96f5424a4b877d2/foi-statistics-q3-2024-published-data.csv'
QUARTERS = ('Q3 2023', 'Q3 2024')
FIELDS = ['Quarter', 'Government body', 'Total requests received',
          'Total requests received (excluding on-hold and lapsed)', '20-day deadline met',
          'Permitted extension to 20-day deadline', 'Late response (i.e. 20-day deadline missed)']
SHORT_FIELDS = ['quarter', 'body', 'received', 'eligible', 'met', 'extension', 'late']


def refresh():
    raw = subprocess.check_output(['curl', '-fsSL', '--retry', '2', SOURCE])
    reader = csv.DictReader(StringIO(raw.decode('utf-8-sig')))
    with EXTRACT.open('w', newline='') as out:
        writer = csv.writer(out, lineterminator='\n')
        writer.writerow(SHORT_FIELDS)
        for row in reader:
            if row['Quarter'] in QUARTERS:
                values = [row[k] for k in FIELDS]
                counts = [Decimal(v) for v in values[2:]]
                if any(x != int(x) or x < 0 for x in counts):
                    raise ValueError('Unexpected counts for '+row['Government body'])
                writer.writerow([*values[:2], *map(int, counts)])
    print('Upstream CSV SHA-256:', sha256(raw).hexdigest())


def analyse():
    grouped = {}
    with EXTRACT.open() as file:
        rows = list(csv.DictReader(file))
    if len({(r['quarter'], r['body']) for r in rows}) != len(rows):
        raise ValueError('Duplicate body-quarter')
    for quarter in QUARTERS:
        entries = [r for r in rows if r['quarter'] == quarter]
        split = {}
        for label in ('National Archives', 'Other monitored bodies'):
            sample = [r for r in entries if (r['body'] == 'National Archives') == (label == 'National Archives')]
            if not sample:
                raise ValueError('Missing stratum')
            sums = {field:sum(int(r[field]) for r in sample) for field in SHORT_FIELDS[2:]}
            for row in sample:
                if int(row['eligible']) != sum(int(row[k]) for k in ('met','extension','late')):
                    raise ValueError('Inconsistent denominator for '+row['body'])
            sums['in_time'] = sums['met'] + sums['extension']
            sums['rate'] = sums['in_time'] / sums['eligible']
            split[label] = sums
        total = sum(s['eligible'] for s in split.values())
        for s in split.values():
            s['weight'] = s['eligible'] / total
        grouped[quarter] = split
    old, new = (grouped[q] for q in QUARTERS)
    def weighted(rate_year, share_year):
        return sum(s['rate'] * share_year[key]['weight'] for key,s in rate_year.items())
    r0, r1 = weighted(old, old), weighted(new, new)
    # Two exact decompositions differ in the treatment of their interaction.
    # The symmetric estimate averages the order of substitution.
    mix_old = weighted(old, new) - r0
    mix_new = r1 - weighted(new, old)
    mix = (mix_old + mix_new)/2
    change = r1-r0
    return {'source':SOURCE,'denominator':'requests excluding on-hold and lapsed',
            'strata':grouped,'results_percentage_points':{
                'change':100*change, 'composition_at_2023_rates':100*mix_old,
                'composition_at_2024_rates':100*mix_new,'symmetric_composition':100*mix,
                'symmetric_within_strata':100*(change-mix)},
            'total_percent':{QUARTERS[0]:100*r0, QUARTERS[1]:100*r1}}


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--refresh', action='store_true')
    args = parser.parse_args()
    if args.refresh:
        refresh()
    print(json.dumps(analyse(),indent=2))
