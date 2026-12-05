"""A stand-in for voluptuous so the core's schemas can be built in tests here (no validation is done).
Only used when the real package is not installed."""


class _Marker(str):
    def __new__(cls, key, default=None, **kw):
        return str.__new__(cls, key)


class Required(_Marker):
    pass


class Optional(_Marker):
    pass


class Schema:
    def __init__(self, schema=None, extra=None, **kw):
        self.schema = schema

    def __call__(self, data):
        return data


def _any(*a, **k):
    return lambda v: v


All = Any = In = Length = Range = Coerce = Match = _any
REMOVE_EXTRA = PREVENT_EXTRA = ALLOW_EXTRA = None
