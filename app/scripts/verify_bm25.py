from rank_bm25 import BM25Okapi


documents = [
    "SAP login failed because the password expired",
    "API request failed with HTTP 401 authentication error",
    "API request failed with HTTP 429 rate limit exceeded",
    "Database connection failed due to firewall restrictions",
    "Excel workbook locked by another process",
]

# Convert each document into a list of words.
tokenized_documents = [
    document.lower().split()
    for document in documents
]

# Build the BM25 index.
bm25 = BM25Okapi(tokenized_documents)

# Incoming incident.
query = "API returned HTTP 429"

tokenized_query = query.lower().split()

# Calculate relevance scores.
scores = bm25.get_scores(tokenized_query)

# Sort documents by score in descending order.
ranked_results = sorted(
    zip(documents, scores),
    key=lambda item: item[1],
    reverse=True,
)

for rank, (document, score) in enumerate(
    ranked_results,
    start=1,
):
    print(f"Rank {rank}: {document}")
    print(f"BM25 score: {score:.4f}")
    print("-" * 60)