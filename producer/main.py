import argparse
import json
import os
import time

from confluent_kafka import Producer

from producer.faults import Fault
from producer.generator import EventGenerator


def report(err, msg) -> None:
    if err is not None:
        print(f"Échec d'envoi vers {msg.topic()} : {err}")


def main() -> None:
    parser = argparse.ArgumentParser(description="Simulateur d'événements e-commerce")
    parser.add_argument("--rate", type=float, default=2.0, help="ticks par seconde")
    parser.add_argument(
        "--duration", type=float, default=0, help="secondes (0 = infini)"
    )
    parser.add_argument("--seed", type=int, default=None)
    parser.add_argument(
        "--fault", action="append", default=[], help="kind:start_s:duration_s"
    )
    args = parser.parse_args()

    generator = EventGenerator(
        seed=args.seed, faults=[Fault.parse(s) for s in args.fault]
    )
    bootstrap = os.getenv("KAFKA_BOOTSTRAP_SERVERS", "localhost:9092")
    producer = Producer({"bootstrap.servers": bootstrap})

    start = time.monotonic()
    try:
        while args.duration == 0 or time.monotonic() - start < args.duration:
            elapsed = time.monotonic() - start
            for event in generator.tick(elapsed):
                producer.produce(
                    event.topic,
                    key=event.key,
                    value=json.dumps(event.value),
                    on_delivery=report,
                )
            producer.poll(0)
            time.sleep(1 / args.rate)
    except KeyboardInterrupt:
        pass
    finally:
        producer.flush(10)


if __name__ == "__main__":
    main()
