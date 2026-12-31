import argparse
import time

from app.config import Settings
from app.db import build_database, initialize_database
from app.models import InboundEvent
from app.services.workflows import process_event


def run_once(settings: Settings) -> int:
    engine, factory = build_database(settings.database_url)
    initialize_database(engine)
    session = factory()
    processed = 0
    try:
        events = session.query(InboundEvent).filter(
            InboundEvent.status == "pending"
        ).order_by(InboundEvent.received_at.asc()).limit(100).all()
        for event in events:
            process_event(session, event, settings)
            processed += 1
    finally:
        session.close()
        engine.dispose()
    return processed


def main() -> None:
    parser = argparse.ArgumentParser(description="Process pending RelayOps events.")
    parser.add_argument("--once", action="store_true")
    parser.add_argument("--poll-seconds", type=float, default=3.0)
    args = parser.parse_args()
    settings = Settings.from_env()
    while True:
        count = run_once(settings)
        print(f"Processed {count} pending event(s).")
        if args.once:
            break
        time.sleep(max(args.poll_seconds, 0.5))


if __name__ == "__main__":
    main()
