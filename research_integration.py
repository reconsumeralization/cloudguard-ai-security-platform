#!/usr/bin/env python3
"""
CloudGuard AI - Research Integration Workflow

Coordinates the research experiment pipeline described in the docs by
orchestrating the offline heuristics with optional Elasticsearch augmentation.
"""

from __future__ import annotations

import argparse
import json
from dataclasses import dataclass, field
from pathlib import Path
from typing import Dict, Iterable, List, Optional

from compare_search_methods import (  # type: ignore[import-not-found]
    SearchComparator,
    SearchResult,
)

try:  # pragma: no cover - optional dependency
    from enhanced_elastic_integration import (  # type: ignore[import-not-found]
        ElasticIntegration,
        bootstrap_index,
    )
except ImportError:  # pragma: no cover
    ElasticIntegration = None  # type: ignore[assignment]
    bootstrap_index = None  # type: ignore[assignment]


@dataclass
class ResearchFinding:
    query: str
    best_method: str
    overlap_score: float
    notes: str = ""


@dataclass
class ResearchSummary:
    findings: List[ResearchFinding] = field(default_factory=list)
    offline_only: bool = False

    def to_dict(self) -> Dict[str, object]:
        return {
            "offline_only": self.offline_only,
            "findings": [
                {
                    "query": finding.query,
                    "best_method": finding.best_method,
                    "overlap_score": round(finding.overlap_score, 3),
                    "notes": finding.notes,
                }
                for finding in self.findings
            ],
        }


class ResearchPipeline:
    def __init__(
        self,
        dataset: Optional[Path] = None,
        elastic_host: Optional[str] = None,
        elastic_index: str = "cloudguard-documents",
    ) -> None:
        self.dataset = dataset
        self.elastic_host = elastic_host
        self.elastic_index = elastic_index
        self.elastic_integration = self._configure_elastic()
        self.comparator = SearchComparator(
            dataset_path=dataset,
            elastic_host=elastic_host,
            elastic_index=elastic_index,
        )

    def _configure_elastic(self) -> Optional[ElasticIntegration]:
        if not self.elastic_host or bootstrap_index is None:
            return None
        return bootstrap_index(
            host=self.elastic_host,
            dataset=self.dataset,
            index_name=self.elastic_index,
            recreate_index=False,
        )

    def run(self, queries: Iterable[str]) -> ResearchSummary:
        summary = ResearchSummary(offline_only=self.elastic_integration is None)
        for query in queries:
            results = self.comparator.compare(query)
            finding = self._evaluate_results(results)
            summary.findings.append(finding)
        return summary

    def _evaluate_results(self, results: List[SearchResult]) -> ResearchFinding:
        if not results:
            return ResearchFinding(query="", best_method="none", overlap_score=0.0)

        baseline = results[0]
        best = baseline
        best_score = -1.0

        for result in results:
            overlap = self._compute_overlap(baseline, result)
            latency_penalty = max(result.elapsed_ms, 1.0)
            score = overlap / latency_penalty
            if score > best_score:
                best_score = score
                best = result

        if best.method == "elastic":
            notes = "Elastic response included in comparison."
        elif self.elastic_integration is None:
            notes = "Elastic cluster unavailable; using offline heuristics."
        else:
            notes = "Elastic comparison skipped for this query."

        return ResearchFinding(
            query=best.query,
            best_method=best.method,
            overlap_score=best_score,
            notes=notes,
        )

    @staticmethod
    def _compute_overlap(lhs: SearchResult, rhs: SearchResult) -> float:
        lhs_set = set(lhs.matched_ids)
        rhs_set = set(rhs.matched_ids)
        if not lhs_set and not rhs_set:
            return 1.0
        union = len(lhs_set | rhs_set)
        if union == 0:
            return 0.0
        intersection = len(lhs_set & rhs_set)
        return intersection / union


def _parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Run the CloudGuard AI research integration experiment."
    )
    parser.add_argument(
        "--dataset",
        type=Path,
        help="Optional JSON dataset compatible with compare_search_methods.py.",
    )
    parser.add_argument(
        "--elastic-host",
        help="Optional Elasticsearch connection string (for example http://localhost:9200).",
    )
    parser.add_argument(
        "--elastic-index",
        default="cloudguard-documents",
        help="Index to query when Elasticsearch is available.",
    )
    parser.add_argument(
        "--queries",
        nargs="+",
        required=True,
        help="Queries to evaluate. Provide at least one string.",
    )
    parser.add_argument(
        "--export",
        type=Path,
        help="Optional path to persist the experiment summary as JSON.",
    )
    return parser.parse_args()


def main() -> None:
    args = _parse_args()
    pipeline = ResearchPipeline(
        dataset=args.dataset,
        elastic_host=args.elastic_host,
        elastic_index=args.elastic_index,
    )
    summary = pipeline.run(args.queries)

    if args.export:
        args.export.write_text(
            json.dumps(summary.to_dict(), indent=2),
            encoding="utf-8",
        )
        print(f"[research] Summary exported to {args.export}")
    else:
        print(json.dumps(summary.to_dict(), indent=2))


if __name__ == "__main__":
    main()
