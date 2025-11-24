from sentence_transformers import SentenceTransformer
import numpy as np
import faiss
import os

MODEL = SentenceTransformer("all-MiniLM-L6-v2")
INDEX_FILE = "tasks.index"

def embed_task(task):
    """Embed a task into a vector."""
    text = f"{task.get('name','')} {task.get('description','')} {' '.join(task.get('tags',[]))}"
    return MODEL.encode(text).astype("float32")

def build_index(tasks):
    """Rbuild the FAISS index from tasks."""
    if not tasks:
        return
    vectors = np.array([embed_task(t) for t in tasks], dtype='float32')
    dim = vectors.shape[1]
    index = faiss.IndexFlatL2(dim)
    index.add(vectors)
    faiss.write_index(index, INDEX_FILE)

def search_similar(tasks, query, k=5):
    """Search for similar tasks given a query."""
    if not os.path.exists(INDEX_FILE) or not tasks:
        return []

    q_vec = MODEL.encode(query).astype('float32')
    index = faiss.read_index(INDEX_FILE)
    distances, indices = index.search(np.array([q_vec]), k)
    result = []
    for idx in indices[0]:
        if idx < len(tasks):
            result.append(tasks[idx])
    return result
