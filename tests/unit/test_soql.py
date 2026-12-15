import pytest

from runmyday.crm.soql import assert_read_only_soql, soql_like_contains
from runmyday.errors import SoqlRejected


@pytest.mark.parametrize(
    "query",
    [
        "DELETE FROM Account",
        "update Account set Name = 'a'",
        "insert into Account (Name) values ('a')",
        "SELECT Id FROM Account; DELETE FROM Account",
        "SELECT Id FROM Account /* hidden */",
        "SELECT Id FROM Account -- comment",
        "",
    ],
)
def test_rejects_writes_and_multi_statements(query):
    with pytest.raises(SoqlRejected):
        assert_read_only_soql(query)


def test_select_is_allowed_and_limited():
    text = assert_read_only_soql("select Id from Account")
    assert text.endswith("LIMIT 200")


def test_existing_limit_is_kept():
    text = assert_read_only_soql("SELECT Id FROM Account LIMIT 5")
    assert text.endswith("LIMIT 5")
    assert text.lower().count("limit") == 1


def test_words_inside_strings_do_not_look_like_writes():
    text = assert_read_only_soql("SELECT Id FROM Account WHERE Name = 'please delete me'")
    assert "delete me" in text


def test_like_escapes_quotes_and_wildcards():
    assert soql_like_contains("O'Hara") == r"'%O\'Hara%'"
    assert soql_like_contains("100%") == r"'%100\%%'"
