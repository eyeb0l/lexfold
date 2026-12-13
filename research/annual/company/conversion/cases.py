"""Test five event dates against twelve possible readings of a conversion window."""
from __future__ import annotations

import argparse
from collections import Counter
from dataclasses import dataclass, asdict
from datetime import date, timedelta
from itertools import combinations, combinations_with_replacement, product
from pathlib import Path

from documents import check, digest, serial, FILE as DOCUMENTS

HERE = Path(__file__).resolve().parent
FILE = HERE/"cases.json"
DAY = timedelta(days=1)
OPEN = date(2024,10,30)
CHANGE = date(2025,3,20)
CLAIM = date(2025,4,1)


def after_months(start, n):
    """Boundary before the same day n months on, only where that day exists."""
    check(n>0,"Expect a positive number of months")
    y,m=divmod(start.month-1+n,12)
    return date(start.year+y,m+1,start.day)


EDGE = after_months(OPEN,6)
LAST = EDGE - DAY
ORIGINAL = ("ordinary_application","ordinary_grant")
LATER = ("application","enquiry","decision")
CUTOFF = (LAST,EDGE)
RULES = tuple(product(ORIGINAL,LATER,CUTOFF))
CONSTRAINTS = {"any":(False,False),"later_decision":(False,True),
               "later_application":(True,False),"distinct":(True,True)}


@dataclass(frozen=True,order=True)
class Chronology:
    ordinary_application: date
    ordinary_grant: date
    enquiry: date
    application: date
    decision: date

    def __post_init__(self):
        check(OPEN<=self.enquiry and self.ordinary_application<=self.ordinary_grant<=self.enquiry
              <=self.application<=self.decision,"The events cannot occur in that order")

    def pattern(self):
        prior = sum(getattr(self,k)>=OPEN for k in ORIGINAL)
        def band(d):
            return 0 if d<EDGE else 1 if d==EDGE else 2
        return str(prior)+"".join(str(band(d)) for d in (self.enquiry,self.application,self.decision))

    def signature(self):
        return tuple(getattr(self,early)<OPEN and getattr(self,later)<=end for early,later,end in RULES)

    def admissible(self,left,right):
        return (not left or self.enquiry<self.application) and (not right or self.application<self.decision)

    def dates(self):
        return {k:d.isoformat() for k,d in asdict(self).items()}


def representative(code):
    """Produce scenarios on weekdays where the two ordinary dates can be distinct."""
    first,*triple = map(int,code)
    check(first in range(3) and len(triple)==3 and all(x in range(3) for x in triple),
          "Unknown event category")
    early = [date(2025,2,3),date(2025,3,3),date(2025,4,22)]
    late = [date(2025,5,1),date(2025,5,6),date(2025,6,16)]
    a = date(2024,9,4) if first<2 else date(2024,10,30)
    g = date(2024,10,16) if first==0 else date(2024,11,22)
    c = Chronology(a,g,*([early[i],EDGE,late[i]][v] for i,v in enumerate(triple)))
    check(c.pattern()==code and all(t.isoweekday()<=5 for t in asdict(c).values()),"Representative")
    return c


def theoretical(left,right):
    masks = {}
    # Up to three ordered events, including a day with no room for two distinct dates.
    for first in range(3):
        for q,a,d in combinations_with_replacement(range(3),3):
            if (left and q==a==1) or (right and a==d==1):
                continue
            name="".join(map(str,[first,q,a,d]))
            # Independent ordinal comparison. The first digit is the number of
            # ordinary dates too late. Last cut-off has code 0, alternative code 1.
            results = tuple(first <= old and which <= last
                            for old in (1,0) for which in (a,q,d) for last in (0,1))
            case=representative(name)
            check(case.admissible(left,right) and case.signature()==results,"Dated realisation "+name)
            masks[name]=results
    return masks


def date_sample():
    """Finite, redundant cross-check of the continuous date bands."""
    days = (OPEN-3*DAY,OPEN-DAY,OPEN,OPEN+DAY,OPEN+2*DAY,OPEN+3*DAY,LAST-2*DAY,
            LAST-DAY,LAST,EDGE,EDGE+DAY,EDGE+2*DAY,EDGE+3*DAY)
    return [Chronology(*v) for v in combinations_with_replacement(days,5) if OPEN<=v[2]]


def different(cases):
    return len(set(zip(*cases)))==len(RULES)


def tests(masks):
    # Each bit is one pair of alternative tests. A set separates them all
    # if the union has a bit for every pair.
    useful={k:p for k,p in masks.items() if len(set(p))>1}
    check(len(set(useful.values()))==len(useful),"Unexpected duplicate signature")
    comparisons=list(combinations(range(len(RULES)),2))
    all_bits=(1<<len(comparisons))-1
    contrasts={k:sum(1<<j for j,(a,b) in enumerate(comparisons) if p[a]!=p[b])
               for k,p in useful.items()}
    indispensable={}
    for key in useful:
        witnesses=[(i+1,j+1) for i,j in comparisons if all(
                    (r[i]!=r[j])==(w==key) for w,r in useful.items())]
        if witnesses:
            indispensable[key]=witnesses
    by_size=Counter()
    best,solutions=len(useful)+1,[]
    for count in range(len(useful)+1):
        for choices in combinations(contrasts,count):
            covered=0
            for k in choices:
                covered|=contrasts[k]
            if covered==all_bits:
                by_size[count]+=1
                if count<=best:
                    best=count
                    solutions.append(list(choices))
    check(solutions and all(different([useful[x] for x in s]) for s in solutions),"Witness")
    return dict(size=len(useful), panels_tested=2**len(useful), smallest=best, examples=solutions,
                separating_by_size={str(k):v for k,v in by_size.items()}, indispensable=indispensable)


def batteries():
    sample=date_sample()
    counts={}
    cases={}
    for name,(left,right) in CONSTRAINTS.items():
        seen=0
        witnessed={}
        for c in sample:
            if c.admissible(left,right):
                seen+=1
                group=c.pattern()
                outcome=c.signature()
                check(witnessed.setdefault(group,outcome)==outcome,"Non-constant date group")
        masks=theoretical(left,right)
        check(witnessed==masks,"Sample violates alternative model")
        counts[name]=dict(distinct_enquiry=left,distinct_decision=right,sampled=seen,classes=len(masks),
                          **tests(masks))
        if name=="any":
            for k,value in masks.items():
                cases[k] = dict(events=representative(k).dates(),passes=list(value))
    return dict(sampled=len(sample),cases=cases,regimes=counts,
                rules=[dict(id=i,ordinary=x,later=y,last=z.isoformat())
                       for i,(x,y,z) in enumerate(RULES,1)])


def conversion(*,ordinary_application, low_application, decision, active=True):
    """The overlap question only. Assume an ordinary, extant certificate or none."""
    check(ordinary_application<=decision and low_application<=decision,"Application after decision")
    if low_application<OPEN:
        return "before-opening"
    if not active:
        return "no-overlap"
    if ordinary_application>=OPEN:
        return "ordinary-too-late"
    if low_application>LAST:
        return "window-closed"
    return "overlap-permitted"


def effect(outcome,granted,day,end):
    """Account completed before the day of a grant relying on the exception."""
    if outcome!="overlap-permitted" or not granted:
        return "no-change-by-section-15-7"
    if end==day:
        return "order-needed"
    return "saved" if end<day else "not-saved"


def calendar():
    check(EDGE==date(2025,4,30) and (EDGE-OPEN).days==182, "Six months from the appointed day")
    check(CHANGE<CLAIM,"Claim and omission order")
    lo=OPEN-DAY
    dates=[]
    for t in range((EDGE-lo).days+2):
        x=lo+t*DAY
        within=conversion(ordinary_application=lo, low_application=x, decision=date(2025,6,16))
        # Second calculation compares a month number and a day, never adding days.
        months=12*(x.year-OPEN.year)+x.month-OPEN.month
        timely=OPEN<=x and (months,x.day)<(6,OPEN.day)
        check(timely==(within=="overlap-permitted"),"Window end")
        dates.append(dict(day=x.isoformat(),legal=timely,
                          same_event_reading=OPEN<=x<date(2025,5,1),
                          enhanced_claim_allowed_by_date=x>=CLAIM, claim_under_earlier_text=x<CHANGE))
    return dict(opened=OPEN.isoformat(),last=LAST.isoformat(),elapsed_days=(EDGE-OPEN).days,
                dates=dates, gap=(CLAIM-CHANGE).days,
                first_reliance=CLAIM.isoformat(),omitted_for_claims=CHANGE.isoformat())


def illustrations():
    cases=[
        ("last","2024-10-29","2025-04-29","2025-06-16",True,True),
        ("next","2024-10-29","2025-04-30","2025-06-16",True,False),
        ("ordinary","2024-10-30","2025-04-29","2025-06-16",True,False),
        ("opening","2024-09-04","2024-10-30","2024-12-09",True,True),
        ("early","2024-09-04","2024-10-29","2024-12-09",True,False),
        ("expired","2024-09-04","2025-04-30","2025-06-16",False,True),
        ("declined","2024-10-29","2025-04-29","2025-06-16",True,False),
    ]
    output={}
    for key,o,a,g,active,granted in cases:
        grant=date.fromisoformat(g)
        answer=conversion(ordinary_application=date.fromisoformat(o),low_application=date.fromisoformat(a),
                          decision=grant,active=active)
        check(not granted or answer in ("overlap-permitted","no-overlap"),"Contradictory grant")
        output[key]=dict(ordinary_application=o,low_application=a,decision=g,existing_at_decision=active,
                         outcome=answer,granted=granted,
                         previous={last:effect(answer,granted,grant,date.fromisoformat(last))
                                   for last in ("2024-11-30","2025-05-31","2025-06-16","2025-06-30")})
    return output


def adaptive(experiment):
    """A constructive upper bound, with a separate binary leaf-count lower bound."""
    codes,=experiment["regimes"]["distinct"]["examples"]
    ordering=["1000","0012","0001","0002","0022","0122"]
    check(set(ordering)==set(codes),"Review illustrations")
    steps={}
    seen={}
    def visit(remaining,path):
        if len(remaining)==1:
            check(remaining[0] not in seen,"Repeated leaf")
            seen[remaining[0]]=path
            steps[path]=dict(rule=remaining[0], candidates=list(remaining))
            return
        options=[]
        for key in ordering:
            outcome=experiment["cases"][key]["passes"]
            branches=[[n for n in remaining if outcome[n-1]==v] for v in (False,True)]
            options.append((max(map(len,branches)),key,branches))
        size,choice,branches=min(options,key=lambda item:item[0])
        check(size<len(remaining),"No separating question")
        steps[path]=dict(example=choice,candidates=list(remaining))
        for branch,group in zip("NY",branches,strict=True):
            visit(group,path+branch)
    visit(tuple(range(1,len(RULES)+1)),"")
    depth=max(map(len,steps))
    check(len(seen)==len(RULES) and 2**(depth-1)<len(seen)<=2**depth,
          "Question tree is incomplete or lacks a matching lower bound")
    histories={}
    for i,path in seen.items():
        allowed=[]
        for key in codes:
            allowed.append("Y" if experiment["cases"][key]["passes"][i-1] else "N")
        for j,reply in enumerate(path):
            check(allowed[codes.index(steps[path[:j]]["example"])]==reply,"Answer sequence")
        histories[str(i)]="".join(allowed)
    return dict(depth=depth,steps=steps,paths={str(i):s for i,s in seen.items()},fixed=histories,
                order=codes,logical_patterns=2**len(codes),reachable_patterns=len(set(histories.values())))


def report():
    experiment=batteries()
    return dict(documents=digest(DOCUMENTS.read_bytes()),calendar=calendar(),
                examples=illustrations(),experiment=experiment,adaptive=adaptive(experiment))


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--record",action="store_true")
    args=parser.parse_args()
    r=report()
    payload=serial(r)
    if args.record:
        FILE.write_bytes(payload)
    check(payload==FILE.read_bytes(), "Unexpected change in the experiment")
    print("Window and thresholds verified. Minimum panel sizes:",
          *(v["smallest"] for v in r["experiment"]["regimes"].values()))
