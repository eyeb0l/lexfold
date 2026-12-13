# Right to manage in England — three numerical questions

`eligibility.counts(flats, qualifying, members)` takes counts **on the date the
claim notice is given**. Write them as `(F, Q, M)`. Each of the `Q` qualifying
tenants has a separate long lease of one flat. The freeholder retains the
others without qualifying tenants. `M` counts those qualifying tenants who
actually belong to the right to manage (RTM) company. Assume one self-contained,
wholly residential building, no Schedule 6 exclusion and all other requirements
met. Qualification is supplied. Joint, multiple and competing holdings fall
outside this model ([ss 75, 112(4)–(5)](https://www.legislation.gov.uk/ukpga/2002/15/part/2/chapter/1/enacted)).

| Result | Commonhold and Leasehold Reform Act 2002 | Independent test |
| --- | --- | --- |
| `premises` | [s 72(1)(b)–(c)](https://www.legislation.gov.uk/ukpga/2002/15/section/72/enacted) | At least two qualifying flats and at least two thirds of all flats. |
| `membership` | [s 79(1), (3)–(5)](https://www.legislation.gov.uk/ukpga/2002/15/section/79/enacted) | If there are exactly two qualifying tenants, both must be members. Otherwise the minimum is half of **all** flats, rounded up. |
| `enough` | [s 81(2)](https://www.legislation.gov.uk/ukpga/2002/15/section/81/enacted) | More than one qualifying member and at least half of all flats. |

Each comparison stands alone, even when the premises fail. Zero flats is an
arithmetic extension. At `(0, 0, 0)`, half of zero is zero, so only
`membership` passes. Plain Python integers must satisfy `0 ≤ M ≤ Q ≤ F`.
Invalid ranges raise `ValueError` and other types, including booleans, raise
`TypeError`.

## Where the counts differ

The [Explanatory Notes, paras 137 and 142–143](https://www.legislation.gov.uk/ukpga/2002/15/pdfs/ukpgaen_20020015_en.pdf#page=38)
explain s 81 by reference to s 79. That works whenever `premises` passes here.
If `Q = 2`, s 72 permits only two or three flats and both tests require two
members. If `Q ≥ 3`, half of all flats already requires at least two members.

Across the full domain, only the following triples pass `membership` and fail
`enough`. The reverse never occurs.

* With fewer than two qualifying tenants, meeting half requires `(0, 0, 0)`,
  `(1, 1, 1)` or `(2, 1, 1)`.
* With exactly two, both can join yet fall short of half at `(F, 2, 2)` for
  every `F ≥ 5`. At `(4, 2, 2)` both tests pass while the premises still fail.

## Practical limits

* [GOV.UK’s landlord guide](https://www.gov.uk/right-to-manage-a-guide-for-landlords/qualifying)
  gives a half-flats minimum. Used alone, it would admit `(2, 2, 1)` despite
  s 79(4). [LEASE](https://www.lease-advice.org/building-management/right-to-manage/about-the-right-to-manage/)
  singles out two **flats**. The Act singles out two **qualifying tenants**.
  The shorthand works here once s 72 passes, since three flats already need two
  members. In six flats with four qualifying tenants, two members are half the
  qualifying tenants but the statutory minimum is three.
* [Section 80(2)–(4)](https://www.legislation.gov.uk/ukpga/2002/15/section/80/enacted)
  and the [English claim form as made, Sch 2, paras 2–4](https://www.legislation.gov.uk/uksi/2010/825/pdfs/uksi_20100825_en.pdf#page=7)
  distinguish the grounds for the premises from the list of qualifying members.
  Section 81(2) addresses a **named member who did not qualify**. The count
  alone cannot establish that fact, cure a shortfall or determine validity.
  In particular, the [English model articles, arts 26–27](https://www.legislation.gov.uk/uksi/2009/2767/pdfs/uksi_20092767_en.pdf#page=10)
  restrict admission and provide for immediate cessation on loss of eligibility.
  A stale name alone cannot establish continuing membership.

## Source check and reproduction

The [Act as enacted](https://www.legislation.gov.uk/ukpga/2002/15/enacted/data.xht?view=snippet&wrap=true)
and the four supplied Chapter 1 XML versions agree on all three count rules.
The section texts match across [23 March 2020](https://www.legislation.gov.uk/ukpga/2002/15/part/2/chapter/1/2020-03-23/data.xml),
[21 January 2022](https://www.legislation.gov.uk/ukpga/2002/15/part/2/chapter/1/2022-01-21/data.xml),
[1 January 2025](https://www.legislation.gov.uk/ukpga/2002/15/part/2/chapter/1/2025-01-01/data.xml)
and [1 December 2026](https://www.legislation.gov.uk/ukpga/2002/15/part/2/chapter/1/2026-12-01/data.xml).
This comparison covers those snapshots only.

Run `python3 -B -m unittest -v test_eligibility` here with Python 3.11 or later.
The tests check the decompressed XML against the [manifest](../evidence/manifest.json),
verify document identifiers and compare section texts. They cover all 47,905
triples through 64 flats, large integers and invalid inputs. The general argument
above has no size limit.
