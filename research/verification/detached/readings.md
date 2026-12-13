# Checking the 13 other neighbours

These examples remain in the [158 flags](README.md). The following groups were assigned **after counting**. They cover the entries left after the 111 registered introductions and 34 further single-text entries ending in a dash. The suggested readings come from the enclosing text. They do not resolve commencement, extent or competing applications.

## Five interrupted lists

In each, read the definition before the lettered limbs. The list after the last limb begins with a different expression.

| Statute and location | Earlier expression | First expression after the limb |
| --- | --- | --- |
| [Local Government Act 1972](../../../data/raw/ukpga-1972-70.xml.gz) s 260(6), (b) | normal retiring age | reckonable service |
| [Landlord and Tenant Act 1985](../../../data/raw/ukpga-1985-70.xml.gz) s 38, (c) | new town corporation | protected tenancy |
| [Housing Act 1988](../../../data/raw/ukpga-1988-50.xml.gz) s 114(1), (b) | the Corporation | qualifying tenant |
| [Road Traffic Act 1988](evidence/weight-wide.xml.gz) s 185(1), (c) | motor car | motor cycle |
| [Town and Country Planning Act 1990](../../../data/raw/ukpga-1990-8.xml.gz) s 171(1), (c) | annual value | blight notice |

## Two shared tails

- [Financial Services and Markets Act 2000](../../../data/raw/ukpga-2000-8.xml.gz) s 71C(8) uses “specified” in both (a) and (b). The list after (b) defines it without a `Term` element.
- [Equality Act 2010](../../../data/raw/ukpga-2010-15.xml.gz) Sch 3 para 30C(4)(b) uses “licensed premises” and “age condition” in (i). The list defining them follows (ii).

## Six other P2 entries

- [Equality Act 2010](../../../data/raw/ukpga-2010-15.xml.gz) Sch 3 para 30D(5) has a comma lead-in. The [test](test_detached.py) checks the two territorially qualified insertions in the following list.
- [Local Government in Scotland Act 2003](../../../data/raw/asp-2003-1.xml.gz) s 44(3) uses “pensionable age” in (a) and (b). The list continues the sentence with “having the meaning”.
- Four complete sentences precede glosses. See “dispose” and “acquisition” in [Housing Act 1988](../../../data/raw/ukpga-1988-50.xml.gz) s 5(5A), “APS schemes” in [ITEPA](../../../data/raw/ukpga-2003-1.xml.gz) s 418(3), and “another company” and “redenominate” in [Companies Act 2006](../../../data/raw/ukpga-2006-46.xml.gz) ss 93(6) and 622(1). The full stops alone cannot settle how widely the glosses apply.

## Reconstructing the comparison

The `--list` rows identify the instrument, [physical position](../repeated/README.md), XML identifier, tree and nearest explicit `RestrictExtent`. They add the registered flags, exploratory group and up to 90 characters each from the end of the anchor and start of the marked labels. The digest excludes the header. The nearest extent cannot substitute for checking the list, inline changes and notes.

The verifier compares ordered XML structure, attributes and text across inline acronym wrappers. The [section 669 response](evidence/scope-wide.xml.gz) marks “SSCBA” and “NI” as acronyms where the [whole Act](../../../data/raw/ukpga-2003-1.xml.gz) leaves them as text. It checks the two “couple” formulas against the section-level index. The linked notes point to SI 2005/3229 reg 164(a) and (b). This identifies the editor’s attribution without independently verifying that instrument.

Contains public sector information licensed under the [Open Government Licence v3.0](https://www.nationalarchives.gov.uk/doc/open-government-licence/version/3/).
