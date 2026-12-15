import logging
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

import logsetup  # noqa: E402
import single_instance  # noqa: E402


def test_single_instance_blocks_second_copy():
    port = 47999
    assert single_instance.acquire(port) is True
    assert single_instance.acquire(port) is False
    single_instance.release()
    assert single_instance.acquire(port) is True
    single_instance.release()


def test_logging_writes_file_and_rotates_config(tmp_path):
    lg = logging.getLogger("ghosttype")
    for h in list(lg.handlers):
        lg.removeHandler(h)
    logger = logsetup.setup_logging(tmp_path, capture_streams=False)
    logger.info("hello-log")
    for h in logger.handlers:
        h.flush()
    assert "hello-log" in (tmp_path / "ghosttype.log").read_text()
    rot = [h for h in logger.handlers if hasattr(h, "maxBytes")][0]
    assert rot.maxBytes == 1_000_000 and rot.backupCount == 3
    for h in list(logger.handlers):
        logger.removeHandler(h)
        h.close()
