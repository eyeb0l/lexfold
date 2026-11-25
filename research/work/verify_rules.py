"""Offline regression comparisons for the two proposed redrafts. Run with Python 3."""
from datetime import date, datetime, time, timedelta
from fractions import Fraction
from itertools import product

DAY = timedelta(days=1)
CUTOFF = time(16, 30)
# Finite test calendar for E&W, covering Christmas and New Year 2024/25.
HOLIDAYS = {date(2024, 12, 25), date(2024, 12, 26), date(2025, 1, 1)}


def business(day):
    return day.weekday() < 5 and day not in HOLIDAYS


def next_business(day):
    day += DAY
    while not business(day):
        day += DAY
    return day


def old_gate(assessed, deducted):
    """Amounts are integer pence. Legal inputs already adjusted under s59A."""
    relevant = assessed - deducted
    return (assessed > 0 and relevant > 0 and relevant >= 100_000
            and Fraction(relevant, assessed) >= Fraction(1, 5))


def restated_gate(assessed, deducted):
    return (assessed > 0 and assessed > deducted
            and assessed - deducted >= 100_000
            and 5 * (assessed - deducted) >= assessed)


def original_date(method, event, fax_transmitted_day):
    """r6.26 table. Assumes valid service by a permitted method."""
    day = event.date()
    if method in ('post', 'exchange'):
        day += 2 * DAY
        if business(day):
            return day
        return next_business(day)
    if business(day) and event.time() < CUTOFF:
        return day
    if method == 'fax':
        return next_business(fax_transmitted_day)
    return next_business(day)


def draft_date(method, event, fax_transmitted_day):
    if method in ('post', 'exchange'):
        candidate = event.date() + 2 * DAY
        while not business(candidate):
            candidate += DAY
        return candidate
    # The fax fallback keeps the original transmission-day wording. Choosing
    # that day in a transmission straddling midnight is outside the model.
    fallback = fax_transmitted_day if method == 'fax' else event.date()
    if event.time() >= CUTOFF or not business(event.date()):
        return next_business(fallback)
    return event.date()


def compare():
    tax_examples = [(500_000, 400_000, True), (500_001, 400_001, False),
                    (499_999, 400_000, False), (0, 0, False),
                    (100_000, 0, True)]
    for a, d, expected in tax_examples:
        assert old_gate(a, d) == restated_gate(a, d) == expected
    count = 0
    for assessed in range(1, 1_000_000, 137):
        around_ratio = assessed * 4 // 5
        for deducted in {0, assessed, assessed + 1,
                         *(around_ratio + v for v in [-1, 0, 1]),
                         *(assessed - 100_000 + v for v in [-1, 0, 1])}:
            if deducted >= 0:
                assert old_gate(assessed, deducted) == restated_gate(assessed, deducted)
                count += 1
    methods = ('post', 'exchange', 'delivery', 'fax', 'electronic', 'personal')
    examples = [
        ('post', '2024-12-20T17:00', '2024-12-23'),
        ('exchange', '2024-12-23T09:00', '2024-12-27'),
        ('electronic', '2024-12-24T16:29:59', '2024-12-24'),
        ('electronic', '2024-12-24T16:30:00', '2024-12-27'),
        ('personal', '2025-01-01T12:00', '2025-01-02'),
        ('delivery', '2024-12-27T16:31', '2024-12-30'),
        ('fax', '2024-12-24T16:30', '2024-12-27')]
    for method, stamp, expected in examples:
        event = datetime.fromisoformat(stamp)
        assert original_date(method, event, event.date()) == draft_date(method, event, event.date()) == date.fromisoformat(expected)
    events = 0
    for offset, hour, method in product(range(22), ('00:01', '16:29:59','16:30','23:59'), methods):
        day = date(2024, 12, 15) + DAY * offset
        event = datetime.combine(day, time.fromisoformat(hour))
        for transmitted in ([day - DAY, day] if method == 'fax' else [day]):
            assert original_date(method, event, transmitted) == draft_date(method, event, transmitted)
            events += 1
    print(f'Tax: {count} generated inputs plus {len(tax_examples)} specified outcomes agree.')
    print(f'Service: {events} generated inputs plus {len(examples)} specified outcomes agree.')


if __name__ == '__main__':
    compare()
