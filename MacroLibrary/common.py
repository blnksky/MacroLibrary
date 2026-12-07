from .imports import *
from .types import *

exitEvent = threading.Event()

# temporal
def now() -> int:
    """Return current time in milliseconds."""
    return int(time.time() * 1000)

def sleep(dt : float = 0) -> None:
    """
    Yields code execution of current thread for dt milliseconds
    """
    if dt <= 0: return
    time.sleep(dt / 1000)

def delay(callback = lambda : None , delay : float = 0):
        """
        Run callback after delay as millisecond integer.
        """
        delay = 0 if delay <= 0 else delay

        def wrapper():
            callback()

        if delay > 0 : thread = threading.Timer(interval = delay / 1000 , function = wrapper)
        else: thread = threading.Thread(target = wrapper)
        thread.start()
        return thread

# structural
def path(obj : dict, path : str):
    """
    Access nested dict via dot notation.
    Example: path(data, "a.b.c")
    """
    current = obj

    for key in path.split("."):
        if not isinstance(current, dict) or key not in current:
            return None
        current = current[key]

    return current

def bindInput(id : InputId , call : Callable) -> None:
    lambda:() #placeholder

def inputYield(id : InputId , call : Callable) -> None:
    if re.match("down" , id): lambda:() #placeholder
    else: lambda:() #placeholder

# matchParams
import functools
import inspect
from typing import Callable

_MISSING = object()

def matchParams(base: Callable[..., Any], call: Callable[..., Any]) -> Callable[..., Any]:
    """
    Adapt ``call`` so it can receive the arguments of ``base``.

    A callback may declare any subset of the base parameters, and parameter
    names do not have to match. Values are assigned in this order:

    1. a callback parameter whose name matches a base parameter receives that
       value first (so reordering or skipping by name keeps working);
    2. otherwise it consumes the next unused base value by position.

    Callbacks with fewer parameters simply ignore the remaining values. Missing
    optional callback parameters fall back to their own defaults, and callback
    keyword-only parameters are filled positionally when no name matches.
    """

    base_sig = inspect.signature(base)
    call_sig = inspect.signature(call)

    call_params = list(call_sig.parameters.values())

    @functools.wraps(call)
    def wrapper(*args: Any, **kwargs: Any) -> Any:
        bound = base_sig.bind_partial(*args, **kwargs)
        bound.apply_defaults()

        # Base values in declaration order. Varargs become unnamed entries so
        # they can only be consumed positionally; base **kwargs are tracked
        # separately so they can also be matched by name.
        values: list[tuple[str | None, Any]] = []
        extra_kwargs: dict[str, Any] = {}

        for name, param in base_sig.parameters.items():
            if name not in bound.arguments:
                continue

            value = bound.arguments[name]

            match param.kind:
                case inspect.Parameter.VAR_POSITIONAL:
                    values.extend((None, item) for item in value)

                case inspect.Parameter.VAR_KEYWORD:
                    extra_kwargs.update(value)

                case _:
                    values.append((name, value))

        by_name = {name: i for i, (name, _) in enumerate(values) if name is not None}
        consumed: set[int] = set()
        cursor = 0

        def take_named(name: str | None) -> Any:
            if name is None:
                return _MISSING

            index = by_name.get(name)
            if index is not None and index not in consumed:
                consumed.add(index)
                return values[index][1]

            if name in extra_kwargs:
                return extra_kwargs.pop(name)

            return _MISSING

        def take_next() -> Any:
            nonlocal cursor
            while cursor < len(values):
                index = cursor
                cursor += 1
                if index not in consumed:
                    consumed.add(index)
                    return values[index][1]
            return _MISSING

        out_args: list[Any] = []
        out_kwargs: dict[str, Any] = {}
        missing: list[str] = []

        for param in call_params:
            match param.kind:
                case inspect.Parameter.VAR_POSITIONAL:
                    while True:
                        value = take_next()
                        if value is _MISSING:
                            break
                        out_args.append(value)

                case inspect.Parameter.VAR_KEYWORD:
                    for index, (name, value) in enumerate(values):
                        if name is None or index in consumed:
                            continue
                        consumed.add(index)
                        if name not in call_sig.parameters:
                            out_kwargs[name] = value
                    for name, value in extra_kwargs.items():
                        if name not in call_sig.parameters:
                            out_kwargs[name] = value
                    extra_kwargs.clear()

                case _:
                    value = take_named(param.name)
                    if value is _MISSING:
                        value = take_next()

                    if value is _MISSING:
                        if param.default is not inspect.Parameter.empty:
                            # Keep positional alignment even when a middle
                            # parameter is filled from its own default.
                            if param.kind is inspect.Parameter.KEYWORD_ONLY:
                                out_kwargs[param.name] = param.default
                            else:
                                out_args.append(param.default)
                            continue

                        missing.append(param.name)
                        continue

                    if param.kind is inspect.Parameter.KEYWORD_ONLY:
                        out_kwargs[param.name] = value
                    else:
                        out_args.append(value)

        if missing:
            raise TypeError(
                f"cannot match event arguments to {getattr(call, '__name__', 'callback')}(): "
                f"missing value(s) for {', '.join(repr(name) for name in missing)}"
            )

        return call(*out_args, **out_kwargs)

    return wrapper
