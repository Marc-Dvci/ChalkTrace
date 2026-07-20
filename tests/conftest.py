from __future__ import annotations

import os
from pathlib import Path
from tempfile import TemporaryDirectory

_TEST_STATE = TemporaryDirectory(prefix="chalktrace-tests-")
_TEST_ROOT = Path(_TEST_STATE.name)
os.environ["CHALKTRACE_DATABASE_PATH"] = str(_TEST_ROOT / "chalktrace.db")
os.environ["CHALKTRACE_SIGNING_KEY_PATH"] = str(_TEST_ROOT / "product-signing-key.pem")
