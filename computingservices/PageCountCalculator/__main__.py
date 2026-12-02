import logging
import os

from rstreamio.reader import pagecountcalculatorstreamreader

# Imported after the reader so that .env (loaded by utils.foidocumentserviceconfig) is applied.
_level_name = (os.getenv("LOG_LEVEL") or "INFO").strip().upper()
_level = logging.getLevelName(_level_name)
logging.basicConfig(
    level=_level if isinstance(_level, int) else logging.INFO,
    format="%(asctime)s %(levelname)s %(name)s: %(message)s",
)
if not isinstance(_level, int):
    logging.warning("Invalid LOG_LEVEL %r, defaulting to INFO", _level_name)


if __name__ == '__main__':
    pagecountcalculatorstreamreader.app()
