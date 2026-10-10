# ============================================================================
# backend/core/rag.py
# ============================================================================
"""
RAG System for RouteJudge.

This system retrieves similar past queries and their outcomes
to inform routing decisions.

How it works:
1. Store every query with its embedding
2. When a new query comes in, find the most similar past queries
3. Analyze which model worked best for those queries
4. Recommend that model
"""

import sqlite3
import numpy as np
from sentence_transformers import SentenceTransformer
from typing import List, Dict, Any, Optional
from datetime import datetime

class RAGSystem:
    """
    RAG System for RouteJudge.
    
    This system retrieves similar past queries and their outcomes
    to inform routing decisions.
    
    How it works:
    1. Store every query with its embedding
    2. When a new query comes in, find the most similar past queries
    3. Analyze which model worked best for those queries
    4. Recommend that model
    """
    
    def __init__(self, db_path: str = "leaderboard.db"):
        """
        Initialize the RAG system.
        
        Args:
            db_path: Path to the SQLite database
        """
        self.db_path = db_path
        
        # Load the embedding model (lightweight, runs locally)
        # all-MiniLM-L6-v2 is a small, fast model for text embeddings
        self.embedder = SentenceTransformer('all-MiniLM-L6-v2')
        
        # Initialize the database tables
        self.init_db()
        
        print("✅ RAG System initialized!")
        print(f"   Embedding model: all-MiniLM-L6-v2")
        print(f"   Embedding dimension: {self.embedder.get_sentence_embedding_dimension()}")
    
    def init_db(self) -> None:
        """
        Create the necessary tables if they don't exist.
        """
        conn = sqlite3.connect(self.db_path)
        c = conn.cursor()
        
        # Create query_history table (simplified for RouteJudge)
        c.execute("""
            CREATE TABLE IF NOT EXISTS query_history (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                query TEXT NOT NULL,
                difficulty TEXT NOT NULL,
                model_used TEXT,
                user_rating INTEGER,
                latency_ms REAL,
                estimated_cost REAL,
                timestamp TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        """)
        
        # Create query_embeddings table
        c.execute("""
            CREATE TABLE IF NOT EXISTS query_embeddings (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                query_id INTEGER,
                embedding BLOB,
                FOREIGN KEY (query_id) REFERENCES query_history(id)
            )
        """)
        
        # Create indexes for faster queries
        c.execute("""
            CREATE INDEX IF NOT EXISTS idx_query_history_timestamp 
            ON query_history(timestamp)
        """)
        
        c.execute("""
            CREATE INDEX IF NOT EXISTS idx_query_embeddings_query_id 
            ON query_embeddings(query_id)
        """)
        
        conn.commit()
        conn.close()
        print("✅ Database tables initialized for RAG")
    
    def embed_query(self, query: str) -> np.ndarray:
        """
        Convert a query to a vector embedding.
        
        Args:
            query: The text to embed
            
        Returns:
            numpy array: The embedding vector
        """
        return self.embedder.encode(query)
    
    def store_query_with_embedding(self, query: str, difficulty: str, 
                                   model_used: str, latency_ms: float = 0, 
                                   estimated_cost: float = 0) -> int:
        """
        Store a query and its embedding in the database.
        
        Args:
            query: The user's query
            difficulty: EASY, MEDIUM, or HARD
            model_used: Which model was used
            latency_ms: Response latency in milliseconds
            estimated_cost: Cost of the query
            
        Returns:
            int: The ID of the stored query
        """
        conn = sqlite3.connect(self.db_path)
        c = conn.cursor()
        
        # Insert into query_history
        c.execute("""
            INSERT INTO query_history 
            (query, difficulty, model_used, latency_ms, estimated_cost)
            VALUES (?, ?, ?, ?, ?)
        """, (query, difficulty, model_used, latency_ms, estimated_cost))
        
        query_id = c.lastrowid
        
        # Generate and store embedding
        embedding = self.embed_query(query)
        embedding_bytes = embedding.tobytes()
        
        c.execute("""
            INSERT INTO query_embeddings (query_id, embedding)
            VALUES (?, ?)
        """, (query_id, embedding_bytes))
        
        conn.commit()
        conn.close()

        return query_id

    def store_embedding(self, query_id: int, query: str) -> None:
        """
        Embed a query and store it against an *existing* query_history row.

        Use this instead of store_query_with_embedding when the caller
        (main.py's log_query) already inserted the query_history row —
        calling that method here too would insert a duplicate row.

        Args:
            query_id: The id of the already-inserted query_history row
            query: The user's query text to embed
        """
        conn = sqlite3.connect(self.db_path)
        c = conn.cursor()

        embedding = self.embed_query(query)
        embedding_bytes = embedding.tobytes()

        c.execute("""
            INSERT INTO query_embeddings (query_id, embedding)
            VALUES (?, ?)
        """, (query_id, embedding_bytes))

        conn.commit()
        conn.close()

    def find_similar_queries(self, query: str, limit: int = 5,
                            similarity_threshold: float = 0.5) -> List[Dict[str, Any]]:
        """
        Find the most similar past queries.
        
        Args:
            query: The new query to find matches for
            limit: Maximum number of results to return
            similarity_threshold: Minimum similarity score (0-1)
            
        Returns:
            List of similar queries with their metadata
        """
        # Embed the new query
        query_embedding = self.embed_query(query)
        
        conn = sqlite3.connect(self.db_path)
        c = conn.cursor()
        
        # Get all past queries with their embeddings
        c.execute("""
            SELECT 
                qh.id,
                qh.query,
                qh.difficulty,
                qh.model_used,
                qh.user_rating,
                qh.latency_ms,
                qh.estimated_cost,
                qe.embedding
            FROM query_history qh
            JOIN query_embeddings qe ON qh.id = qe.query_id
            ORDER BY qh.timestamp DESC
            LIMIT 500
        """)
        
        rows = c.fetchall()
        conn.close()
        
        if not rows:
            return []
        
        # Calculate similarity for each query
        similar = []
        
        for row in rows:
            embedding_bytes = row[7]
            embedding = np.frombuffer(embedding_bytes, dtype=np.float32)
            
            # Cosine similarity
            similarity = np.dot(query_embedding, embedding) / (
                np.linalg.norm(query_embedding) * np.linalg.norm(embedding)
            )
            
            # Only include if above threshold
            if similarity >= similarity_threshold:
                similar.append({
                    "id": row[0],
                    "query": row[1],
                    "difficulty": row[2],
                    "model_used": row[3],
                    "user_rating": row[4],  # None means not yet rated — kept distinct from an actual rating
                    "latency_ms": row[5] or 0,
                    "estimated_cost": row[6] or 0,
                    "similarity": float(similarity)
                })
        
        # Sort by similarity descending
        similar.sort(key=lambda x: x["similarity"], reverse=True)
        
        return similar[:limit]
    
    def get_best_model_for_query(self, query: str) -> Optional[Dict[str, Any]]:
        """
        Find the best model for a query based on similar past queries.
        
        Args:
            query: The new query to find a model for
            
        Returns:
            Dict with the best model and supporting data, or None if no similar queries
        """
        # Find similar queries
        similar = self.find_similar_queries(query, limit=5, similarity_threshold=0.5)
        
        if not similar:
            return None
        
        # Analyze which model performed best — only queries with an actual
        # user rating carry a signal; an unrated query says nothing about
        # whether its model performed well.
        rated = [q for q in similar if q["user_rating"] is not None]

        if not rated:
            return None

        model_stats = {}

        for q in rated:
            model = q["model_used"]
            rating = q["user_rating"]

            if model not in model_stats:
                model_stats[model] = {
                    "total": 0,
                    "rating_sum": 0,
                    "total_cost": 0
                }
            
            model_stats[model]["total"] += 1
            model_stats[model]["rating_sum"] += rating
            model_stats[model]["total_cost"] += q["estimated_cost"]
        
        # Calculate scores
        best_model = None
        best_score = -1
        
        for model, stats in model_stats.items():
            # Rating score (0-1)
            avg_rating = stats["rating_sum"] / stats["total"]
            rating_score = avg_rating / 5
            
            # Cost score (lower is better, normalized to 0-1)
            avg_cost = stats["total_cost"] / stats["total"]
            cost_score = 1 - min(avg_cost / 0.01, 1)
            
            # Combined score: 70% rating, 30% cost
            score = (rating_score * 0.7) + (cost_score * 0.3)
            
            if score > best_score:
                best_score = score
                best_model = {
                    "model": model,
                    "score": score,
                    "avg_rating": avg_rating,
                    "avg_cost": avg_cost,
                    "similar_queries_used": stats["total"],
                    "confidence": min(score * 1.2, 1.0)
                }
        
        return best_model
    
    def update_rating(self, query_id: int, rating: int) -> bool:
        """
        Update the user rating for a query.
        
        Args:
            query_id: ID of the query
            rating: 1-5 rating
            
        Returns:
            bool: True if successful, False otherwise
        """
        try:
            conn = sqlite3.connect(self.db_path)
            c = conn.cursor()
            
            c.execute("""
                UPDATE query_history
                SET user_rating = ?
                WHERE id = ?
            """, (rating, query_id))
            
            conn.commit()
            conn.close()
            return True
            
        except Exception as e:
            print(f"❌ Error updating rating: {e}")
            return False
    
    def get_stats(self) -> Dict[str, Any]:
        """
        Get statistics about the RAG system.
        
        Returns:
            Dict with counts and metrics
        """
        conn = sqlite3.connect(self.db_path)
        c = conn.cursor()
        
        # Total queries
        total = c.execute("SELECT COUNT(*) FROM query_history").fetchone()[0]
        
        # Total embeddings
        embeddings = c.execute("SELECT COUNT(*) FROM query_embeddings").fetchone()[0]
        
        # Queries with ratings
        rated = c.execute(
            "SELECT COUNT(*) FROM query_history WHERE user_rating IS NOT NULL"
        ).fetchone()[0]
        
        # Average rating
        avg_rating = c.execute(
            "SELECT AVG(user_rating) FROM query_history WHERE user_rating IS NOT NULL"
        ).fetchone()[0]
        
        conn.close()
        
        return {
            "total_queries": total,
            "total_embeddings": embeddings,
            "rated_queries": rated,
            "avg_user_rating": avg_rating or 0,
            "embedding_model": "all-MiniLM-L6-v2",
            "embedding_dimension": 384
        }