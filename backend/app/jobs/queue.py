"""Job dispatcher: RQ+Redis when available, in-process threads as fallback.

Every job is tracked in the `jobs` table so the frontend can poll status.
"""
import threading

from ..config import get_settings
from ..models import Job

settings = get_settings()


def _redis_available() -> bool:
    if not settings.redis_url:
        return False
    try:
        import redis

        conn = redis.Redis.from_url(settings.redis_url, socket_connect_timeout=2)
        conn.ping()
        return True
    except Exception:
        return False


def _run_local(job_id: int, task_name: str, args: tuple) -> None:
    from .tasks import run_job

    t = threading.Thread(target=run_job, args=(job_id, task_name, *args), daemon=True)
    t.start()


def enqueue(db, name: str, ref_id: str, task_name: str, *args) -> Job:
    """Queue a job and start it (RQ if Redis is reachable, else a local thread)."""
    job = Job(name=name, ref_id=ref_id, status="queued")
    db.add(job)
    db.commit()
    db.refresh(job)

    if _redis_available():
        try:
            import redis
            from rq import Queue

            conn = redis.Redis.from_url(settings.redis_url)
            q = Queue(connection=conn)
            q.enqueue_call(
                "app.jobs.tasks.run_job",
                args=[job.id, task_name, *args],
                job_timeout=600,
            )
            return job
        except Exception:
            # Fall through to the in-process worker.
            pass

    _run_local(job.id, task_name, args)
    return job
