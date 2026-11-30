"""Load Meridian Bank's FAQ into a sharded, replicated Qdrant collection, then search it (Lab 61)."""
import json
import urllib.request

from fastembed import TextEmbedding
from qdrant_client import QdrantClient, models

URL = "http://qdrant.ai-data.svc.cluster.local:6333"
COLLECTION = "bank-faq"

FAQ = [
    ("cards", "How do I block a lost debit card? Use the app or call the 24-hour card line."),
    ("cards", "Contactless payments are limited to 50 euros per payment without a PIN."),
    ("cards", "A new card arrives within five working days after you order it."),
    ("cards", "You can change your card PIN at any Meridian Bank cash machine."),
    ("cards", "Card payments abroad in euros carry no foreign transaction fee."),
    ("transfers", "SEPA instant transfers reach most EU banks within ten seconds."),
    ("transfers", "A standing order repeats the same transfer every week or month."),
    ("transfers", "International transfers outside the EU take one to three working days."),
    ("transfers", "The daily transfer limit in the app is 10,000 euros and can be changed."),
    ("transfers", "A direct debit lets a company collect payments you agreed to."),
    ("loans", "A personal loan can be repaid early without a penalty."),
    ("loans", "Mortgage rates are fixed for five, ten or twenty years."),
    ("loans", "The credit decision for a personal loan usually takes two working days."),
    ("loans", "You can ask for a payment holiday of up to three months on your mortgage."),
    ("loans", "Your credit score is checked with your consent before a loan offer."),
    ("savings", "The instant savings account pays interest every month."),
    ("savings", "Fixed-term deposits run for six, twelve or twenty-four months."),
    ("savings", "Deposits are protected up to 100,000 euros per customer."),
    ("savings", "You can open a savings account for a child under eighteen."),
    ("savings", "Interest is paid gross; you declare it in your tax return."),
    ("security", "Meridian Bank never asks for your PIN by phone or e-mail."),
    ("security", "Two-factor login uses the app or a hardware token."),
    ("security", "Report a suspicious message by forwarding it to the security team."),
    ("security", "You can freeze your account in the app if you think it was misused."),
    ("security", "New devices must be approved from an already trusted device."),
    ("accounts", "You can open a current account online with a valid ID card."),
    ("accounts", "Statements are available in the app for the last ten years."),
    ("accounts", "A joint account can have up to four holders."),
    ("accounts", "Closing an account is free and takes about five working days."),
    ("accounts", "You can change your address in the app under Profile."),
]


def main():
    client = QdrantClient(url=URL)
    if client.collection_exists(COLLECTION):
        client.delete_collection(COLLECTION)
    # 6 shards spread over the 3 nodes, each shard kept on 2 nodes
    client.create_collection(
        COLLECTION,
        vectors_config=models.VectorParams(size=384, distance=models.Distance.COSINE),
        shard_number=6,
        replication_factor=2,
        hnsw_config=models.HnswConfigDiff(m=16, ef_construct=100),
    )

    embedder = TextEmbedding("BAAI/bge-small-en-v1.5")
    vectors = list(embedder.embed([text for _, text in FAQ]))
    client.upsert(COLLECTION, points=[
        models.PointStruct(id=i, vector=v.tolist(), payload={"topic": topic, "text": text})
        for i, ((topic, text), v) in enumerate(zip(FAQ, vectors))
    ])
    print(f"loaded {client.count(COLLECTION, exact=True).count} FAQ entries into {COLLECTION}")

    question = "I lost my card, what should I do?"
    hits = client.query_points(COLLECTION, query=next(embedder.embed([question])).tolist(),
                               limit=3, with_payload=True).points
    print(f"\nQ: {question}")
    for hit in hits:
        print(f"  {hit.score:.3f}  [{hit.payload['topic']}] {hit.payload['text']}")

    with urllib.request.urlopen(f"{URL}/collections/{COLLECTION}/cluster") as r:
        info = json.load(r)["result"]
    print(f"\nthis node (peer {info['peer_id']}) holds shards {sorted(s['shard_id'] for s in info['local_shards'])}")
    print(f"other nodes hold {len(info['remote_shards'])} shard copies")


if __name__ == "__main__":
    main()
