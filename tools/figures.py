"""Publication figures built from the empirical studies' machine-readable results."""

import html, json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def chart(chapter):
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
        title = "Requests handled in time"
        scale = 100
        note = "Share of eligible requests, including permitted extensions. Scale 0–100%. See the counts and definition below."
    else:
        return ""
    bars = "".join(
        f'<div class="plotrow {"alt" if n % 2 else ""}"><span>{html.escape(label)} <strong>{value:.2f}%</strong></span><span aria-hidden="true" class="track"><span class="fill" style="width:{value / scale * 100:.4f}%"></span></span></div>'
        for n, (label, value) in enumerate(rows)
    )
    return f'<figure class="pairchart"><h2>{title}</h2>{bars}<figcaption>{note}</figcaption></figure>'
