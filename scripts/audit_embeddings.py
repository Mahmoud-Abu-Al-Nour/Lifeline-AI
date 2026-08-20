import os
from sentence_transformers import SentenceTransformer
import torch

MODEL_NAME = os.getenv("EMBEDDING_MODEL", "BAAI/bge-small-en-v1.5")

def audit_embeddings():
    print(f"Loading embedding model: {MODEL_NAME}")
    try:
        model = SentenceTransformer(MODEL_NAME)
        local_model_status = "SUCCESS (Loaded locally via sentence-transformers)"
    except Exception as e:
        print(f"Failed to load model: {e}")
        return

    test_sentence = "This is a test sentence for checking the embedding."
    embedding = model.encode(test_sentence, convert_to_tensor=True)
    
    device_used = embedding.device
    vector_shape = embedding.shape
    vector_dim = embedding.shape[0]

    print("--- EMBEDDINGS AUDIT ---")
    print(f"MODEL: {MODEL_NAME}")
    print(f"VECTOR SHAPE: {list(vector_shape)}")
    print(f"VECTOR DIMENSION: {vector_dim}")
    print(f"DEVICE: {device_used}")
    print(f"LOCAL_MODEL_STATUS: {local_model_status}")

if __name__ == "__main__":
    audit_embeddings()
