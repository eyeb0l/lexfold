"""Publication figures built from the empirical studies' machine-readable results."""

import html, json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def chart(chapter):
    if chapter == "followup":
        return timeliness_changes()
    if chapter == "outcomes":
        data = json.loads((ROOT / "research/empirical/findings.json").read_text())[
            "groups"
        ]
        rows = [
            (
                f"{role} route · {kind.lower()}",
                100 * data[role][kind]["undetermined"] / data[role][kind]["completed"],
            )
            for role in ["Worker", "Hirer"]
            for kind in ["Direct", "Intermediary"]
        ]
        title = "Undetermined employment-status checks"
        scale = 100
        note = "Share of completed uses by recorded route, November 2019 to August 2021. Scale 0–100%. The table gives the counts."
    elif chapter == "timeliness":
        data = json.loads(
            (ROOT / "research/information/evidence/foi-decomposition.json").read_text()
        )
        rows = [
            (f"{group} · {period}", 100 * data["strata"][period][group]["rate"])
            for group in ["National Archives", "Other monitored bodies"]
            for period in ["Q3 2023", "Q3 2024"]
        ]
        title = "Requests recorded as in time"
        scale = 100
        note = "Share of eligible requests, including permitted extensions. Scale 0–100%. See the counts and definition below."
    else:
        return ""
    bars = "".join(
        f'<div class="plotrow {"alt" if n % 2 else ""}"><span>{html.escape(label)} <strong>{value:.2f}%</strong></span><span aria-hidden="true" class="track"><span class="fill" style="width:{value / scale * 100:.4f}%"></span></span></div>'
        for n, (label, value) in enumerate(rows)
    )
    return f'<figure class="pairchart"><h2>{title}</h2>{bars}<figcaption>{note}</figcaption></figure>'


def timeliness_changes():
    """Two aligned scales preserve direction and the small changes either side of zero."""
    rows = json.loads((ROOT/"research/longitudinal/results.json").read_text())["comparisons"]
    out = []
    for data in rows:
        a, b = (data[group]["change_pp"] for group in ("all","others"))
        if not -10 <= min(a,b) <= max(a,b) <= 20:
            raise ValueError("Check scale for the FOI comparison")
        # Positions are relative to the same −10…+20 axis. Both labels are
        # printed, so interpreting the sign never depends on a colour key.
        t, u = (100 * (value + 10) / 30 for value in (a,b))
        out.append(
            f'<tr class="{"nearby" if abs(a-b)<3 else "apart"}"><th scope="row">{html.escape(data["end"])}</th>'
            f'<td class="plot" aria-hidden="true"><div>'
            f'<i style="left:{min(t,u):.5f}%;width:{abs(t-u):.5f}%"></i>'
            f'<b style="left:{t:.5f}%"></b><span style="left:{u:.5f}%"></span></div></td>'
            f'<td>{a:+.2f}</td><td>{b:+.2f}</td></tr>'.replace(">-",">−")
        )
    return f'''<figure class="delta-plot">
    <table>
      <caption>How the rate changed in a year<span>Percentage points since the same quarter a year earlier</span></caption>
      <thead><tr>
        <th scope="col">Quarter</th>
        <td class="plot" aria-hidden="true"><div>−10<span>0</span><span>+20</span></div></td>
        <th scope="col"><i aria-hidden="true"></i>All 39</th>
        <th scope="col"><i aria-hidden="true"></i>Other 38</th>
      </tr></thead>
      <tbody>{"".join(out)}</tbody>
    </table>
    <figcaption>The second series leaves out The National Archives. In six of the eight quarters the two measures moved in opposite directions. <a href="downloads/foi-panel.csv" download>Download the body-by-body counts</a>.</figcaption>
    </figure>'''
