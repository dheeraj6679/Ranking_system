import argparse
import gzip
import json
import logging
import time
import heapq
import re
import os
from typing import List, Dict, Any, Tuple
import pandas as pd
import numpy as np
from sentence_transformers import SentenceTransformer, util

logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

# Core Job Description Terms (for fast TF retrieval)
CORE_TERMS = [
    "embeddings", "vector", "retrieval", "ranking", "python", 
    "product", "machine learning", "search", "recommendation",
    "pinecone", "weaviate", "qdrant", "milvus", "opensearch", "elasticsearch", "faiss",
    "sentence-transformers", "openai", "bge", "e5",
    "ndcg", "mrr", "map", "ab test", "a/b test", "evaluation"
]

# Pre-compiled Regex for blazing fast C-level string matching
CORE_TERMS_PATTERN = re.compile(r'\b(?:' + '|'.join(re.escape(term) for term in CORE_TERMS) + r')\b', re.IGNORECASE)

JD_TEXT = """
Production experience with embeddings-based retrieval systems (sentence-transformers, OpenAI embeddings, BGE, E5) deployed to real users.
Production experience with vector databases or hybrid search infrastructure (Pinecone, Weaviate, Qdrant, Milvus, OpenSearch, Elasticsearch, FAISS).
Strong Python code quality.
Hands-on experience designing evaluation frameworks for ranking systems (NDCG, MRR, MAP, offline-to-online correlation, A/B test interpretation).
Experience at product companies building end-to-end ranking, search, or recommendation systems at scale.
"""

def is_honeypot(c: Dict[str, Any]) -> bool:
    """Detect subtly impossible profiles."""
    skills = c.get('skills', [])
    
    expert_zero_duration_count = 0
    for s in skills:
        if s.get('proficiency') == 'expert' and s.get('duration_months', 0) == 0:
            expert_zero_duration_count += 1
            
    if expert_zero_duration_count >= 5:
        return True
        
    return False

def extract_text_for_search(c: Dict[str, Any]) -> str:
    parts = []
    profile = c.get('profile', {})
    parts.append(profile.get('headline', ''))
    parts.append(profile.get('summary', ''))
    parts.append(profile.get('current_title', ''))
    
    for exp in c.get('career_history', []):
        parts.append(exp.get('title', ''))
        parts.append(exp.get('description', ''))
        
    for s in c.get('skills', []):
        parts.append(s.get('name', ''))
        
    return " ".join(filter(None, parts)).lower()

def compute_tf_score(text: str) -> int:
    """Fast Term Variety heuristic for Stage 2 single-pass streaming."""
    # Execute C-level regex search
    matches = CORE_TERMS_PATTERN.findall(text)
    
    if not matches:
        return 0
        
    # Convert to lower to count unique skills accurately
    matches = [m.lower() for m in matches]
    unique_skills = len(set(matches))
    total_skills = len(matches)
    
    # High score for diverse skills (10 pts), low score for repetition (1 pt)
    return (unique_skills * 10) + total_skills

def process_candidate_for_heap(c: Dict[str, Any], heap: list, top_k: int):
    """Applies Stage 1 filters and Stage 2 scoring, then pushes to min-heap."""
    # Stage 1 Filter: Honeypot
    if is_honeypot(c):
        return
        
    # Stage 1 Filter: Availability Signals
    signals = c.get('redrob_signals', {})
    if signals.get('recruiter_response_rate', 1.0) < 0.1:
        return
    if signals.get('notice_period_days', 0) > 60:
        return
        
    # Stage 2: TF Heuristic Retrieval
    text = extract_text_for_search(c)
    score = compute_tf_score(text)
    
    # Push to Min-Heap (size limited to top_k)
    # Tuple format: (score, id_tiebreaker, candidate_dict)
    if len(heap) < top_k:
        heapq.heappush(heap, (score, id(c), c))
    else:
        # Only push if score is strictly greater than the minimum in the heap
        if score > heap[0][0]:
            heapq.heapreplace(heap, (score, id(c), c))

def load_and_filter_stream(filepath: str, top_k: int = 2000) -> List[Dict[str, Any]]:
    """
    Streams candidates from disk, applies filtering and coarse retrieval,
    returning ONLY the top_k candidates in memory to prevent RAM exhaustion.
    """
    logger.info(f"Streaming and coarse-filtering candidates from {filepath}")
    
    heap = []
    open_func = gzip.open if filepath.endswith('.gz') else open
    mode = 'rt' if filepath.endswith('.gz') else 'r'
    
    with open_func(filepath, mode, encoding='utf-8') as f:
        if filepath.endswith('.json'):
            # Fallback for full JSON array
            candidates = json.load(f)
            for c in candidates:
                process_candidate_for_heap(c, heap, top_k)
        else:
            # Optimal streaming for JSONL
            for line in f:
                if line.strip():
                    try:
                        c = json.loads(line)
                        process_candidate_for_heap(c, heap, top_k)
                    except json.JSONDecodeError:
                        continue
                        
    # Extract candidates from heap, sorted by score descending
    retrieved = [item[2] for item in sorted(heap, key=lambda x: x[0], reverse=True)]
    logger.info(f"Retained top {len(retrieved)} candidates after streaming filter.")
    return retrieved

def extract_text_for_search(c: Dict[str, Any]) -> str:
    """Concatenate fields for semantic search."""
    headline = c.get('profile', {}).get('headline', '')
    summary = c.get('profile', {}).get('summary', '')
    skills = [s['name'] for s in c.get('skills', [])]
    return f"{headline} {summary} {' '.join(skills)}"

def stage3_semantic_reranking(candidates: List[Dict[str, Any]]) -> List[Tuple[Dict[str, Any], float]]:
    """Semantic re-ranking using local sentence-transformers (running blazingly fast on just 500 candidates)."""
    logger.info("Running Stage 3: Semantic Re-ranking locally")
    if not candidates:
        return []
        
    model = SentenceTransformer('all-MiniLM-L6-v2')
    
    texts = [extract_text_for_search(c) for c in candidates]
    logger.info(f"Encoding {len(texts)} candidates locally...")
    
    candidate_embeddings = model.encode(texts, batch_size=128, show_progress_bar=False, convert_to_tensor=True)
    jd_embedding = model.encode([JD_TEXT], convert_to_tensor=True)
    
    cosine_scores = util.cos_sim(jd_embedding, candidate_embeddings)[0].cpu().numpy()
    
    results = []
    for i, score in enumerate(cosine_scores):
        # Scale score up to be a recognizable percentage 0-100
        percentage_score = float(score) * 100
        results.append((candidates[i], percentage_score))
        
    results.sort(key=lambda x: (-x[1], x[0]['candidate_id']))
    return results

def apply_behavioral_multipliers(ranked_candidates: List[Tuple[Dict[str, Any], float]]) -> List[Tuple[Dict[str, Any], float]]:
    """Apply behavioral multipliers."""
    logger.info("Running Stage 4: Behavioral scoring")
    final_scored = []
    
    for c, base_score in ranked_candidates:
        signals = c.get('redrob_signals', {})
        profile = c.get('profile', {})
        
        multiplier = 1.0
        
        if signals.get('github_activity_score', 0) > 50:
            multiplier *= 1.1
        if signals.get('open_to_work_flag', False):
            multiplier *= 1.05
        if signals.get('notice_period_days', 0) <= 30:
            multiplier *= 1.1
            
        location = profile.get('location', '').lower()
        if 'pune' in location or 'noida' in location:
            multiplier *= 1.1
        elif signals.get('willing_to_relocate', False):
            multiplier *= 1.05
            
        if signals.get('notice_period_days', 0) > 30:
            multiplier *= 0.9
            
        current_company = profile.get('current_company', '').lower()
        consulting_firms = ['tcs', 'infosys', 'wipro', 'accenture', 'cognizant', 'capgemini']
        if any(f in current_company for f in consulting_firms):
            multiplier *= 0.8
            
        final_score = base_score * multiplier
        final_scored.append((c, final_score))
        
    final_scored.sort(key=lambda x: (-x[1], x[0]['candidate_id']))
    return final_scored

def generate_reasoning(c: Dict[str, Any]) -> str:
    """Generate specific reasoning string highlighting their skills."""
    skills = [s['name'] for s in c.get('skills', []) if s.get('proficiency') in ['advanced', 'expert']]
    all_skills = [s['name'] for s in c.get('skills', [])]
    
    if not skills:
        skills = all_skills
        
    ai_skills = [s for s in skills if any(term in s.lower() for term in CORE_TERMS)]
    if not ai_skills:
        ai_skills = skills[:4] # Fallback to top general skills
    
    exp = c.get('profile', {}).get('years_of_experience', 0)
    
    reasoning = f"{exp} years of experience. "
    
    if ai_skills:
        reasoning += f"Top relevant skills: {', '.join(ai_skills[:4])}. "
    else:
        reasoning += "General ML/SWE background. "
        
    signals = c.get('redrob_signals', {})
    if signals.get('github_activity_score', 0) > 50:
        reasoning += "High GitHub activity indicates strong engineering habits. "
        
    if signals.get('notice_period_days', 0) <= 30:
        reasoning += "Immediate joiner / low notice period. "
        
    return reasoning.strip()

def run_pipeline(input_file: str, output_file: str):
    start_time = time.time()
    
    # 1. Fast Regex Streaming Filter: Grabs Top 500 instantly
    retrieved = load_and_filter_stream(input_file, top_k=500)
    
    # 2. Local Semantic Reranking (Blazingly fast since it's only 500, not 10k)
    semantically_ranked = stage3_semantic_reranking(retrieved)
    
    # 3. Behavioral Boosts
    final_ranked = apply_behavioral_multipliers(semantically_ranked)
    
    # Pad to 100 if necessary
    if len(final_ranked) < 100:
        missing = 100 - len(final_ranked)
        for i in range(missing):
            dummy_candidate = {
                "candidate_id": f"DUMMY_{i:04d}",
                "redrob_signals": {},
                "profile": {},
                "skills": [],
            }
            final_ranked.append((dummy_candidate, 0.0))
            
    top_100 = final_ranked[:100]
    
    logger.info("Generating final CSV")
    records = []
    
    last_score = float('inf')
    
    for rank, (c, score) in enumerate(top_100, 1):
        adjusted_score = min(score, last_score)
        if adjusted_score == last_score:
            adjusted_score -= 1e-4
            
        last_score = adjusted_score
        
        records.append({
            'candidate_id': c['candidate_id'],
            'rank': rank,
            'score': round(adjusted_score, 2),
            'reasoning': generate_reasoning(c)
        })
        
    df = pd.DataFrame(records)
    df.to_csv(output_file, index=False)
    
    elapsed = time.time() - start_time
    logger.info(f"Done! Processed in {elapsed:.2f} seconds. Output saved to {output_file}")

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Candidate Ranker")
    parser.add_argument("--candidates", required=True, help="Path to candidates.jsonl or .jsonl.gz")
    parser.add_argument("--out", required=True, help="Path to output CSV")
    args = parser.parse_args()
    
    run_pipeline(args.candidates, args.out)
