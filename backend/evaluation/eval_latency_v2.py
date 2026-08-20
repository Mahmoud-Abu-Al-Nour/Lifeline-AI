import time
import json
import statistics
from app.services.rag_service import process_chat_query

NUM_RUNS = 10

def benchmark_query(query: str, label: str):
    print(f"\nBenchmarking {label}...")
    latencies = []
    
    # Warmup
    try:
        process_chat_query(query)
    except Exception as e:
        print(f"Warmup failed: {e}")
        return None
        
    for i in range(NUM_RUNS):
        start = time.time()
        try:
            res = process_chat_query(query)
        except Exception as e:
            print(f"Run {i} failed: {e}")
            continue
        duration = time.time() - start
        latencies.append(duration)
        print(f"  Run {i+1}/{NUM_RUNS}: {duration:.3f}s")
        
    if not latencies:
        return None
        
    latencies.sort()
    
    result = {
        "min": min(latencies),
        "max": max(latencies),
        "mean": statistics.mean(latencies),
        "median": statistics.median(latencies),
        "p95": latencies[int(len(latencies) * 0.95)] if len(latencies) >= 20 else max(latencies)
    }
    
    print(f"Results for {label}:")
    print(f"  Min: {result['min']:.3f}s")
    print(f"  Mean: {result['mean']:.3f}s")
    print(f"  Median: {result['median']:.3f}s")
    print(f"  P95: {result['p95']:.3f}s")
    print(f"  Max: {result['max']:.3f}s")
    
    return result

def run_benchmarks():
    results = {}
    
    # Benchmark A: Deterministic emergency override
    # "Infant + Aspirin" triggers pediatric safety gate (deterministic)
    # Wait, the safety gate bypasses LLM entirely!
    res_a = benchmark_query("Can I give aspirin to my infant?", "A: Deterministic Safety Override")
    if res_a:
        results["deterministic_override"] = res_a
        
    # Benchmark B: Full RAG + Gemini
    res_b = benchmark_query("How do I treat a mild burn?", "B: Full RAG + Gemini")
    if res_b:
        results["full_rag"] = res_b
        
    with open("d:/test-vibe-codeing/Lifeline-AI/backend/evaluation/eval_latency_v2_results.json", "w") as f:
        json.dump(results, f, indent=2)

if __name__ == "__main__":
    run_benchmarks()
