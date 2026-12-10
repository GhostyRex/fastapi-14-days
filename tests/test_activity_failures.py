import logging

from app.activity import write_activity


def test_a_failed_activity_write_is_swallowed_and_logged(caplog):
    def broken_session_factory():
        raise RuntimeError("database is down")

    with caplog.at_level(logging.ERROR, logger="workbase.activity"):
        write_activity(broken_session_factory, 1, 1, "task.created", "x")  # must not raise
    assert "Could not record activity task.created" in caplog.text
