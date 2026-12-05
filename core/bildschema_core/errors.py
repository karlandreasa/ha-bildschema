"""Errors shown to the user. The platform can choose the exception class (Home Assistant: its
HomeAssistantError), so its own error handling shows the message as before."""

from __future__ import annotations


class BildschemaError(Exception):
    """A problem to show to the user (the message is already in the right language)."""


_cls: type[Exception] = BildschemaError


def use(base: type[Exception]) -> None:
    """Errors raised from now on are also instances of `base`."""
    global _cls  # noqa: PLW0603
    _cls = type("BildschemaError", (base, BildschemaError), {})


def error(message: str) -> Exception:
    """`raise error(text)` – the exception to raise."""
    return _cls(message)
