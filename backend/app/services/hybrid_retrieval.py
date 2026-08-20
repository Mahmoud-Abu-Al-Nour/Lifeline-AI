import os
import json
import logging
from typing import List, Dict, Any
from qdrant_client import QdrantClient
from qdrant_client.http import models
from sentence_transformers import SentenceTransformer, CrossEncoder
from rank_bm25 import BM25Okapi
import numpy as np
from app.core.config import settings

logger = logging.getLogger(__name__)

QDRANT_PATH = "d:/test-vibe-codeing/Lifeline-AI/backend/qdrant_data"
COLLECTION_NAME = "lifeline_first_aid_knowledge"
CHUNKS_FILE = "d:/test-vibe-codeing/Lifeline-AI/knowledge_base/processed/chunks/ifrc_chunks.jsonl"
DEFAULT_MODEL_NAME = "BAAI/bge-small-en-v1.5"
CROSS_ENCODER_MODEL = "cross-encoder/ms-marco-MiniLM-L-6-v2"

DENSE_WEIGHT = 0.70
BM25_WEIGHT = 0.30
TOP_K_RETRIEVAL = 20 # Retrieve more to fuse and rerank
FINAL_TOP_K = 5

class HybridRetrievalService:
    def __init__(self):
        self.model_name = os.getenv("EMBEDDING_MODEL", DEFAULT_MODEL_NAME)
        logger.info(f"Initializing Hybrid Retrieval Service with dense model {self.model_name}")
        self.embedder = SentenceTransformer(self.model_name)
        self.cross_encoder = CrossEncoder(CROSS_ENCODER_MODEL)
        self.qdrant = QdrantClient(path=QDRANT_PATH)
        
        # Load BM25 index in-memory
        self.chunks = []
        self.chunk_id_to_chunk = {}
        self._load_chunks_for_bm25()
        
    def _load_chunks_for_bm25(self):
        try:
            with open(CHUNKS_FILE, 'r', encoding='utf-8') as f:
                for line in f:
                    c = json.loads(line)
                    self.chunks.append(c)
                    self.chunk_id_to_chunk[c['chunk_id']] = c
                    
            tokenized_corpus = [c['text'].lower().split(" ") for c in self.chunks]
            self.bm25 = BM25Okapi(tokenized_corpus)
            logger.info(f"Loaded {len(self.chunks)} chunks for BM25 in-memory index.")
        except Exception as e:
            logger.error(f"Failed to load chunks for BM25: {e}")
            self.chunks = []
            self.bm25 = None

    def retrieve(self, query: str, demographics: List[str] = None) -> List[Dict[str, Any]]:
        # 1. Query Qdrant for Dense vectors
        query_vector = self.embedder.encode(query).tolist()
        
        filter_conditions = None
        if demographics:
            # We want to match if ANY of the requested demographics is in the chunk's demographics list
            # Or if it's "general"
            conditions = []
            for demo in demographics:
                conditions.append(models.FieldCondition(key="demographics", match=models.MatchValue(value=demo)))
            conditions.append(models.FieldCondition(key="demographics", match=models.MatchValue(value="general")))
            filter_conditions = models.Filter(should=conditions)

        dense_results = self.qdrant.query_points(
            collection_name=COLLECTION_NAME,
            query=query_vector,
            query_filter=filter_conditions,
            limit=TOP_K_RETRIEVAL
        ).points
        
        # 2. Query BM25 for sparse scores
        tokenized_query = query.lower().split(" ")
        bm25_scores = self.bm25.get_scores(tokenized_query) if self.bm25 else [0] * len(self.chunks)
        
        # Map chunks to BM25 scores
        chunk_id_to_bm25 = {c['chunk_id']: score for c, score in zip(self.chunks, bm25_scores)}
        
        # 3. Fuse scores (combining top from Dense and top from BM25)
        # We need a candidate pool. We take TOP_K from dense, and we can also take TOP_K from BM25.
        # Then we compute fused scores for the union.
        candidate_ids = set([hit.id for hit in dense_results])
        
        if self.bm25:
            top_bm25_indices = np.argsort(bm25_scores)[::-1][:TOP_K_RETRIEVAL]
            for idx in top_bm25_indices:
                candidate_ids.add(self.chunks[idx]['chunk_id'])
                
        fused_candidates = []
        
        # Normalize scores (min-max normalization per retriever is standard, but simple weighted is asked)
        # Assuming Qdrant scores are cosine (0 to 1)
        # BM25 scores can be large, we'll normalize BM25 to 0-1 based on the candidate pool max
        bm25_candidate_scores = [chunk_id_to_bm25.get(cid, 0) for cid in candidate_ids]
        max_bm25 = max(bm25_candidate_scores) if bm25_candidate_scores else 1.0
        if max_bm25 == 0:
            max_bm25 = 1.0
            
        dense_map = {hit.id: hit.score for hit in dense_results}
        
        for cid in candidate_ids:
            d_score = dense_map.get(cid, 0.0)
            b_score = chunk_id_to_bm25.get(cid, 0.0) / max_bm25
            
            fused_score = (DENSE_WEIGHT * d_score) + (BM25_WEIGHT * b_score)
            
            chunk_data = self.chunk_id_to_chunk.get(cid)
            if chunk_data:
                # Apply filter manually if it came from BM25 and not Dense
                if demographics:
                    c_demos = chunk_data.get("demographics", ["general"])
                    if not any(d in c_demos for d in demographics) and "general" not in c_demos:
                        continue # Skip this candidate due to demographic filter
                        
                fused_candidates.append({
                    "chunk_id": cid,
                    "payload": chunk_data,
                    "fused_score": fused_score
                })
                
        # 4. Sort by fused score and take top K for reranking
        fused_candidates.sort(key=lambda x: x["fused_score"], reverse=True)
        top_fused = fused_candidates[:TOP_K_RETRIEVAL]
        
        if not top_fused:
            return []
            
        # 5. Rerank using CrossEncoder
        cross_encoder_pairs = [[query, c["payload"]["text"]] for c in top_fused]
        rerank_scores = self.cross_encoder.predict(cross_encoder_pairs)
        
        for i, c in enumerate(top_fused):
            c["rerank_score"] = float(rerank_scores[i])
            c["score"] = c["rerank_score"] # Expose final score as 'score'
            
        top_fused.sort(key=lambda x: x["rerank_score"], reverse=True)
        
        return top_fused[:FINAL_TOP_K]

_hybrid_service = None

def get_hybrid_service() -> HybridRetrievalService:
    global _hybrid_service
    if _hybrid_service is None:
        _hybrid_service = HybridRetrievalService()
    return _hybrid_service
