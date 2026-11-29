from .common import *
import inspect

P = ParamSpec("P")
class Event(Generic[P]):
    class Connection(Generic[P]):
        call : Callable[P]
        event : Event[P]
        def __init__(self , event : Event[P] , call : Callable[P]) -> None:
            call = matchParams(event.guard , call)
            self.call = call
            self.event = event

        def __call__(self , *args : P.args , **kwargs : P.kwargs) -> Any:
            return self.call(*args , **kwargs)
        
        def disconnect(self) -> Callable[P]:
            if self in self.event._synced_: self.event._synced_.remove(self)
            if self in self.event._connections_: self.event._connections_.remove(self)
            return self.call

    def sync(self , call : Callable[P] , idx : int | None = None) -> Connection[P]:
        """
        Connects a synced callback of call to the event launch. The callback order is determined by the order in which the calls are added, modified by the optional idx.
        """

        con = self.Connection(self , call)
        if idx != None: self._synced_.insert(idx , con)
        else: self._synced_.append(con)
        return con
    
    def connect(self , call : Callable[P]) -> Connection[P]:
        """
        Connects a parallel callback of call to the event launch.
        """

        con = self.Connection(self , call)
        self._connections_.add(con)
        return con
    
    def syncOnce(self , call : Callable[P] , idx : int | None = None) -> Connection[P]:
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

    def once(self , call : Callable[P]) -> Connection[P]:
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

    def wait(self , timeout : int | None = None , value : Any | None = None) -> Any:
            """
            Yield current thread until either timeout or an event, returning the arguments of the event call or false on timeout. Returns true instead if specified value is received.
            """
    
            thread = threading.current_thread()
            self._buffer_[thread] = None
            
            while True:
                if not self._tEvent_.wait((timeout / 1000) if timeout != None else None): return False
                if value == None: break
                
                v = self._buffer_[thread]
                if type(v) == tuple and len(v) == 1: v = v[0]
                
                if v != value:
                    v = None
                self._buffer_[thread] = v
                if v == value: break
                
            args = self._buffer_.pop(thread)
            return True if value != None else None if args == None or len(args) == 0 else args[0] if len(args) == 1 else args
    

    guard : Callable[P , bool | None]
    _callsig_ : inspect.Signature
    _connections_ : Set[Connection[P]]
    _synced_ : List[Connection[P]]
    _tEvent_ : threading.Event
    _buffer_ : Dict[Thread , Tuple[Any , ...] | None]


    def __init__(self , guard : Callable[P , bool | None] = lambda *args : True) -> None:
        self.guard = guard
        self._callsig_ = inspect.signature(guard)
        self._synced_ = []
        self._connections_ = set()
        self._tEvent_ = threading.Event()
        self._buffer_ = {}

    def __call__(self, *args : P.args , **kwargs : P.kwargs) -> bool:
        bound = self._callsig_.bind_partial(*args , **kwargs); bound.apply_defaults()
        args = bound.args; kwargs = bound.kwargs
        if not self.guard(*args , **kwargs) : return False
        
        for t , v in self._buffer_.items():
            if v != None : continue
            self._buffer_[t] = args

        for c in self._synced_.copy(): c(*args , **kwargs)
        for c in self._connections_.copy():
            threading.Thread(
                target=c.__call__,
                args=args,
                kwargs=kwargs,
            ).start()
        
        self._tEvent_.set()
        self._tEvent_.wait()
        self._tEvent_.clear()
        
        return True

__all__ = ["Event"]