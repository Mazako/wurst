import argparse
import logging
import os
from pathlib import Path

from .diagnostics import configure_diagnostics

logger = logging.getLogger(__name__)


def main() -> int:
    root = Path(__file__).resolve().parent.parent
    output = configure_diagnostics(root / ".wurst" / "textual.log")
    cli = argparse.ArgumentParser(prog="wurst", description="German course from beginner to A1")
    cli.add_argument("command", nargs="?", choices=("setup-audio",), help="download models and prepare voices")
    args = cli.parse_args()
    if args.command is None:
        logger.info("WURST APP STARTED")
    try:
        if args.command == "setup-audio":
            from .audio import prepare_audio

            prepare_audio(root / ".wurst")
            return 0

        from .app import Wurst, in_kitty

        if in_kitty():
            os.environ.pop("NO_COLOR", None)
        app = Wurst(root, diagnostics=output)
        app.run()
        return app.return_code or 0
    except ImportError:
        logger.exception("Could not import an application dependency. Run uv sync --locked --extra audio.")
        return 1
    except KeyboardInterrupt:
        logger.info("Interrupted by the user.")
        return 130
    except Exception:
        logger.exception("Wurst failed.")
        return 1
    finally:
        if args.command is None:
            logger.info("WURST APP STOPPED")


if __name__ == "__main__":
    raise SystemExit(main())
