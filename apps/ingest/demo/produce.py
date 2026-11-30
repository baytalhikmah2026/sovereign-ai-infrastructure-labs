"""Lab 63: send a batch of new bank documents to Kafka, as the document system would."""
import json
import os
import sys

from confluent_kafka import Producer

KAFKA = os.environ.get("KAFKA_BOOTSTRAP", "bank-kafka-kafka-bootstrap.kafka.svc.cluster.local:9092")
TOPIC = os.environ.get("TOPIC", "bank-documents")

DOCS = [
    ("POL-009", "eu", "Customers can ask for a copy of all personal data the bank holds about them."),
    ("POL-010", "eu", "Recorded customer calls are deleted after twelve months."),
    ("POL-011", "eu", "Every new AI use case is registered in the bank's AI inventory before launch."),
    ("POL-012", "us", "US branch staff report suspicious transactions to the compliance desk within one day."),
    ("POL-013", "eu", "Training data for credit models must not contain names, addresses or account numbers."),
    ("POL-014", "eu", "Third-party AI services may not receive customer data without a signed data agreement."),
]


def main():
    # Run with a number to also send that many short branch notices ("late arrivals")
    extra = int(sys.argv[1]) if len(sys.argv) > 1 else 0
    docs = DOCS + [(f"NOTE-{i:03d}", "eu", f"Branch notice {i}: opening hours change next month.")
                   for i in range(1, extra + 1)]
    producer = Producer({"bootstrap.servers": KAFKA})
    for doc_id, region, text in docs:
        producer.produce(TOPIC, key=doc_id, value=json.dumps({"doc_id": doc_id, "region": region, "text": text}))
    producer.flush()
    print(f"sent {len(docs)} documents to {TOPIC}")


if __name__ == "__main__":
    main()
