from .common import *
import inspect
from collections import deque

P = ParamSpec("P")

#: A connection callback. Parameters are matched at runtime (by name first,
#: then position), so callbacks may use different names or declare fewer
#: parameters than the event guard.
Callback = Callable[..., Any]

def _accept(*args : Any , **kwargs : Any) -> bool:
    """
    Default event guard: accepts every launch.
    """

    return True

class Event(Generic[P]):
    class Connection(Generic[P]):
        call : Callable[P , Any]
        event : Event[P]
        def __init__(self , event : Event[P] , call : Callback) -> None:
            self.call = matchParams(event.guard , call)
            self.event = event

        def __call__(self , *args : P.args , **kwargs : P.kwargs) -> Any:
            return self.call(*args , **kwargs)
        
        def disconnect(self) -> Callable[P , Any]:
            if self in self.event._synced_: self.event._synced_.remove(self)
            if self in self.event._connections_: self.event._connections_.remove(self)
            return self.call

    def sync(self , call : Callback , idx : int | None = None) -> Connection[P]:
        """
        Connects a synced callback of call to the event launch. The callback order is determined by the order in which the calls are added, modified by the optional idx.
        """

        con = self.Connection(self , call)
        if idx != None: self._synced_.insert(idx , con)
        else: self._synced_.append(con)
        return con
    
    def connect(self , call : Callback) -> Connection[P]:
        """
        Connects a parallel callback of call to the event launch.
        """

        con = self.Connection(self , call)
        self._connections_.add(con)
        return con
    
    def syncOnce(self , call : Callback , idx : int | None = None) -> Connection[P]:
            """
            Connects a synced callback of call to be called once on the next event launch. The callback order is determined by the order in which the calls are added, modified by the optional idx.
            """
            con = self.sync(call , idx)
            call = con.call
    
            def f(*args : P.args , **kwargs : P.kwargs):
                con.disconnect()
                return call(*args , **kwargs)
            con.call = f
            
            return con

    def once(self , call : Callback) -> Connection[P]:
        """
        Connects a parallel callback of call to be called once on the next event launch.
        """

        con = self.connect(call)
        call = con.call

        def f(*args : P.args , **kwargs : P.kwargs):
            con.disconnect()
            return call(*args , **kwargs)
        con.call = f
        
        return con
    

    guard : Callable[P , Any | None]
    _callsig_ : inspect.Signature
    _connections_ : Set[Connection[P]]
    _synced_ : List[Connection[P]]
    _condition_ : threading.Condition
    _buffer_ : Dict[Thread , deque[Tuple[Any , ...]]]


    def __init__(self , guard : Callable[P , Any | None] | None = None) -> None:
        self.guard = cast(Callable[P , Any | None] , guard if guard is not None else _accept)
        self._callsig_ = inspect.signature(self.guard)
        self._synced_ = []
        self._connections_ = set()
        self._condition_ = threading.Condition()
        self._buffer_ = {}


    @overload
    def __call__(self) -> Any | None:
        """
        Launch the event with the guard's own defaults.

        ParamSpec does not carry default values, so when the guard is described by a
        plain ``Callable[P, ...]`` (an explicit ``Event[...]`` annotation or a subclass
        such as ``State``) the defaults are invisible to the type checker. The runtime
        binds the guard signature with ``apply_defaults``, so this overload mirrors
        that behaviour and lets such events be fired without arguments.
        """
        ...

    @overload
    def __call__(self , *args : P.args , **kwargs : P.kwargs) -> Any | None: ...

    def __call__(self , *args : Any , **kwargs : Any) -> Any | None:
        '''
        First calls the event guard, which verifies the input. Defaults to accepting.
        The launch continues as long as the guard doesn't return None, and the guard's
        return value is passed on to the caller.
        '''

        bound = self._callsig_.bind_partial(*args , **kwargs); bound.apply_defaults()
        args = bound.args; kwargs = bound.kwargs
        r = self.guard(*args , **kwargs)
        if r is None: return None

        for c in self._synced_.copy(): c(*args , **kwargs)
        for c in self._connections_.copy():
            threading.Thread(
                target=c.__call__,
                args=args,
                kwargs=kwargs,
            ).start()

        # Queue the launch arguments for every thread already waiting, then wake
        # them all. Depositing under the lock (and before notifying) is what
        # prevents a waiter from missing an event that fires between its check
        # and its wait; a per-thread queue keeps rapid successive launches from
        # overwriting one another.
        with self._condition_:
            for buffer in self._buffer_.values():
                buffer.append(args)
            self._condition_.notify_all()

        return r

    
    def wait(self , timeout : int | None = None , value : Any | None = None) -> Any:
        """
        Yield current thread until either timeout or an event, returning the arguments of the event call or false on timeout. Returns true instead if specified value is received.
        """

        thread = threading.current_thread()
        deadline = None if timeout is None else time.monotonic() + timeout / 1000

        with self._condition_:
            buffer = self._buffer_.setdefault(thread , deque())
            try:
                while True:
                    while not buffer:
                        if deadline is None:
                            self._condition_.wait()
                            continue

                        remaining = deadline - time.monotonic()
                        if remaining <= 0: return False
                        self._condition_.wait(remaining)

                    args = buffer.popleft()
                    if value is None:
                        return None if len(args) == 0 else args[0] if len(args) == 1 else args

                    v = args[0] if len(args) == 1 else args
                    if v == value: return True

                    # This launch does not match the requested value; keep
                    # draining the queue for a matching one.
            finally:
                self._buffer_.pop(thread , None)

__all__ = ["Event"]
