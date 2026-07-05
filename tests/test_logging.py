import logging

from tickethub.core.logging import configure_logging


def test_configure_logging_sets_root_level_for_debug() -> None:
    configure_logging(debug=True)

    assert logging.getLogger().level == logging.DEBUG


def test_configure_logging_sets_root_level_for_non_debug() -> None:
    configure_logging(debug=False)

    assert logging.getLogger().level == logging.INFO
    assert logging.getLogger("sqlalchemy.engine").level == logging.WARNING
