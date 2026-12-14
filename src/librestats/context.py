"""UNO is confined to the presentation layer."""
from contextvars import ContextVar
_context = ContextVar("librestats_context")
def get_context():
    return _context.get()
def invoke(context, function, *args):
    token = _context.set(context)
    try:
        return function(*args)
    finally:
        _context.reset(token)
