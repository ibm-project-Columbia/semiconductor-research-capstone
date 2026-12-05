
import sqlite3
import argparse
import os
import requests

DB_PATH = "data/snapshot.sqlite"



def retrieve_passages(ticker, cutoff, question, limit=5):
    from sklearn.feature_extraction.text import TfidfVectorizer
    from sklearn.metrics.pairwise import cosine_similarity

    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row

    # Step 1: Filter by ticker and filing date
    rows = conn.execute("""
        SELECT id, ticker, accession, filed, text, url
        FROM passages
        WHERE ticker = ?
          AND filed <= ?
          AND text IS NOT NULL
          AND TRIM(text) != ''
    """, (ticker, cutoff)).fetchall()

    conn.close()

    if not rows:
        return []

    # Step 2: Calculate similarity with the research question
    documents = [row["text"] for row in rows]

    vectorizer = TfidfVectorizer(
        stop_words="english",
        max_features=10000,
        ngram_range=(1, 2)
    )

    matrix = vectorizer.fit_transform(
        [question] + documents
    )

    similarities = cosine_similarity(
        matrix[0:1],
        matrix[1:]
    ).flatten()

    # Step 3: Return the most relevant passages
    top_indices = similarities.argsort()[::-1][:limit]

    return [rows[i] for i in top_indices]



def generate_answer(question, passages):
    if not passages:
        return "Insufficient evidence: No eligible SEC passages found."

    api_key = os.environ["IBM_CLOUD_API_KEY"]
    project_id = os.environ["WATSONX_PROJECT_ID"]
    base_url = os.environ["WATSONX_SERVICE_URL"].rstrip("/")
    model_id = os.getenv(
        "WATSONX_MODEL_ID",
        "ibm/granite-4-h-small"
    )

    # IBM Cloud IAM authentication
    token_response = requests.post(
        "https://iam.cloud.ibm.com/identity/token",
        data={
            "grant_type": "urn:ibm:params:oauth:grant-type:apikey",
            "apikey": api_key
        },
        timeout=30
    )
    token_response.raise_for_status()

    access_token = token_response.json()["access_token"]

    # Build retrieved context
    context = "\n\n".join(
        f"""[Passage {i}]
Filed: {p["filed"]}
Accession: {p["accession"]}
URL: {p["url"]}
Text: {p["text"]}"""
        for i, p in enumerate(passages, 1)
    )

    system_prompt = """
You are a financial research assistant.

Answer the user's question using ONLY the supplied SEC passages.

Rules:
1. Do not use external knowledge.
2. Do not invent financial figures.
3. Cite the passage numbers and SEC accession numbers.
4. Respect the requested information cutoff.
5. If the evidence is insufficient, say so explicitly.
6. Do not assume financial units or table headings that
   are absent from the supplied passages.
"""

    user_prompt = f"""
Research question:
{question}

SEC evidence:
{context}

Provide a concise answer with supporting citations.
"""

    response = requests.post(
        f"{base_url}/ml/v1/text/chat",
        params={
            "version": os.getenv(
                "WATSONX_API_VERSION",
                "2024-10-10"
            )
        },
        headers={
            "Authorization": f"Bearer {access_token}",
            "Content-Type": "application/json"
        },
        json={
            "model_id": model_id,
            "project_id": project_id,
            "messages": [
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_prompt}
            ],
            "temperature": 0,
            "max_tokens": 500
        },
        timeout=60
    )
    response.raise_for_status()

    result = response.json()
    return result["choices"][0]["message"]["content"]



def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--ticker", required=True)
    parser.add_argument("--cutoff", required=True)
    parser.add_argument("--question", required=True)
    args = parser.parse_args()

    print("Question:", args.question)
    print("Ticker:", args.ticker)
    print("Cutoff:", args.cutoff)

    passages = retrieve_passages(
        args.ticker,
        args.cutoff,
        args.question
    )

    print("\nRetrieved SEC passages:", len(passages))

    for i, p in enumerate(passages, 1):

        if i == 4:
            print("\n=== PASSAGE 4 FULL TEXT ===")
            print(p["text"])
            print("\nContains 41,456:",
                  "41,456" in p["text"])
            print("Contains Revenue by Technology:",
                  "revenue by technology" in p["text"].lower())

        print(f"\n--- Passage {i} ---")
        print("Filed:", p["filed"])
        print("Accession:", p["accession"])
        print("Text:", p["text"])

    print("\n" + "=" * 60)
    print("DATE-FILTERED RAG ANSWER")
    print("=" * 60)

    answer = generate_answer(
        args.question,
        passages
    )

    print(answer)


if __name__ == "__main__":
    main()
