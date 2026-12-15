import json

from runmyday.mcp.tools import TOOL_NAMES, reset_client, run_read_only_soql


def test_tool_names_are_read_only():
    assert set(TOOL_NAMES) == {
        "get_accounts_for_meeting",
        "get_stale_opportunities",
        "get_pipeline",
        "run_read_only_soql",
    }
    for name in TOOL_NAMES:
        assert not any(word in name for word in ("create", "update", "delete", "insert", "send"))


def test_a_write_is_rejected_before_credentials_are_considered():
    reset_client()
    for statement in ("DELETE FROM Account", "update Account set Name = 'a'"):
        body = json.loads(run_read_only_soql(statement))
        assert body["ok"] is False
        assert body["records"] == []
        assert "configured" not in body["error"]


def test_a_select_without_credentials_does_not_pretend_to_run():
    reset_client()
    body = json.loads(run_read_only_soql("SELECT Id FROM Account WHERE Name = 'delete me'"))
    assert body["ok"] is False
    assert "not configured" in body["error"]
