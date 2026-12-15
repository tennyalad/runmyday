import logging

import uvicorn

from runmyday.config import Settings, reveal
from runmyday.web.app import create_app


def main() -> None:
    logging.basicConfig(level=logging.INFO, format="%(levelname)s %(name)s: %(message)s")
    settings = Settings()
    _banner(settings)
    uvicorn.run(create_app(settings), host=settings.host, port=settings.port, log_level="info")


def _banner(settings: Settings) -> None:
    print("Run my day")
    if settings.fully_sample() and not reveal(settings.anthropic_api_key):
        print("Sample data, no API key. The briefing is assembled from the fictional day.")
    elif settings.uses_sample_data():
        print("At least one source is sample data.")
    else:
        print("Live sources. Rows still come from those sources, not from the model.")
    print(f"Open http://{settings.host}:{settings.port}")
    print("This process only reads. It sends nothing.")


if __name__ == "__main__":
    main()
