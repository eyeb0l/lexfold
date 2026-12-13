"""Try to conflate the place, date fields, readers and editions."""
from unittest import TestCase

from editions import check, illustrated, load, segment, Attachments, EXAMPLES, CATALOGUE, REPORT


class TestEditions(TestCase):
    def setUp(self):
        self.catalogue, self.data, self.readings = map(load, (CATALOGUE, EXAMPLES, REPORT))

    def verify(self):
        return check(self.catalogue, self.data, self.readings)

    def test_complete(self):
        self.assertEqual(self.verify(), 18)

    def test_locations_are_distinct(self):
        for year in ("2022", "2024", "2025"):
            examples = self.readings["editions"][year]["examples"]
            self.assertEqual([q["removal_event"] for q in examples.values()],
                             ["prison", "UK", "UK", "UK", "unspecified"])
        self.readings["editions"]["2022"]["examples"]["earlier-1"]["removal_event"] = "prison"
        self.assertRaisesRegex(ValueError, "removal_event", self.verify)

    def test_corrected_pdf_must_match(self):
        self.catalogue["20261213-direct"]["sha256"] = "7"*64
        self.assertRaisesRegex(ValueError, "direct download", self.verify)

    def test_date_entered_is_not_the_memento_date(self):
        self.catalogue["20220627-launch"]["memento"] = "2022-06-27T00:00:00+00:00"
        self.assertRaisesRegex(ValueError, "Memento", self.verify)

    def test_release_order(self):
        refs = self.readings["links"]
        first, last = list(refs)[0], list(refs)[-1]
        refs[first], refs[last] = refs[last], refs[first]
        self.assertRaisesRegex(ValueError, "order", self.verify)

    def test_first_example_crosses_the_page(self):
        self.data["examples"][1]["physical_pages"]["2022"] = [26]
        self.assertRaisesRegex(ValueError, "location", self.verify)

    def test_one_text_differs(self):
        self.readings["editions"]["2024"]["matched"]["26"]["body_sha256"] = "1"*64
        self.assertRaisesRegex(ValueError,"passage changed",self.verify)

    def test_further_gap_distinct(self):
        self.readings["editions"]["2026"]["examples"]["2026-8"]["extra_days"] = 260
        self.assertRaisesRegex(ValueError, "extra_days", self.verify)

    def test_delay_starts_at_police_custody(self):
        row = self.readings["editions"]["2025"]["examples"]["earlier-467"]
        self.assertNotEqual(row["reception"],row["custody"])
        row["custody"] = row["reception"]
        self.assertRaisesRegex(ValueError,"custody",self.verify)

    def test_edition_missing(self):
        self.readings["editions"].pop("2025")
        self.assertRaisesRegex(ValueError,"Editions",self.verify)

    def test_repeated_marker_rejected(self):
        for text in ("oneoneonefoo","onefoofoo"):
            self.assertRaises(ValueError, segment,text,"one","foo")

    def test_extra_field(self):
        self.assertRaisesRegex(ValueError,"Field count",illustrated,"earlier-467","01/01/21")
        self.assertRaisesRegex(ValueError,"Unexpected year",illustrated,"earlier-467",
                               "01/01/20222.09/01/2023.10/01/2023.7days.02/01/2023.08/01/2023")

    def test_exclude_links_on_other_hosts(self):
        parser = Attachments()
        for link in ["https://assets.publishing.service.gov.uk.invalid/f.pdf",
                     "https://assets.publishing.service.gov.uk/f.pdf?key=x",
                     "https://assets.publishing.service.gov.uk/f.pdf"]:
            parser.feed(f'<a href="{link}">Text</a>')
        self.assertEqual(parser.urls,{"https://assets.publishing.service.gov.uk/f.pdf"})
