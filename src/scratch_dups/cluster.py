#!/usr/bin/env python3
# -*- coding: utf-8 -*-
# forked from davidrol6/duplicatescripts-scratch @davidrol6
# GitHub: @felipsandoval

from collections import Counter
from typing import Any, Dict, List, Optional

from .stats import json2dna


def levenshtein_distance(a: str, b: str) -> int:
    """Compute Levenshtein edit distance between two strings (pure Python)."""
    if a == b:
        return 0
    if not a:
        return len(b)
    if not b:
        return len(a)
    if len(a) < len(b):
        a, b = b, a

    previous = list(range(len(b) + 1))
    for i, char_a in enumerate(a, start=1):
        current = [i]
        for j, char_b in enumerate(b, start=1):
            insert_cost = current[j - 1] + 1
            delete_cost = previous[j] + 1
            replace_cost = previous[j - 1] + (char_a != char_b)
            current.append(min(insert_cost, delete_cost, replace_cost))
        previous = current
    return previous[-1]


def compute_clusters(
    duplicates: List[List[str]],
    blocks_dict: Optional[Dict[str, str]] = None,
    damping: float = 0.75,
    random_state: int = 42,
) -> Dict[str, Any]:
    """Group similar duplicate scripts using Affinity Propagation over Levenshtein distance."""
    scripts, _ = json2dna(duplicates, blocks_dict=blocks_dict)
    if not scripts:
        return {"available": True, "clusters": []}

    counts = Counter(scripts)
    unique_scripts = sorted(counts.keys())

    if len(unique_scripts) == 1:
        only = unique_scripts[0]
        return {
            "available": True,
            "clusters": [
                {
                    "cluster_id": 0,
                    "total_count": counts[only],
                    "exemplar": only,
                    "members": [{"pattern": only, "count": counts[only]}],
                }
            ],
        }

    try:
        import numpy as np
        from sklearn.cluster import AffinityPropagation
    except ImportError:
        return {
            "available": False,
            "reason": "Optional dependencies 'numpy' and 'scikit-learn' are not installed. "
            "Install with: pip install 'scratch-dups[clustering]'",
            "clusters": [],
        }

    words = np.asarray(unique_scripts)
    lev_similarity = -1 * np.array(
        [[levenshtein_distance(w1, w2) for w1 in words] for w2 in words]
    )

    affprop = AffinityPropagation(
        affinity="precomputed",
        damping=damping,
        random_state=random_state,
    )
    affprop.fit(lev_similarity)

    clusters: List[Dict[str, Any]] = []
    for cluster_id in np.unique(affprop.labels_):
        exemplar = str(words[affprop.cluster_centers_indices_[cluster_id]])
        members_arr = np.unique(words[np.nonzero(affprop.labels_ == cluster_id)])
        total_count = int(sum(counts[str(el)] for el in members_arr))
        members = [
            {"pattern": str(el), "count": int(counts[str(el)])}
            for el in members_arr
        ]
        clusters.append(
            {
                "cluster_id": int(cluster_id),
                "total_count": total_count,
                "exemplar": exemplar,
                "members": members,
            }
        )
    return {"available": True, "clusters": clusters}


def main(
    duplicates: List[List[str]],
    blocks_dict: Optional[Dict[str, str]] = None,
) -> Dict[str, Any]:
    """Compute and print duplicate script clusters."""
    result = compute_clusters(duplicates, blocks_dict=blocks_dict)
    if not result["available"]:
        print(f"[INFO] Clustering skipped: {result['reason']}")
        return result

    for cluster in result["clusters"]:
        cluster_str = ", ".join(
            f"{m['pattern']} ({m['count']})" for m in cluster["members"]
        )
        print(f"{cluster['total_count']} -- {cluster['exemplar']}: {cluster_str}")
    return result
