import asyncio
import sys
import os

# Add backend to path
sys.path.append(os.path.join(os.path.dirname(__file__), "backend"))

from app.services.rag_service import get_qdrant, get_embedding_model, COLLECTION_NAME

def test_retrieval(query: str):
    embedding_model = get_embedding_model()
    qdrant_client = get_qdrant()
    
    with open("arabic_retrieval_results.txt", "a", encoding="utf-8") as f:
        f.write(f"\n--- Testing Query: {query} ---\n")
        
        query_vector = embedding_model.encode(query).tolist()
        search_result = qdrant_client.query_points(
            collection_name=COLLECTION_NAME,
            query=query_vector,
            limit=5
        ).points
        
        for i, res in enumerate(search_result):
            score = res.score
            text = res.payload.get("text", "")[:150].replace("\n", " ")
            f.write(f"Match {i+1} [Score: {score:.3f}]: {text}...\n")

if __name__ == "__main__":
    queries = [
        "ماذا أفعل إذا كان هناك نزيف شديد؟", # Severe bleeding
        "شخص يختنق ولا يستطيع التنفس.", # Choking
        "شخص فاقد الوعي ولا يتنفس بشكل طبيعي." # Unconscious not breathing
    ]
    # clear file first
    with open("arabic_retrieval_results.txt", "w", encoding="utf-8") as f:
        f.write("Arabic Retrieval Tests\n======================\n")
        
    for q in queries:
        test_retrieval(q)
