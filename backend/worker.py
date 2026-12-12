"""Optional standalone RQ worker (only needed when REDIS_URL is set).

Run from the backend/ directory:  python worker.py
"""
from rq import Connection, Worker

from app.config import get_settings

settings = get_settings()


def main() -> None:
    import redis

    conn = redis.Redis.from_url(settings.redis_url)
    with Connection(conn):
        worker = Worker(["mailpilot"], connection=conn)
        worker.work()


if __name__ == "__main__":
    main()
