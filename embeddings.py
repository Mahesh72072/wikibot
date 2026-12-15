import numpy as np
from model2vec import StaticModel

# Load the model ONCE when the server starts (about 2 seconds), not on every question.
# The first time, it downloads about 125 MB from Hugging Face; after that it's cached.
MODEL_NAME = "minishlab/potion-retrieval-32M"
model = StaticModel.from_pretrained(MODEL_NAME)


def semantic_scores(query, texts):
    """How close in MEANING is each text to the query? (cosine similarity)"""
    vectors = model.encode(texts)            # one vector per passage
    query_vector = model.encode([query])[0]  # one vector for the question

    # cosine similarity = dot product / (length of A x length of B)
    dot_products = vectors @ query_vector
    lengths = np.linalg.norm(vectors, axis=1) * np.linalg.norm(query_vector)
    return dot_products / (lengths + 1e-9)   # tiny number avoids dividing by zero