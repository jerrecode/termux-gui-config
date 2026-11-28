"""Application-independent shared configuration SDK."""
from .resolution import resolve, Snapshot
from .bootstrap import check, initialize, repair
__version__ = "0.1.0.dev0"
__all__ = ["resolve", "Snapshot", "check", "initialize", "repair", "__version__"]
