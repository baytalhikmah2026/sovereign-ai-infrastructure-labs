"""Lab 68: is the bank's vector store all there? Count the documents and run one search (read only)."""
from fastembed import TextEmbedding
from pymilvus import MilvusClient

URI = "http://milvus.ai-data.svc.cluster.local:19530"
COLLECTION = "bank_docs"


def main():
    client = MilvusClient(uri=URI)
    if not client.has_collection(COLLECTION):
        print(f"collection {COLLECTION} NOT FOUND")
        raise SystemExit(1)
    client.load_collection(COLLECTION)
    count = client.query(COLLECTION, filter="", output_fields=["count(*)"])[0]["count(*)"]
    print(f"{COLLECTION}: {count} documents")

    embedder = TextEmbedding("BAAI/bge-small-en-v1.5")
    question = "Who has to look at an AI loan decision?"
    hits = client.search(COLLECTION, data=[next(embedder.embed([question])).tolist()], limit=1,
                         output_fields=["text"])
    print(f"Q: {question}\n  {hits[0][0]['id']}: {hits[0][0]['entity']['text']}")


if __name__ == "__main__":
    main()
