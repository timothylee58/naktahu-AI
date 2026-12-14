"""Table-driven checks for the JIM passport fee lookup.

Every expected figure below is copied from JIM's own fee table
(passport_fees.SOURCE_URL). If JIM changes a fee, this file and
passport_fees.py change together.
"""
from __future__ import annotations

import pytest

from app.agents.immigration_navigator.passport_fees import (
    SOURCE_URL,
    VERIFIED_ON,
    describe_fee,
    passport_fee,
)

# (age, validity, category, replacement_count, expected_rm)
OFFICIAL_FEES = [
    # 5-year, age 18-59
    (30, 5, "general", 0, 200),
    (30, 5, "general", 1, 400),
    (30, 5, "general", 2, 700),
    (30, 5, "general", 3, 1200),
    (30, 5, "general", 7, 1200),
    # 5-year, under 18 and under 12
    (15, 5, "general", 0, 200),
    (15, 5, "general", 2, 700),
    (8, 5, "general", 0, 100),
    (8, 5, "general", 3, 1100),
    # 5-year, 60 and over
    (65, 5, "general", 0, 100),
    (65, 5, "general", 1, 300),
    # 5-year, student and Hajj
    (19, 5, "student", 0, 100),
    (45, 5, "hajj", 0, 100),
    (45, 5, "hajj", 2, 600),
    # 5-year, OKU under 18
    (10, 5, "oku", 0, 0),
    (10, 5, "oku", 3, 1000),
    # 10-year, age 18-59
    (30, 10, "general", 0, 350),
    (30, 10, "general", 1, 550),
    (30, 10, "general", 2, 850),
    (30, 10, "general", 3, 1350),
    # 10-year, 60 and over
    (60, 10, "general", 0, 175),
    (70, 10, "general", 3, 1175),
    # 10-year, OKU 18 and over, JIM staff
    (40, 10, "oku", 0, 0),
    (40, 10, "oku", 2, 500),
    (40, 10, "jim_staff", 0, 0),
    (40, 10, "jim_staff", 1, 200),
]


@pytest.mark.parametrize("age,validity,category,replacements,expected", OFFICIAL_FEES)
def test_fee_matches_jim_table(age, validity, category, replacements, expected):
    fee = passport_fee(age, validity, category=category, replacement_count=replacements)
    assert fee.eligible is True
    assert fee.amount_rm == expected


@pytest.mark.parametrize(
    "age,validity,category",
    [
        (17, 10, "general"),  # 10-year is 18 and over only
        (8, 10, "general"),
        (19, 10, "student"),  # students: 5-year only
        (45, 10, "hajj"),     # Hajj: 5-year only
        (30, 5, "oku"),       # OKU 18+: 10-year only
        (40, 5, "jim_staff"),  # staff rate listed for 10-year only
        (22, 5, "student"),   # student rate is under 21
        (30, 7, "general"),   # only 5 or 10 years exist
    ],
)
def test_combinations_jim_does_not_offer(age, validity, category):
    fee = passport_fee(age, validity, category=category)
    assert fee.eligible is False
    assert fee.amount_rm is None
    assert fee.reason


def test_age_boundaries():
    assert passport_fee(11, 5).amount_rm == 100
    assert passport_fee(12, 5).amount_rm == 200
    assert passport_fee(17, 5).amount_rm == 200
    assert passport_fee(18, 5).amount_rm == 200
    assert passport_fee(59, 5).amount_rm == 200
    assert passport_fee(60, 5).amount_rm == 100
    assert passport_fee(18, 10).amount_rm == 350
    assert passport_fee(59, 10).amount_rm == 350
    assert passport_fee(60, 10).amount_rm == 175


def test_rejects_invalid_input():
    with pytest.raises(ValueError):
        passport_fee(-1, 5)
    with pytest.raises(ValueError):
        passport_fee(200, 5)
    with pytest.raises(ValueError):
        passport_fee(30, 5, replacement_count=-1)


def test_result_carries_source_and_replacement_fees():
    fee = passport_fee(30, 10)
    data = fee.to_dict()
    assert data["source_url"] == SOURCE_URL
    assert SOURCE_URL.startswith("https://www.imi.gov.my/")
    assert data["verified_on"] == VERIFIED_ON
    assert data["replacement_fees_rm"] == [550, 850, 1350]


def test_describe_fee_lines():
    lines = describe_fee(passport_fee(30, 5))
    assert lines[0] == "Official JIM fee, 5-year passport (new or renewal): RM200"
    assert "RM400 (1st), RM700 (2nd), RM1200 (3rd or later)" in lines[1]

    assert describe_fee(passport_fee(40, 10, category="oku"))[0].endswith(": free")

    not_offered = describe_fee(passport_fee(17, 10))
    assert len(not_offered) == 1
    assert "not offered" in not_offered[0]
