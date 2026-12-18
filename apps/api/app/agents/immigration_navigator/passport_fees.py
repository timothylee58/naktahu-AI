"""Malaysian passport fees, as published by Jabatan Imigresen Malaysia (JIM).

Deterministic lookup — never LLM output. The amounts below are copied from
JIM's own "Pasport Malaysia Antarabangsa" page (SOURCE_URL), read on
VERIFIED_ON. When JIM changes its fees, update FEES_5_YEAR / FEES_10_YEAR
and VERIFIED_ON together, and the table-driven tests in
tests/test_passport_fees.py with them.

Why this exists: an exact, cited official fee leaves nothing for an
unofficial "agent" or "fast-track" offer to sell. JIM has publicly said it
has never appointed agents for its services, so any charge above these
amounts is not an official fee.

Scope: the fee only. Whether someone can renew online or must go to a
counter, and which documents they need, are separate checks.
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Literal, Optional

SOURCE_URL = (
    "https://www.imi.gov.my/index.php/perkhidmatan-utama/pasport/"
    "pasport-malaysia-antarabangsa/"
)
SOURCE_TITLE = "Pasport Malaysia Antarabangsa — Jabatan Imigresen Malaysia"
VERIFIED_ON = "2026-12-14"

Category = Literal["general", "student", "hajj", "oku", "jim_staff"]

# Fee columns, in JIM's own order: new (also the renewal fee), then the 1st,
# 2nd and 3rd-or-later replacement of a lost or damaged passport that was
# still valid.
_FeeRow = tuple[int, int, int, int]

FEES_5_YEAR: dict[str, _FeeRow] = {
    "adult": (200, 400, 700, 1200),        # age 18-59
    "under_18": (200, 400, 700, 1200),     # age 12-17
    "under_12": (100, 300, 600, 1100),
    "senior": (100, 300, 600, 1100),       # age 60 and over
    "student": (100, 300, 600, 1100),      # overseas bachelor's student under 21
    "hajj": (100, 300, 600, 1100),
    "oku_minor": (0, 200, 500, 1000),      # registered OKU card, under 18
}

FEES_10_YEAR: dict[str, _FeeRow] = {
    "adult": (350, 550, 850, 1350),        # age 18-59
    "senior": (175, 375, 675, 1175),       # age 60 and over
    "oku_adult": (0, 200, 500, 1000),      # registered OKU card, 18 and over
    "jim_staff": (0, 200, 500, 1000),      # JIM officers and staff
}

_REPLACEMENT_LABELS = ("1st", "2nd", "3rd or later")


@dataclass(frozen=True)
class PassportFee:
    """Result of a fee lookup. amount_rm is None when the combination is
    not offered (eligible is False and reason says why)."""

    validity_years: int
    eligible: bool
    amount_rm: Optional[int]
    reason: Optional[str]
    replacement_fees_rm: tuple[int, int, int] = (0, 0, 0)
    source_url: str = SOURCE_URL
    verified_on: str = VERIFIED_ON

    def to_dict(self) -> dict[str, object]:
        return {
            "validity_years": self.validity_years,
            "eligible": self.eligible,
            "amount_rm": self.amount_rm,
            "reason": self.reason,
            "replacement_fees_rm": list(self.replacement_fees_rm),
            "source_url": self.source_url,
            "verified_on": self.verified_on,
        }


def _row_key(age: int, validity_years: int, category: Category) -> tuple[Optional[str], Optional[str]]:
    """Map an applicant to a row in JIM's table. Returns (row_key, None) or
    (None, reason) when JIM does not offer that combination."""
    if validity_years == 5:
        if category == "oku":
            if age >= 18:
                return None, "JIM offers OKU cardholders aged 18 and over the 10-year passport only."
            return "oku_minor", None
        if category == "jim_staff":
            return None, "JIM lists the staff rate for the 10-year passport only."
        if category == "student":
            if age >= 21:
                return None, "The student rate is for overseas bachelor's students under 21."
            return "student", None
        if category == "hajj":
            return "hajj", None
        if age < 12:
            return "under_12", None
        if age < 18:
            return "under_18", None
        if age >= 60:
            return "senior", None
        return "adult", None

    if validity_years == 10:
        if age < 18:
            return None, "The 10-year passport is only for applicants aged 18 and over."
        if category in ("student", "hajj"):
            return None, "Students and Hajj pilgrims can only get the 5-year passport."
        if category == "oku":
            return "oku_adult", None
        if category == "jim_staff":
            return "jim_staff", None
        if age >= 60:
            return "senior", None
        return "adult", None

    return None, "JIM issues passports valid for 5 or 10 years only."


def passport_fee(
    age: int,
    validity_years: int = 5,
    *,
    category: Category = "general",
    replacement_count: int = 0,
) -> PassportFee:
    """Official JIM fee for one passport.

    replacement_count: 0 for a new passport or a renewal; 1, 2 or 3+ for the
    1st, 2nd or 3rd-or-later replacement of a lost or damaged passport that
    was still valid.
    """
    if age < 0 or age > 130:
        raise ValueError("age must be between 0 and 130")
    if replacement_count < 0:
        raise ValueError("replacement_count must not be negative")

    key, reason = _row_key(age, validity_years, category)
    if key is None:
        return PassportFee(validity_years=validity_years, eligible=False, amount_rm=None, reason=reason)

    table = FEES_5_YEAR if validity_years == 5 else FEES_10_YEAR
    row = table[key]
    return PassportFee(
        validity_years=validity_years,
        eligible=True,
        amount_rm=row[min(replacement_count, 3)],
        reason=None,
        replacement_fees_rm=(row[1], row[2], row[3]),
    )


def describe_fee(fee: PassportFee) -> list[str]:
    """Plain-English lines for the checklist panel."""
    if not fee.eligible or fee.amount_rm is None:
        return [f"{fee.validity_years}-year passport: not offered for this applicant. {fee.reason}"]
    amount = "free" if fee.amount_rm == 0 else f"RM{fee.amount_rm}"
    first, second, third = fee.replacement_fees_rm
    return [
        f"Official JIM fee, {fee.validity_years}-year passport (new or renewal): {amount}",
        (
            "If replacing a lost or damaged passport that was still valid: "
            f"RM{first} ({_REPLACEMENT_LABELS[0]}), RM{second} ({_REPLACEMENT_LABELS[1]}), "
            f"RM{third} ({_REPLACEMENT_LABELS[2]})"
        ),
    ]
