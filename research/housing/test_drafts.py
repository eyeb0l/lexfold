"""Offline comparisons against the law as at 1 January 2025; run directly."""
from datetime import date, timedelta
from itertools import product


def old_receipt(payment, fees_act, payer_consents, qualifying_tenancy, received, agreement):
    """Trace the old rule starting in the Fees Act, then apply the housing gate."""
    if not qualifying_tenancy:
        return None
    if payment == 'holding to security' and fees_act and payer_consents:
        return agreement
    if payment == 'fresh security':
        return received
    return None


def draft_receipt(payment, fees_act, payer_consents, qualifying_tenancy, received, agreement):
    """Start in s 213, looking up Sch 2 para 6(b) only for a conversion."""
    if not qualifying_tenancy:
        return None
    if payment == 'fresh security':
        return received
    if fees_act and payer_consents and payment == 'holding to security':
        return agreement
    return None


def old_demolition(consent, complied, recipient, access, statement):
    """Ordinary English s 8(2), after SI 2001/24 substitutes its recipient."""
    if not consent or recipient != 'commission':
        return False
    recording_satisfied = access or statement in ('completed in writing', 'declined in writing')
    return recording_satisfied and complied


def draft_demolition(consent, complied, recipient, access, statement):
    if not (consent and complied):
        return False
    if recipient != 'commission':
        return False
    if access:
        return True
    return statement in {'declined in writing', 'completed in writing'}


def compare_receipts():
    # Facts are per tranche. None means the stipulated facts establish no date
    # on this route; no determination of any other liability is made.
    received, agreement = date(2024, 3, 1), date(2024, 3, 10)
    kinds = ['holding to security', 'holding to rent', 'fresh security', 'unconverted holding']
    count = 0
    for kind, fees, consent, scope, offset in product(kinds, [True, False], [True, False],
                                                     [True, False], [-1, 0, 8]):
        signed = agreement + timedelta(days=offset)
        args = (kind, fees, consent, scope, received, signed)
        old = old_receipt(*args)
        assert old == draft_receipt(*args), args
        count += 1
    for rule in (old_receipt, draft_receipt):
        # Split £200 into £120 converted, £80 rent; separate £300 top-up.
        effective = [rule('holding to security', True, True, True, received, agreement),
                     rule('holding to rent', True, True, True, received, agreement),
                     rule('fresh security', True, True, True, date(2024, 3, 12), agreement)]
        deadlines = [None if t is None else t + timedelta(days=29) for t in effective]
        assert deadlines == [date(2024, 4, 8), None, date(2024, 4, 10)]
        assert rule('holding to security', True, False, True, received, agreement) is None
        assert rule('holding to security', True, True, False, received, agreement) is None
    return count


def compare_demolition():
    # 'access' means the whole s 8(2)(c)(i) test including dates and purpose.
    # A qualifying written statement must be made after notice by the proper officer.
    statements = ['none', 'oral only', 'unauthorised signatory', 'completed in writing',
                  'declined in writing', 'before notice']
    count = 0
    for inputs in product([True, False], [True, False], ['commission', 'wrong body', 'none'],
                          [True, False], statements):
        assert old_demolition(*inputs) == draft_demolition(*inputs), inputs
        count += 1
    for rule in (old_demolition, draft_demolition):
        assert rule(True, True, 'commission', False, 'declined in writing')
        assert not rule(True, True, 'commission', False, 'oral only')
        assert not rule(True, False, 'commission', True, 'completed in writing')
        assert not rule(True, True, 'wrong body', True, 'completed in writing')
        assert rule(True, True, 'commission', True, 'none')
    return count


if __name__ == '__main__':
    print(f'HOU-D1: {compare_receipts()} comparisons plus stipulated date controls')
    print(f'PLN-D1: {compare_demolition()} comparisons plus stipulated authorisation controls')
