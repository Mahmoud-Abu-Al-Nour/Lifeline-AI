import json
import time
import os
import sys
import numpy as np
import urllib.request

from app.services.rag_service import get_embedding_model, get_qdrant, COLLECTION_NAME

backend_dir = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))


def run_latency_benchmark():
    print("=" * 70)
    print("LIFELINE AI — RETRIEVAL LATENCY BENCHMARK")
    print("=" * 70)
    
    with open(os.path.join(backend_dir, "evaluation", "eval_dataset.json"), "r", encoding="utf-8") as f:
        dataset = json.load(f)
        
    in_scope_queries = [d["question"] for d in dataset if d["scope"] == "IN_SCOPE"]
    
    embedder = get_embedding_model()
    q_client = get_qdrant()
    
    # Warmup
    _ = embedder.encode("warmup").tolist()
    _ = q_client.query_points(collection_name=COLLECTION_NAME, query=_, limit=2).points
    
    latencies = []
    
    print(f"Running benchmark on {len(in_scope_queries)} queries...")
    for i, q in enumerate(in_scope_queries):
        start_time = time.perf_counter()
        
        vec = embedder.encode(q).tolist()
        _ = q_client.query_points(collection_name=COLLECTION_NAME, query=vec, limit=10).points
            
        end_time = time.perf_counter()
        latency_ms = (end_time - start_time) * 1000
        latencies.append(latency_ms)
        print(f"[{i+1}/{len(in_scope_queries)}] {latency_ms:.2f} ms")
        
    if not latencies:
        print("No successful queries to benchmark.")
        return
        
    p95_latency = np.percentile(latencies, 95)
    p50_latency = np.percentile(latencies, 50)
    avg_latency = np.mean(latencies)
    
    print("=" * 70)
    print("BENCHMARK RESULTS")
    print("=" * 70)
    print(f"Total Queries: {len(in_scope_queries)}")
    print(f"Average Latency: {avg_latency:.2f} ms")
    print(f"P50 Latency:     {p50_latency:.2f} ms")
    print(f"P95 Latency:     {p95_latency:.2f} ms")
    
    if p95_latency < 300:
        print("\n[PASSED]: P95 retrieval latency is under 300ms constraint.")
    else:
        print("\n[FAILED]: P95 retrieval latency exceeds 300ms constraint.")
        
    print("=" * 70)

if __name__ == "__main__":
    run_latency_benchmark()
