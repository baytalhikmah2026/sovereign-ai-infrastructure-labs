"""Lab 63: read new bank documents from Kafka, embed them and file them in Milvus.

Offsets are committed only after Milvus has the batch, so a crash means "read again", never "lost".
"""
import json
import os

from confluent_kafka import Consumer
from fastembed import TextEmbedding
from pymilvus import DataType, MilvusClient

KAFKA = os.environ.get("KAFKA_BOOTSTRAP", "bank-kafka-kafka-bootstrap.kafka.svc.cluster.local:9092")
TOPIC = os.environ.get("TOPIC", "bank-documents")
MILVUS = os.environ.get("MILVUS_URI", "http://milvus.ai-data.svc.cluster.local:19530")
COLLECTION = "bank_docs"
BATCH = 16


def ensure_collection(client):
    """The same bank_docs collection as Lab 62, created if it isn't there yet."""
    if client.has_collection(COLLECTION):
        return
    schema = client.create_schema(auto_id=False)
    schema.add_field("doc_id", DataType.VARCHAR, is_primary=True, max_length=64)
    schema.add_field("region", DataType.VARCHAR, max_length=8)
    schema.add_field("text", DataType.VARCHAR, max_length=4096)
    schema.add_field("embedding", DataType.FLOAT_VECTOR, dim=384)
    index = client.prepare_index_params()
    index.add_index("embedding", index_type="HNSW", metric_type="COSINE",
                    params={"M": 16, "efConstruction": 100})
    client.create_collection(COLLECTION, schema=schema, index_params=index)


def main():
    milvus = MilvusClient(uri=MILVUS)
    ensure_collection(milvus)
    embedder = TextEmbedding("BAAI/bge-small-en-v1.5")

    consumer = Consumer({
        "bootstrap.servers": KAFKA,
        "group.id": "milvus-ingest",
        "enable.auto.commit": False,
        "auto.offset.reset": "earliest",
    })
    consumer.subscribe([TOPIC])
    print(f"listening on {TOPIC}", flush=True)

    while True:
        messages = consumer.consume(num_messages=BATCH, timeout=2.0)
        docs = []
        for msg in messages:
            if msg.error():
                print(f"kafka error: {msg.error()}", flush=True)
                continue
            docs.append(json.loads(msg.value()))
        if not docs:
            continue
        vectors = embedder.embed([d["text"] for d in docs])
        # upsert: a document read twice simply replaces itself
        milvus.upsert(COLLECTION, [
            {"doc_id": d["doc_id"], "region": d["region"], "text": d["text"], "embedding": v.tolist()}
            for d, v in zip(docs, vectors)
        ])
        consumer.commit(asynchronous=False)
        print(f"filed {len(docs)} documents: {', '.join(d['doc_id'] for d in docs)}", flush=True)


if __name__ == "__main__":
    main()
