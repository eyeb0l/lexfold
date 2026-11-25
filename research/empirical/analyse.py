"""Reconstruct HMRC CEST outcome rates from the saved official tables (Python 3)."""
import argparse
import csv
from datetime import datetime
from html.parser import HTMLParser
import json
from pathlib import Path
from hashlib import sha256
import subprocess

ROOT = Path(__file__).resolve().parent
SLUG = '/government/publications/check-employment-status-for-tax-cest-2019-enhancement/check-employment-status-for-tax-cest-usage-data'
URL = 'https://www.gov.uk/api/content' + SLUG
RAW = ROOT / 'hmrc-tables.html'


class TableReader(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.tables = []
        self.table = self.row = self.cell = None

    def handle_starttag(self, tag, attrs):
        if tag == 'table':
            self.table = []
        elif tag == 'tr' and self.table is not None:
            self.row = []
        elif tag in ('th', 'td') and self.row is not None:
            self.cell = []

    def handle_endtag(self, tag):
        if tag in ('th', 'td') and self.cell is not None:
            self.row.append(' '.join(''.join(self.cell).split()))
            self.cell = None
        elif tag == 'tr' and self.row is not None:
            self.table.append(self.row)
            self.row = None
        elif tag == 'table':
            self.tables.append(self.table)
            self.table = None

    def handle_data(self, value):
        if self.cell is not None:
            self.cell.append(value)


def load_tables():
    parser = TableReader()
    parser.feed(RAW.read_text())
    if len(parser.tables) != 7:
        raise ValueError('Expected summary tables 2.4 and 3.1 and monthly tables 4.1–4.4')
    return parser.tables


def parse_months(tables):
    groups = ('All', 'Worker', 'Hirer', 'Agency')
    results = []
    discrepancies = []
    for group, table in zip(groups, tables[3:]):
        # The agency table has only direct-engagement outcomes, unlike the others.
        if table[0][0] != 'Outcome' or table[0][-1] != 'Total':
            raise ValueError(table[0])
        if group == 'Agency':
            assert len(table[0]) == 5 and 'NOT using' in table[0][3]
        else:
            assert len(table[0]) == 8 and 'using an intermediary' in table[0][5] and 'NOT using' in table[0][6]
        for month, *cells in table[1:]:
            month = datetime.strptime(month, '%b-%y').strftime('%Y-%m')
            vals = [int(i.replace(',', '')) for i in cells]
            if sum(vals[:-1]) != vals[-1]:
                discrepancies.append(dict(month=month,user=group,printed_total=vals[-1],cell_sum=sum(vals[:-1])))
            if group == 'Agency':
                counts = [('Direct', vals[:-1])]
            else:
                counts = [('Intermediary', vals[:6:2]), ('Direct', vals[1:6:2])]
            for chain, values in counts:
                results.append(dict(month=month, user=group, engagement=chain,
                                    outside=values[0], inside=values[1], undetermined=values[2], completed=sum(values)))
    return results, discrepancies


def total(rows, **filters):
    rows = [r for r in rows if all(r[k] == v for k,v in filters.items())]
    return {k:sum(r[k] for r in rows) for k in ('outside','inside','undetermined','completed')}


def rate(t):
    return 100 * t['undetermined'] / t['completed']


def compute(rows):
    monthly = sorted({r['month'] for r in rows})
    differences = []
    for m in monthly:
        for chain in ('Direct','Intermediary'):
            allrow=total(rows,month=m,user='All',engagement=chain)
            subgroups=[total(rows,month=m,user=g,engagement=chain) for g in ('Worker','Hirer','Agency')]
            delta = {k:v-sum(r[k] for r in subgroups) for k,v in allrow.items()}
            if any(delta.values()):
                differences.append(dict(month=m,engagement=chain,overall_minus_roles=delta))
    grouped = {g:{c:total(rows,user=g,engagement=c) for c in ('Direct','Intermediary')}
               for g in ('All','Hirer','Worker','Agency')}
    shared = ['Worker','Hirer']
    weights = {g:sum(grouped[g][c]['completed'] for c in ('Direct','Intermediary')) for g in shared}
    common_share = {g: n/sum(weights.values()) for g,n in weights.items()}
    adjusted = {c:sum(common_share[g]*rate(grouped[g][c]) for g in shared) for c in ('Intermediary','Direct')}
    comparable = {c:100*sum(grouped[g][c]['undetermined'] for g in shared)/sum(grouped[g][c]['completed'] for g in shared) for c in ('Intermediary','Direct')}
    # Fix both the month and the recorded user route, keeping a common population.
    joint_n = sum(weights.values())
    adjusted_by_month = {c:0.0 for c in ('Direct','Intermediary')}
    hirer_positive = 0
    for m in monthly:
        for g in shared:
            strata = {c:total(rows,month=m,user=g,engagement=c) for c in adjusted_by_month}
            weight = sum(r['completed'] for r in strata.values())/joint_n
            for c in strata:
                adjusted_by_month[c] += weight*rate(strata[c])
            if g == 'Hirer' and rate(strata['Intermediary']) > rate(strata['Direct']):
                hirer_positive += 1
    return dict(groups=grouped,common_role_month_n=joint_n,
                month_and_role_standardised_percent=adjusted_by_month,
                hirer_months_with_positive_difference=hirer_positive,monthly_role_discrepancies=differences,common_worker_hirer_weights=common_share,standardised_percent=adjusted,
                observed_percent_without_agency=comparable,
                monthly=[dict(month=m,**total(rows,month=m,user='All')) for m in monthly])


def main():
    parser=argparse.ArgumentParser()
    parser.add_argument('--refresh',action='store_true',help='Replace saved source body with current official response')
    refresh=parser.parse_args().refresh
    if refresh:
        raw=json.loads(subprocess.check_output(['curl','-LfsS','--max-time','30',URL]))
        RAW.write_text(raw['details']['body'])
    tables=load_tables()
    rows, discrepancies=parse_months(tables)
    results=compute(rows)
    results['source_html_sha256']=sha256(RAW.read_bytes()).hexdigest()
    results['equal_role_weight_difference_pp']=sum(
        rate(results['groups'][g]['Intermediary'])-rate(results['groups'][g]['Direct']) for g in ('Worker','Hirer')
    )/2
    results['printed_row_discrepancies']=discrepancies
    summary={}
    for chain,table in zip(('Intermediary','Direct'),tables[1:3]):
        counts = [int(v.replace(',','')) for v in table[1][1:]]
        assert sum(counts[:-1]) == counts[-1]
        summary[chain]=dict(zip(('outside','inside','undetermined','completed'),counts))
    roles=tuple(int(v.replace(',','')) for v in tables[0][1][1:])
    assert sum(roles[:-1])==roles[-1]==sum(s['completed'] for s in summary.values())
    results['published_summary']=summary
    results['published_user_totals']=dict(zip(('Worker','Hirer','Agency','All'),roles))
    results['overall_printed_monthly_totals']=sum(int(r[-1].replace(',','')) for r in tables[3][1:])
    with (ROOT/'monthly-outcomes.csv').open('w',newline='') as f:
        out=csv.DictWriter(f,fieldnames=list(rows[0]))
        out.writeheader();out.writerows(rows)
    (ROOT/'findings.json').write_text(json.dumps(results,indent=2)+'\n')
    print(f'Processed {len(results["monthly"])} months, {len(rows)} month/role/engagement rows, {roles[-1]:,} published summary uses.')

if __name__=='__main__':
    main()
