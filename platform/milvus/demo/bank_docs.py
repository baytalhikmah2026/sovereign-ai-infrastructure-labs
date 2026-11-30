"""Create the bank_docs collection in Milvus, store a few policy documents and search them (Lab 62)."""
from fastembed import TextEmbedding
from pymilvus import DataType, MilvusClient

URI = "http://milvus.ai-data.svc.cluster.local:19530"
COLLECTION = "bank_docs"

DOCS = [
    ("POL-001", "eu", "Customer data stays in EU data centres; copies outside the EU need the data protection officer's approval."),
    ("POL-002", "eu", "Credit decisions made with AI are reviewed by a person before the customer is told."),
    ("POL-003", "eu", "Model changes go through the model risk committee before release."),
    ("POL-004", "eu", "Backups of customer systems are tested by a restore drill every quarter."),
    ("POL-005", "eu", "Staff may use only the bank's own AI assistant for customer questions."),
    ("POL-006", "us", "US branch customer data is stored in the US region and synced to the EU only in anonymized form."),
    ("POL-007", "eu", "Passwords and PINs are never stored in documents, chats or tickets."),
    ("POL-008", "eu", "Incident reports to the regulator are filed within four hours of a major ICT incident."),
]


def main():
    client = MilvusClient(uri=URI)
    if client.has_collection(COLLECTION):
        client.drop_collection(COLLECTION)

    schema = client.create_schema(auto_id=False)
    schema.add_field("doc_id", DataType.VARCHAR, is_primary=True, max_length=64)
    schema.add_field("region", DataType.VARCHAR, max_length=8)
    schema.add_field("text", DataType.VARCHAR, max_length=4096)
    schema.add_field("embedding", DataType.FLOAT_VECTOR, dim=384)

    index = client.prepare_index_params()
    index.add_index("embedding", index_type="HNSW", metric_type="COSINE",
                    params={"M": 16, "efConstruction": 100})
    client.create_collection(COLLECTION, schema=schema, index_params=index)

    embedder = TextEmbedding("BAAI/bge-small-en-v1.5")
    vectors = list(embedder.embed([text for _, _, text in DOCS]))
    client.insert(COLLECTION, [
        {"doc_id": doc_id, "region": region, "text": text, "embedding": v.tolist()}
        for (doc_id, region, text), v in zip(DOCS, vectors)
    ])
    client.flush(COLLECTION)
    print(f"stored {len(DOCS)} documents in {COLLECTION}")

    question = "Who has to look at an AI loan decision?"
    hits = client.search(COLLECTION, data=[next(embedder.embed([question])).tolist()], limit=3,
                         output_fields=["region", "text"], search_params={"params": {"ef": 64}})
    print(f"\nQ: {question}")
    for hit in hits[0]:
        print(f"  {hit['distance']:.3f}  {hit['id']} [{hit['entity']['region']}] {hit['entity']['text']}")


if __name__ == "__main__":
    main()
