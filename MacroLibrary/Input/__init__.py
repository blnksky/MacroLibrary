"""
Public high level Input facade.

All implementation lives in the sibling modules; this package only re-exports the
supported surface (plus a few compatibility aliases used by ``System``). Names
that simply delegate to the runtime are bound-method aliases on the ``runtime``
singleton; everything else is a plain re-export or shortcut.
"""

from .common import *          # noqa: F401,F403 - legacy star import surface
from . import backend as uin
from .backend import InputAPI, InputHandler, Backend

from .binding import Bind, Connection, InputConnection, Registry
from .dispatch import Dispatcher, Worker
from .events import InputEvent
from .keymap import (
    IIDS,
    KEY_IDS,
    BUTTON_IDS,
    WHEEL_IDS,
    Signature,
    UnknownInput,
    compile,
    expand,
    isInput,
    kind,
    normalize,
    parse,
    spec,
)
from .runtime import InputRuntime, runtime
from .session import Session
from .state import InputState

# ---------------------------------------------------------------------------
# Runtime singletons
# ---------------------------------------------------------------------------

backend = uin.backend
api = uin.api

enabled = runtime.enabled              # State[bool]: active / suspended
state = runtime.state
registry = runtime.registry
dispatcher = runtime.dispatcher
session = runtime.session

send = runtime.send                    # Event
down = runtime.down
up = runtime.up

hotkeyBuffer = runtime.hotkeyBuffer
bufferDuration = runtime.bufferDuration
bufferInterval = runtime.bufferInterval

# Live compatibility views.
inputStates = runtime.state._counts
inputQueue = runtime.state._queue
stateTS = runtime.state._timestamps
rebinds = runtime.remaps

# ---------------------------------------------------------------------------
# Low level (merged keyboard + mouse) passthrough
# ---------------------------------------------------------------------------

press = uin.press
release = uin.release
hold = uin.hold
is_pressed = uin.is_pressed
write = uin.write

move = uin.move
move_to = uin.move_to
wheel = uin.wheel
click = uin.click
get_position = uin.get_position
release_all = uin.release_all

keyboard = uin.keyboard
mouse = uin.mouse


# ---------------------------------------------------------------------------
# High level functions (bound to the runtime singleton)
# ---------------------------------------------------------------------------

get = runtime.get                      # Return the physical state of a signature
last = runtime.last                    # Last state-change timestamp
wait = runtime.wait                    # Block until an input reaches a state
toggle = runtime.toggle                # Send an input, then resolve it
trigger = runtime.trigger              # Emit the opposite state first (legacy)
resolve = runtime.resolve              # Sync virtual output with physical state
rebind = runtime.rebind                # Real down/up remap from input to output
buffer = runtime.bind_buffer           # Repeat an input while held
simulate = runtime.simulate            # Feed synthetic events through the layer
bind = runtime.bind                    # Explicit ``Bind`` constructor


# ---------------------------------------------------------------------------
# Hook / suspend
# ---------------------------------------------------------------------------

hook = runtime.hook
unhook = runtime.unhook
set_active = runtime.set_active
shutdown = runtime.shutdown


__all__ = [
    # backend package / instances
    "uin", "backend", "api", "Backend", "InputAPI", "InputHandler",

    # keymap / parsing
    "IIDS", "KEY_IDS", "BUTTON_IDS", "WHEEL_IDS",
    "Signature", "UnknownInput",
    "normalize", "compile", "isInput", "parse", "spec", "kind", "expand",

    # state / session
    "enabled", "state", "registry", "dispatcher", "session",
    "InputState", "InputEvent", "Session", "Dispatcher", "Worker", "InputRuntime",

    # events / helpers
    "send", "down", "up",
    "get", "last", "wait", "toggle", "trigger", "resolve",
    "hotkeyBuffer", "bufferDuration", "bufferInterval",

    # low level
    "press", "release", "hold", "is_pressed", "write",
    "move", "move_to", "wheel", "click", "get_position", "release_all",
    "keyboard", "mouse",

    # binding
    "Bind", "Connection", "InputConnection", "Registry",
    "bind", "rebind", "buffer", "simulate",

    # lifecycle
    "hook", "unhook", "set_active", "shutdown",

    # compatibility
    "runtime", "inputStates", "inputQueue", "stateTS", "rebinds",
]
