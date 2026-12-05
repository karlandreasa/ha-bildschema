"""Time helpers. The platform installs its date/time module (Home Assistant's `homeassistant.util.dt`, or
the standalone program's own with the same functions), so the core behaves exactly as before."""

from __future__ import annotations

from typing import Any, Callable

_impl: Any = None


def use(module: Any) -> None:
    global _impl  # noqa: PLW0603
    _impl = module


class _Proxy:
    def __getattr__(self, name: str) -> Any:
        if _impl is None:
            raise RuntimeError("bildschema_core.clock.use() has not been called")
        return getattr(_impl, name)


# Use like homeassistant.util.dt: dt_util.now(), dt_util.utcnow(), dt_util.as_local(…) …
dt_util = _Proxy()


def callback(func: Callable[..., Any]) -> Callable[..., Any]:
    """Marks a function as safe to run directly in the event loop (the same mark Home Assistant uses)."""
    setattr(func, "_hass_callback", True)  # noqa: B010
    return func
