"""Rotating file logging that also captures print() output and crashes.

The app (and its libraries) use print(); under pythonw / a packaged .exe there is no
console, so stdout/stderr are routed into the log instead of vanishing. Logs rotate at
1 MB x 3 files, so they can never grow without bound.
"""
import logging
import sys
import threading
from logging.handlers import RotatingFileHandler

from config import app_dir


class _StreamToLogger:
    def __init__(self, logger, level):
        self._logger, self._level, self._buf = logger, level, ""

    def write(self, s):
        self._buf += s
        while "\n" in self._buf:
            line, self._buf = self._buf.split("\n", 1)
            if line.strip():
                self._logger.log(self._level, line.rstrip())
        return len(s)

    def flush(self):
        pass

    def isatty(self):
        return False


def log_dir():
    d = app_dir() / "logs"
    d.mkdir(parents=True, exist_ok=True)
    return d


def setup_logging(directory=None, capture_streams=True) -> logging.Logger:
    directory = directory or log_dir()
    logger = logging.getLogger("ghosttype")
    logger.setLevel(logging.INFO)
    if logger.handlers:  # already configured
        return logger

    fmt = logging.Formatter("%(asctime)s %(levelname)s %(message)s")
    fh = RotatingFileHandler(directory / "ghosttype.log", maxBytes=1_000_000,
                             backupCount=3, encoding="utf-8")
    fh.setFormatter(fmt)
    logger.addHandler(fh)

    real_out = sys.__stdout__
    if real_out is not None and hasattr(real_out, "write"):
        ch = logging.StreamHandler(real_out)
        ch.setFormatter(logging.Formatter("%(message)s"))
        logger.addHandler(ch)

    if capture_streams:
        sys.stdout = _StreamToLogger(logger, logging.INFO)
        sys.stderr = _StreamToLogger(logger, logging.ERROR)

    def _excepthook(exc_type, exc, tb):
        logger.critical("uncaught exception", exc_info=(exc_type, exc, tb))

    def _thread_excepthook(args):
        logger.critical("uncaught exception in thread %s", getattr(args.thread, "name", "?"),
                        exc_info=(args.exc_type, args.exc_value, args.exc_traceback))

    sys.excepthook = _excepthook
    threading.excepthook = _thread_excepthook
    return logger
