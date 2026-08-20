import time
import os
import sys

backend_dir = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
sys.path.append(backend_dir)

from app.services.rag_service import get_embedding_model, get_qdrant, COLLECTION_NAME

def run_profile():
    print("Loading models...")
    embedder = get_embedding_model()
    q_client = get_qdrant()
    print("Models loaded. Profiling query...")
    
    query = "What should I do for severe external bleeding?"
    
    # Warmup
    _ = embedder.encode("warmup").tolist()
    _ = q_client.query_points(collection_name=COLLECTION_NAME, query=_, limit=2).points
    
    t0 = time.perf_counter()
    vec = embedder.encode(query).tolist()
    t1 = time.perf_counter()
    
    res = q_client.query_points(collection_name=COLLECTION_NAME, query=vec, limit=5).points
    t2 = time.perf_counter()
    
    print(f"Embedding time: {(t1 - t0) * 1000:.2f} ms")
    print(f"Qdrant time: {(t2 - t1) * 1000:.2f} ms")
    print(f"Total time: {(t2 - t0) * 1000:.2f} ms")

if __name__ == "__main__":
    run_profile()
