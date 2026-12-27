"""Start the loopback server without prompting or contacting providers."""

import os

import uvicorn


def main() -> None:
    os.environ.setdefault("CITYFLOW_RECORD_LIVE", "1")
    uvicorn.run(
        "src.api:app",
        host="127.0.0.1",
        port=int(os.getenv("CITYFLOW_PORT", "8000")),
        access_log=False,
    )


if __name__ == "__main__":
    main()
