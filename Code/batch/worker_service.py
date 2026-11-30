import os

from batch.server import BatchWorker, Metrics, Settings, TTSEngine
from batch.ipc import WorkerService


def main() -> None:
    sock = os.getenv("ARSENAL_WORKER_SOCK", "/tmp/arsenal_worker.sock")
    settings = Settings.from_env()
    metrics = Metrics()
    engine = TTSEngine(settings)
    engine.load()
    worker = BatchWorker(
        engine, settings.max_batch, settings.max_queue, settings.max_rows, metrics
    )
    svc = WorkerService(worker, sock)
    print(f"WORKER_READY sock={sock}", flush=True)
    try:
        svc.serve_forever()
    finally:
        worker.stop(timeout_s=5.0)


if __name__ == "__main__":
    main()
