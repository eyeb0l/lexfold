# Who stopped the notifications?

A support organisation asks for updates about a prisoner’s release. The person entitled to those updates agrees. Later, one of them changes their mind. A record saying only *consent withdrawn* leaves out who acted. That determines who must be told in writing.

At **1 December 2026**, these changes to Scotland’s Victim Notification Scheme were **prospective**. All ten links examined in [schedule 3 paragraph 2 of the Victims, Witnesses, and Justice Reform (Scotland) Act 2025](https://www.legislation.gov.uk/asp/2025/12/schedule/3/paragraph/2/enacted) lead to the correct provision.

## One request, two ways to end it

Take [section 16ZA of the Criminal Justice (Scotland) Act 2003](https://www.legislation.gov.uk/asp/2003/7/section/16ZA/2026-12-01) with the [changes in paragraph 2(2)](https://www.legislation.gov.uk/asp/2025/12/pdfs/asp_20250012_en.pdf#page=113). **P** is the person entitled to information under section 16. P could, for example, be an adult acting for a child victim. A **supporter** must provide relevant support services and be of a [prescribed description](https://www.legislation.gov.uk/ssi/2024/169/regulation/4/made).

Suppose the supporter asks for information under (1)(b). The Act calls this request an *intimation*. Ministers must be satisfied that P consents. Assume P will keep receiving the information personally.

| Who acts? | What changes? | Whom must the Scottish Ministers tell in writing? |
| --- | --- | --- |
| The supporter | It withdraws its own request under (3B). | On the better reading of (3E)(a), tell P of the withdrawal and tell the supporter it will no longer receive the information. |
| P | P withdraws consent to that request under (3C)(a)(ii). | Under (3E)(b), tell anyone who will cease to receive the information. In this example that is the supporter. |

If **P alone made the request** under (1)(a), P can withdraw it under (3C)(a)(i). There is no supporter request for (3B) to undo. That provision cannot answer what happens if the organisation still provides support but objects to receiving information.

## Why the wording probably works

The notice rule covers two cases together. An individual nominated by P in place of a supporter can withdraw their own consent under (3A)(a). The same sentence says a supporter “withdraws consent” under (3B). The only thing the supporter can withdraw there is its request. Making that request already expressed a willingness to receive information.

Reading *consent* in that ordinary sense makes the rule work. Redirecting the link to (3C) would change the actor. The [Explanatory Notes, paragraphs 110–117](https://www.legislation.gov.uk/asp/2025/12/notes/division/3/3?view=plain), make the same shift in vocabulary between paragraphs 115 and 116.

Where P is a child, Ministers must ask before P turns 18 how P wants to receive information afterwards. Under (3F)(b) the last arrangement carries on beyond that birthday. On this reading a later withdrawal by the supporter ends it under (i). P’s own action falls under (ii). Paragraph 117 of the Notes discusses a fresh intimation without explaining both ways the arrangement can end.

A system looking for separate consent **by the supporter** could miss the notice and leave the arrangement marked as continuing. Even that narrow reading would leave the withdrawal power intact and supply no authority to keep sending information. A notice to P in the first example might say “Your support organisation has cancelled its request and no longer agrees to receive updates. You will keep receiving yours.” This is an illustration. We have no evidence of a missed notice.

A [separate question about release on licence](notice.md) concerns unlinked words in section 17ZA(3E)(b).

## History and commencement

The distinction between a supporter initiating a request and the victim consenting to it was explicit in the [Criminal Justice Committee, 17 May 2023, columns 61–62](https://www.parliament.scot/api/sitecore/CustomMedia/OfficialReport?meetingId=15313#page=35). [Section 14 of the 2023 Act](https://www.legislation.gov.uk/asp/2023/4/section/14/enacted) introduced the supporter provisions on [26 May 2024](https://www.legislation.gov.uk/ssi/2024/145/regulation/2/made).

The 2025 Act provides for individual nominees. See [Siobhian Brown on amendments 69 and 95, 16 September 2025, column 55](https://www.parliament.scot/api/sitecore/CustomMedia/OfficialReport?meetingId=16573#page=32). The wording about consent and intimation already appears in [Stage 3 amendment 95](https://www.parliament.scot/-/media/files/legislation/bills/s6-bills/victims-witnesses-and-justice-reform-scotland-bill/stage-3/spbill26amls062025.pdf#page=56) and the [Bill as passed, schedule 2A](https://www.parliament.scot/-/media/files/legislation/bills/s6-bills/victims-witnesses-and-justice-reform-scotland-bill/stage-3/spbill26bs062025.pdf#page=112).

[Section 116(2)](https://www.legislation.gov.uk/asp/2025/12/section/116/enacted) requires an appointed day. We found none for [section 39](https://www.legislation.gov.uk/asp/2025/12/section/39/2026-12-01) or [schedule 3 part 2 paragraph 2](https://www.legislation.gov.uk/asp/2025/12/schedule/3/paragraph/2/2026-12-01) by the cut-off. Both were marked prospective. The dated paragraph matches the enacted words after removing whitespace. The earlier instruments were [SSI 2025/393](https://www.legislation.gov.uk/ssi/2025/393/regulation/2/made), [its amendment](https://www.legislation.gov.uk/ssi/2026/66/regulation/2/made) and [SSI 2026/120](https://www.legislation.gov.uk/ssi/2026/120/schedule/made). [SSI 2026/334](https://www.legislation.gov.uk/ssi/2026/334/schedule/made) brought parts of **paragraph 1** into force on 1 December, some only for limited purposes. The date on the schedule as a whole would mislead here.

## Repeating the check

Two AI readings flagged four references in sections 16ZA and 17ZA. A targeted search in this paragraph added six in sections 16D, 17BA and 17DA. The [pins](pins.json) give the enacted XML identifiers, annual link indices and original reading codes where applicable. Each set of PDF pages gives the supporter’s power, notice and continuation in that order, counting the cover.

From the repository root, the first command checks the archived XML. The second tests four deliberate changes in memory, including redirecting one reference to an identically worded provision. The last adds the printed text check with pypdf 6.16.1. All run offline.

```sh
python3 -B -S research/annual/blocks/supporters/verify.py
python3 -B -S research/annual/blocks/supporters/test_supporters.py
python3 -B research/annual/blocks/supporters/verify.py --pdf
```

The linked debates, Stage 3 list, explanatory material, 2024 instruments and guidance were read separately. The checks establish neither drafting intent nor legal effect. Sources reviewed 13 December 2026.

To repeat the [dated XML requests](evidence/manifest.json), call [capture.py](../../../changes/notices/capture.py) with this study’s paths and a fresh directory. This step uses the network and preserves the archived responses.

```sh
PYTHONPATH=research/changes/notices python3 -B -S - <<'PY'
import json
from pathlib import Path
from tempfile import mkdtemp
from capture import acquire

destination = Path(mkdtemp(prefix="supporters-"))
print(destination)
manifest = Path("research/annual/blocks/supporters/evidence/manifest.json")
acquire(destination, list(json.loads(manifest.read_bytes())))
PY
```

Contains public sector information licensed under the [Open Government Licence v3.0](https://www.nationalarchives.gov.uk/doc/open-government-licence/version/3/) and material under the [Scottish Parliament Copyright Licence](https://www.parliament.scot/about/copyright).
