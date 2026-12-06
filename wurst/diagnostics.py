import logging
import os
import sys
from pathlib import Path
from typing import TextIO


def configure_diagnostics(path: Path) -> TextIO:
    path.parent.mkdir(parents=True, exist_ok=True)
    output = path.open("a", encoding="utf-8", errors="backslashreplace", buffering=1)

    for name in ("__stdout__", "__stderr__"):
        stream = getattr(sys, name)
        stream.flush()
        terminal = os.fdopen(
            os.dup(stream.fileno()), "w", encoding=stream.encoding, errors=stream.errors, buffering=1
        )
        setattr(sys, name, terminal)
        os.dup2(output.fileno(), stream.fileno())

    sys.stdout = sys.stderr = output
    logging.basicConfig(
        stream=output,
        level=logging.INFO,
        format="%(asctime)s %(levelname)s %(name)s: %(message)s",
        force=True,
    )
    return output
