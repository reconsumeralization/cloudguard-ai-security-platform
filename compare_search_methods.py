#!/usr/bin/env python3
"""
CloudGuard AI - Search Method Comparison Utilities

This script provides a lightweight way to compare keyword, semantic, and hybrid
search strategies used throughout the research integration storyline. It runs
completely offline by default using a bundled dataset, and only attempts to
query Elasticsearch when a host is explicitly provided and the optional
dependency is installed.
"""

from __future__ import annotations

import argparse
import json
import math
import statistics
import time
from dataclasses import dataclass, field
from pathlib import Path
from typing import Dict, Iterable, List, Optional, Sequence, Tuple

try:  # pragma: no cover - optional dependency
    from elasticsearch import Elasticsearch  # type: ignore[import-not-found]
except ImportError:  # pragma: no cover
    Elasticsearch = None  # type: ignore[assignment]


DEFAULT_DATASET = [
    {
        "id": "doc-001",
        "title": "Vertex AI policy misconfiguration",
        "content": (
            "Misconfigured Vertex AI instance allowed unauthenticated model "
            "invocations and leaked environment variables with API tokens."
        ),
        "tags": ["vertex-ai", "misconfiguration", "tokens"],
    },
    {
        "id": "doc-002",
        "title": "BigQuery dataset exposure",
        "content": (
            "Public BigQuery dataset contained customer PII including billing "
            "records and support transcripts. Immediate access revocation "
            "required alongside audit logging."
        ),
        "tags": ["bigquery", "data-leak", "pii"],
    },
    {
        "id": "doc-003",
        "title": "Elastic + Google Cloud RAG showcase",
        "content": (
            "Hybrid search experiment combining Elastic BM25 ranking with "
            "Vertex AI embeddings to power conversational security analytics."
        ),
        "tags": ["elastic", "rag", "vertex-ai"],
    },
]


@dataclass
class SearchDocument:
    doc_id: str
    title: str
    content: str
    tags: Sequence[str] = field(default_factory=list)

    @property
    def tokenised(self) -> List[str]:
        tokens = (self.title + " " + self.content).lower().split()
        return [token.strip(".,!?:;") for token in tokens]


@dataclass
class SearchResult:
    method: str
    query: str
    matched_ids: List[str]
    elapsed_ms: float


class SearchComparator:
    """Compare keyword, semantic, hybrid, and optional Elastic search."""

    def __init__(
        self,
        dataset_path: Optional[Path] = None,
        elastic_host: Optional[str] = None,
        elastic_index: str = "cloudguard-documents",
    ) -> None:
        self.documents = self._load_documents(dataset_path)
        self.elastic_host = elastic_host or ""
        self.elastic_index = elastic_index
        self.elastic_client = self._configure_elastic_client()

    @staticmethod
    def _load_documents(dataset_path: Optional[Path]) -> List[SearchDocument]:
        if dataset_path and dataset_path.exists():
            try:
                data = json.loads(dataset_path.read_text(encoding="utf-8"))
            except json.JSONDecodeError as exc:  # pragma: no cover - invalid file
                raise RuntimeError(
                    f"Failed to parse dataset at {dataset_path}"
                ) from exc
        else:
            data = DEFAULT_DATASET

        return [
            SearchDocument(
                doc_id=item["id"],
                title=item.get("title", ""),
                content=item.get("content", ""),
                tags=item.get("tags", []),
            )
            for item in data
        ]

    def _configure_elastic_client(self) -> Optional[Elasticsearch]:
        if not self.elastic_host or Elasticsearch is None:
            return None

        try:  # pragma: no cover - network interaction
            client = Elasticsearch(self.elastic_host)
            if client.ping():
                return client
        except Exception:
            return None
        return None

    def keyword_search(self, query: str) -> SearchResult:
        tokens = query.lower().split()
        start = time.perf_counter()
        scores: List[Tuple[str, float]] = []

        for document in self.documents:
            tokenised = document.tokenised
            score = sum(tokenised.count(token) for token in tokens)
            if score > 0:
                scores.append((document.doc_id, float(score)))

        scores.sort(key=lambda item: item[1], reverse=True)
        elapsed_ms = (time.perf_counter() - start) * 1000
        return SearchResult(
            method="keyword",
            query=query,
            matched_ids=[doc_id for doc_id, _ in scores],
            elapsed_ms=elapsed_ms,
        )

    def semantic_search(self, query: str) -> SearchResult:
        start = time.perf_counter()
        query_vector = self._to_vector(query)
        scored: List[Tuple[str, float]] = []

        for document in self.documents:
            doc_vector = self._to_vector(" ".join(document.tags))
            similarity = self._cosine_similarity(query_vector, doc_vector)
            if similarity > 0:
                scored.append((document.doc_id, similarity))

        scored.sort(key=lambda item: item[1], reverse=True)
        elapsed_ms = (time.perf_counter() - start) * 1000
        return SearchResult(
            method="semantic",
            query=query,
            matched_ids=[doc_id for doc_id, _ in scored],
            elapsed_ms=elapsed_ms,
        )

    def hybrid_search(self, query: str) -> SearchResult:
        keyword = self.keyword_search(query)
        semantic = self.semantic_search(query)
        weights = {"keyword": 0.6, "semantic": 0.4}

        combined: Dict[str, float] = {}
        for rank, doc_id in enumerate(keyword.matched_ids):
            combined[doc_id] = combined.get(doc_id, 0.0) + weights["keyword"] / (
                rank + 1
            )
        for rank, doc_id in enumerate(semantic.matched_ids):
            combined[doc_id] = combined.get(doc_id, 0.0) + weights["semantic"] / (
                rank + 1
            )

        blended = sorted(combined.items(), key=lambda item: item[1], reverse=True)
        elapsed_ms = statistics.mean(
            [max(keyword.elapsed_ms, 0.001), max(semantic.elapsed_ms, 0.001)]
        )
        return SearchResult(
            method="hybrid",
            query=query,
            matched_ids=[doc_id for doc_id, _ in blended],
            elapsed_ms=elapsed_ms,
        )

    def elastic_search(self, query: str) -> Optional[SearchResult]:
        if not self.elastic_client:
            return None

        start = time.perf_counter()
        try:  # pragma: no cover - network interaction
            response = self.elastic_client.search(
                index=self.elastic_index,
                query={"multi_match": {"query": query, "fields": ["title", "content"]}},
                size=10,
            )
            hits = response.get("hits", {}).get("hits", [])
            matched_ids = [hit["_id"] for hit in hits]
        except Exception:
            return None

        elapsed_ms = (time.perf_counter() - start) * 1000
        return SearchResult(
            method="elastic",
            query=query,
            matched_ids=matched_ids,
            elapsed_ms=elapsed_ms,
        )

    def compare(self, query: str) -> List[SearchResult]:
        results = [
            self.keyword_search(query),
            self.semantic_search(query),
            self.hybrid_search(query),
        ]
        elastic_result = self.elastic_search(query)
        if elastic_result:
            results.append(elastic_result)
        return results

    @staticmethod
    def _to_vector(text: str) -> Dict[str, float]:
        vector: Dict[str, float] = {}
        for token in text.lower().split():
            vector[token] = vector.get(token, 0.0) + 1.0
        return vector

    @staticmethod
    def _cosine_similarity(lhs: Dict[str, float], rhs: Dict[str, float]) -> float:
        if not lhs or not rhs:
            return 0.0

        intersection = set(lhs.keys()) & set(rhs.keys())
        numerator = sum(lhs[token] * rhs[token] for token in intersection)
        lhs_magnitude = math.sqrt(sum(value * value for value in lhs.values()))
        rhs_magnitude = math.sqrt(sum(value * value for value in rhs.values()))
        if lhs_magnitude == 0 or rhs_magnitude == 0:
            return 0.0
        return numerator / (lhs_magnitude * rhs_magnitude)


def _format_report(results: Iterable[SearchResult]) -> str:
    lines = ["", "=== Search Comparison Report ==="]
    for result in results:
        matches = ", ".join(result.matched_ids) or "No matches"
        lines.append(
            f"- {result.method.title():<8} | matches: {matches:<40} | "
            f"elapsed: {result.elapsed_ms:.2f} ms"
        )
    return "\n".join(lines)


def _parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Compare search strategies used in the CloudGuard AI demos."
    )
    parser.add_argument("query", help="Search query to evaluate.")
    parser.add_argument(
        "--dataset",
        type=Path,
        help="Optional JSON dataset containing documents to search.",
    )
    parser.add_argument(
        "--elastic-host",
        dest="elastic_host",
        help="Elasticsearch connection string, for example: http://localhost:9200.",
    )
    parser.add_argument(
        "--elastic-index",
        default="cloudguard-documents",
        help="Index name to query when Elasticsearch is available.",
    )
    return parser.parse_args()


def main() -> None:
    args = _parse_args()
    comparator = SearchComparator(
        dataset_path=args.dataset,
        elastic_host=args.elastic_host,
        elastic_index=args.elastic_index,
    )
    results = comparator.compare(args.query)
    print(_format_report(results))


if __name__ == "__main__":
    main()
