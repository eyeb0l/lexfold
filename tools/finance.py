"""Read the worked histories. Publish the arithmetic even when scripting is off."""
from __future__ import annotations

from itertools import product
from library import RESEARCH, read

STUDY = RESEARCH / "annual/company"
SWITCH = STUDY / "switch"
HISTORIES = {
    "company-b": ("Company B", "HMRC gives the costs and the revised first two steps. Its example leaves the earlier UK amount open."),
    "reversal": ("A change of direction", "The earlier UK figure is lower than the European one. Which side of the fresh start does each result fall on?"),
    "common-input": ("The same old costs", "The UK and European figures agree. The earlier period has room under the cap. The later period uses some of it."),
    "hidden": ("Two periods above the cap", "Both periods reach their own ceilings. Here the result alone cannot tell you which calculation was used."),
    "larger-uk": ("Greater UK use", "A sensitivity test. Let UK use exceed the amount supplied from the UK or EEA. The revision reduces the base."),
    "negative": ("A negative difference", "Under the earlier rule the subtraction exceeds the total. The arithmetic alone cannot tell us how to treat the sign."),
}


def histories():
    study=read(SWITCH/"results.json")
    rows=read(SWITCH/"model/cases.json")
    cases={r["id"]:r for r in rows["cases"]}
    if rows["unit"]!="GBP" or cases.keys()!=HISTORIES.keys() or len(rows["cases"])!=len(cases):
        raise ValueError("Check the studio histories")
    out=[]
    for name,(title,note) in HISTORIES.items():
        r=cases[name]
        world=r["old_world"]+r["new_world"]
        cap=world*4//5
        fresh=min(r["new_uk"],r["new_world"]*4//5)
        e=min(r["old_europe"],r["old_world"]*4//5)
        if e!=r["old_e"] or fresh!=r["current_only"] or fresh-e!=r["step4_only"]:
            raise ValueError("Check the separate caps in "+name)
        versions=[]
        for measure,rule in [("old_uk","original"),("old_europe","revised")]:
            result=r[rule]
            if r[measure] is None:
                if result is not None or name!="company-b":
                    raise ValueError("Unknown spending history")
                versions.append([world,None,None,e,None,None])
                continue
            local=r[measure]+r["new_uk"]
            capped=min(local,cap)
            base=capped-e
            credit=base*34//100 if base>=0 else None
            if result!={"step1_only":capped,"both":base,"difference":base-fresh,"projected":credit}:
                raise ValueError("Check the calculation in "+name)
            versions.append([world,local,capped,e,base,credit])
        if name=="company-b":
            published=study["published"]
            if any(r[k]!=v for k,v in published.items() if k not in ("first","second")) or (
                versions[1][:2]!=[published["first"],published["second"]]):
                raise ValueError("Check the HMRC example")
        # Bar lengths show uncapped geographical expenditure against the
        # relevant global total for each period. The table gives the numbers.
        bars=[]
        for when,key,label in [("Earlier","old","European"),("Current","new","UK")]:
            total=r[key+"_world"]
            share=r["old_europe" if key=="old" else "new_uk"]
            if not 0<=share<=total or total<=0:
                raise ValueError("Check the chart scale")
            bars.append(dict(when=when,label=label,share=share,total=total,pct=round(100*share/total,4)))
        out.append(dict(case=r,title=title,note=note,fresh=fresh,fresh_credit=fresh*34//100,
                        cap=cap,bars=bars,steps=list(zip(*versions,strict=True))))
    return out


def bounds():
    """Tight estimates for supplemented B, with whole £100k endpoints.

    Enumerate witnesses on this grid, separately check the exact closed bounds.
    The general whole-penny derivation is in switch/inputs/model.
    """
    data=read(SWITCH/"inputs/model/cases.json")
    ref,=[r for r in data["cases"] if r["id"]=="more-europe"]
    w,n=data["old_world"],data["new_world"]
    t,e=ref["old_uk"]+ref["new_uk"],ref["old_e"]
    ceiling=(w+n)*4//5
    if data["unit"]!="GBP" or (w,n,t,e)!=(1000000,1000000,1200000,800000) or e!=w*4//5:
        raise ValueError("Revisit the selected field values")
    def step4(s):
        return min(ceiling,s)-e
    out=[]
    for uk,europe,subset in product((False,True),repeat=3):
        r0,r1=(ref["old_europe"],)*2 if europe else (e,w)
        v0,v1=(ref["new_uk"],)*2 if uk else (max(0,t-w),min(n,t))
        low=step4(max(r0+v0,t if subset else 0))
        high=step4(r1+v1)
        witnesses=sorted((step4(r+v),r,t-v,v)
                         for r in range(r0,r1+1,100000) for v in range(v0,v1+1,100000)
                         if not subset or t-v<=r)
        if (witnesses[0][0],witnesses[-1][0])!=(low,high) or not low<=ref["revised"]<=high:
            raise ValueError("Check the worked endpoints")
        out.append(dict(key=f"{int(uk)}{int(europe)}{int(subset)}",uk=uk,europe=europe,subset=subset,
                        low=low,high=high,left=100*low/800000,width=100*(high-low)/800000,
                        witnesses=[witnesses[0]] if low==high else [witnesses[0],witnesses[-1]]))
    return out


FIGURES = {
    "switch": ("tax_switch","when-does-the-difference-disappear",histories),
    "totals": ("tax_totals","when-the-missing-fact-makes-no-difference",bounds),
}
