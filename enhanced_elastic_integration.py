#!/usr/bin/env python3
"""
CloudGuard AI - Enhanced Elastic Integration Helpers

Utility wrapper around Elasticsearch with graceful fallbacks so that the demo
flows remain executable even when the optional dependency or live cluster is
unavailable.
"""

from __future__ import annotations

import json
import logging
from dataclasses import dataclass, field
from pathlib import Path
from typing import Dict, Iterable, List, Optional

try:  # pragma: no cover - optional dependency
    from elasticsearch import Elasticsearch  # type: ignore[import-not-found]
    from elasticsearch.helpers import bulk  # type: ignore[import-not-found]
except ImportError:  # pragma: no cover
    Elasticsearch = None  # type: ignore[assignment]
    bulk = None  # type: ignore[assignment]

LOGGER = logging.getLogger("cloudguard.elastic")
if not LOGGER.handlers:
    handler = logging.StreamHandler()
    formatter = logging.Formatter("[%(levelname)s] %(message)s")
    handler.setFormatter(formatter)
    LOGGER.addHandler(handler)
LOGGER.setLevel(logging.INFO)


@dataclass
class ElasticDocument:
    doc_id: str
    title: str
    content: str
    tags: List[str] = field(default_factory=list)

    def to_index_body(self) -> Dict[str, object]:
        return {"title": self.title, "content": self.content, "tags": self.tags}


class ElasticIntegration:
    def __init__(
        self,
        host: str,
        index_name: str = "cloudguard-documents",
        recreate_index: bool = False,
    ) -> None:
        self.host = host
        self.index_name = index_name
        self.recreate_index = recreate_index
        self.client = self._initialise_client()

    def _initialise_client(self) -> Optional[Elasticsearch]:
        if Elasticsearch is None:
            LOGGER.warning(
                "Elasticsearch client not installed. Install 'elasticsearch' to "
                "enable live integration."
            )
            return None

        try:  # pragma: no cover - network interaction
            client = Elasticsearch(self.host)
            if client.ping():
                LOGGER.info("Connected to Elasticsearch at %s", self.host)
                return client
            LOGGER.warning("Unable to ping Elasticsearch host %s", self.host)
        except Exception as exc:  # pragma: no cover - network interaction
            LOGGER.error("Failed to connect to Elasticsearch: %s", exc)
        return None

    def ensure_index(self, mappings: Optional[Dict[str, object]] = None) -> bool:
        if not self.client:
            return False

        exists = self.client.indices.exists(index=self.index_name)
        if exists and self.recreate_index:
            LOGGER.info("Recreating index %s", self.index_name)
            self.client.indices.delete(index=self.index_name, ignore=[404])
            exists = False

        if not exists:
            LOGGER.info("Creating index %s", self.index_name)
            body = mappings or {
                "mappings": {
                    "properties": {
                        "title": {"type": "text"},
                        "content": {"type": "text"},
                        "tags": {"type": "keyword"},
                    }
                }
            }
            self.client.indices.create(index=self.index_name, **body)
        return True

    def index_documents(self, documents: Iterable[ElasticDocument]) -> int:
        if not self.client or bulk is None:
            return 0

        actions = [
            {
                "_index": self.index_name,
                "_id": doc.doc_id,
                "_source": doc.to_index_body(),
            }
            for doc in documents
        ]
        success, _ = bulk(self.client, actions, stats_only=True)
        LOGGER.info("Indexed %s documents into %s", success, self.index_name)
        return success

    def search(self, query: str, size: int = 5) -> List[str]:
        if not self.client:
            return []

        response = self.client.search(
            index=self.index_name,
            query={"multi_match": {"query": query, "fields": ["title", "content"]}},
            size=size,
        )
        hits = response.get("hits", {}).get("hits", [])
        return [hit["_id"] for hit in hits]


def load_documents_from_json(dataset_path: Path) -> List[ElasticDocument]:
    if not dataset_path.exists():
        raise FileNotFoundError(f"Dataset not found: {dataset_path}")

    data = json.loads(dataset_path.read_text(encoding="utf-8"))
    documents = [
        ElasticDocument(
            doc_id=item["id"],
            title=item.get("title", ""),
            content=item.get("content", ""),
            tags=item.get("tags", []),
        )
        for item in data
    ]
    LOGGER.info("Loaded %d documents from %s", len(documents), dataset_path)
    return documents


def bootstrap_index(
    host: str,
    dataset: Optional[Path] = None,
    index_name: str = "cloudguard-documents",
    recreate_index: bool = False,
) -> "ElasticIntegration":
    integration = ElasticIntegration(
        host=host,
        index_name=index_name,
        recreate_index=recreate_index,
    )

    if not integration.client:
        LOGGER.info("Elastic integration is operating in offline mode.")
        return integration

    integration.ensure_index()
    if dataset:
        documents = load_documents_from_json(dataset)
    else:
        documents = [
            ElasticDocument(
                doc_id="doc-001",
                title="Vertex AI Security Playbook",
                content="Blueprint for detecting prompt-injection anomalies using "
                "Vertex AI and Elastic hybrid search.",
                tags=["vertex-ai", "elastic", "prompt-injection"],
            ),
            ElasticDocument(
                doc_id="doc-002",
                title="BigQuery data exfiltration incident",
                content="Incident response summary documenting accidental exposure "
                "of billing records through permissive IAM bindings.",
                tags=["bigquery", "incident-response", "iam"],
            ),
        ]

    indexed = integration.index_documents(documents)
    LOGGER.info("Bootstrap indexed %d documents", indexed)
    return integration


__all__ = [
    "ElasticDocument",
    "ElasticIntegration",
    "bootstrap_index",
    "load_documents_from_json",
]
