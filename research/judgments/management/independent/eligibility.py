"""Independent numerical tests under the Commonhold and Leasehold Reform Act 2002."""


def counts(flats: int, qualifying: int, members: int) -> dict[str, bool]:
    """Count one distinct qualifying tenant per qualifying flat on the claim date.

    Members are qualifying tenants who actually belong to the RTM company.
    Each result answers only its own numerical question.
    """
    if any(type(n) is not int for n in (flats, qualifying, members)):
        raise TypeError("counts must be plain integers")
    if not 0 <= members <= qualifying <= flats:
        raise ValueError("expected 0 <= members <= qualifying <= flats")

    return {
        # Section 72(1)(b)–(c)
        "premises": qualifying >= 2 and 3 * qualifying >= 2 * flats,
        # Section 79(3)–(5) branches on the number of qualifying tenants.
        "membership": members == 2 if qualifying == 2 else 2 * members >= flats,
        # Section 81(2) defines its own minimum.
        "enough": members > 1 and 2 * members >= flats,
    }
