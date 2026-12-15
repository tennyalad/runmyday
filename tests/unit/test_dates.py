from datetime import date

from runmyday.sources.dates import extract_due_date

TODAY = date(2026, 6, 15)


def test_weekday_preposition():
    assert extract_due_date("Please send it by Friday", TODAY) == date(2026, 6, 19)


def test_british_numeric_date():
    assert extract_due_date("by 19/06/2026", TODAY) == date(2026, 6, 19)


def test_month_name_without_a_year():
    assert extract_due_date("due 19 June", TODAY) == date(2026, 6, 19)


def test_prose_without_a_date_is_left_alone():
    assert extract_due_date("Could you take a look when you have a moment?", TODAY) is None
    assert extract_due_date("I updated the board.", TODAY) is None
