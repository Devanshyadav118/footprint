"""Lightweight SQLite persistence for Footprint Discovery Engine."""
from __future__ import annotations

import json
import logging
import sqlite3
import threading
import uuid
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

from src.discovery.models import (
    CandidatePost,
    ContentType,
    DiscoveryProvenance,
    DiscoveryStatus,
    InspectionStatus,
    Investigation,
)

logger = logging.getLogger(__name__)

DEFAULT_DB_PATH = Path("data/discovery.sqlite3")


class DiscoveryStorage:
    """Thread-safe SQLite store for investigations and candidate posts."""

    def __init__(self, db_path: Path = DEFAULT_DB_PATH):
        self.db_path = Path(db_path)
        self._lock = threading.Lock()
        self._db: Optional[sqlite3.Connection] = None
        self._init_db()

    def _init_db(self) -> None:
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        self._db = sqlite3.connect(self.db_path, check_same_thread=False)
        self._db.row_factory = sqlite3.Row
        with self._lock, self._db:
            self._db.execute("PRAGMA journal_mode=WAL")
            self._db.execute("PRAGMA foreign_keys=ON")
            self._db.execute("""
                CREATE TABLE IF NOT EXISTS investigations (
                    investigation_id TEXT PRIMARY KEY,
                    target_username TEXT NOT NULL,
                    created_at TEXT NOT NULL,
                    total_candidates INTEGER NOT NULL DEFAULT 0,
                    unique_candidates INTEGER NOT NULL DEFAULT 0,
                    status TEXT NOT NULL DEFAULT 'active',
                    metadata TEXT NOT NULL DEFAULT '{}'
                )
            """)
            self._db.execute("""
                CREATE TABLE IF NOT EXISTS candidates (
                    candidate_id TEXT PRIMARY KEY,
                    investigation_id TEXT NOT NULL,
                    target_username TEXT NOT NULL,
                    post_url TEXT NOT NULL,
                    original_url TEXT NOT NULL,
                    shortcode TEXT NOT NULL,
                    content_type TEXT NOT NULL,
                    discovery_provider TEXT NOT NULL,
                    discovery_query TEXT,
                    discovery_timestamp TEXT NOT NULL,
                    post_owner TEXT,
                    discovery_status TEXT NOT NULL,
                    inspection_status TEXT NOT NULL,
                    provenance TEXT NOT NULL DEFAULT '[]',
                    metadata TEXT NOT NULL DEFAULT '{}',
                    FOREIGN KEY (investigation_id) REFERENCES investigations(investigation_id) ON DELETE CASCADE,
                    UNIQUE (investigation_id, shortcode)
                )
            """)
            self._db.execute("CREATE INDEX IF NOT EXISTS idx_candidates_investigation ON candidates(investigation_id)")
            self._db.execute("CREATE INDEX IF NOT EXISTS idx_candidates_shortcode ON candidates(shortcode)")
            self._db.execute("CREATE INDEX IF NOT EXISTS idx_candidates_user ON candidates(target_username)")
            self._db.execute("CREATE INDEX IF NOT EXISTS idx_candidates_status ON candidates(inspection_status)")

    def close(self) -> None:
        with self._lock:
            if self._db:
                self._db.close()
                self._db = None

    def create_investigation(
        self,
        target_username: str,
        investigation_id: Optional[str] = None,
        metadata: Optional[Dict[str, Any]] = None,
    ) -> Investigation:
        inv = Investigation(
            investigation_id=investigation_id or uuid.uuid4().hex,
            target_username=target_username,
        )
        meta_json = json.dumps(metadata or {})
        with self._lock, self._db:
            self._db.execute(
                """
                INSERT INTO investigations (investigation_id, target_username, created_at, total_candidates, unique_candidates, status, metadata)
                VALUES (?, ?, ?, ?, ?, ?, ?)
                """,
                (inv.investigation_id, inv.target_username, inv.created_at, 0, 0, inv.status, meta_json),
            )
        return inv

    def get_investigation(self, investigation_id: str) -> Optional[Investigation]:
        with self._lock:
            row = self._db.execute(
                "SELECT investigation_id, target_username, created_at, total_candidates, unique_candidates, status FROM investigations WHERE investigation_id = ?",
                (investigation_id,),
            ).fetchone()
        if not row:
            return None
        return Investigation(
            investigation_id=row["investigation_id"],
            target_username=row["target_username"],
            created_at=row["created_at"],
            total_candidates=row["total_candidates"],
            unique_candidates=row["unique_candidates"],
            status=row["status"],
        )

    def list_investigations(self, limit: int = 50) -> List[Investigation]:
        with self._lock:
            rows = self._db.execute(
                "SELECT investigation_id, target_username, created_at, total_candidates, unique_candidates, status FROM investigations ORDER BY created_at DESC LIMIT ?",
                (limit,),
            ).fetchall()
        return [
            Investigation(
                investigation_id=r["investigation_id"],
                target_username=r["target_username"],
                created_at=r["created_at"],
                total_candidates=r["total_candidates"],
                unique_candidates=r["unique_candidates"],
                status=r["status"],
            )
            for r in rows
        ]

    def save_candidates(
        self,
        investigation_id: str,
        candidates: List[CandidatePost],
    ) -> Tuple[int, int]:
        """Saves a batch of candidates, deduplicating against existing entries for this investigation.

        Returns:
            Tuple of (inserted_count, updated_provenance_count).
        """
        inserted = 0
        updated = 0

        with self._lock, self._db:
            for c in candidates:
                c.investigation_id = investigation_id
                # Check if shortcode already exists in this investigation
                existing = self._db.execute(
                    "SELECT candidate_id, provenance, metadata FROM candidates WHERE investigation_id = ? AND shortcode = ?",
                    (investigation_id, c.shortcode),
                ).fetchone()

                if existing:
                    # Merge provenance
                    existing_prov_data = json.loads(existing["provenance"] or "[]")
                    for p in c.provenance:
                        p_dict = p.model_dump()
                        if p_dict not in existing_prov_data:
                            existing_prov_data.append(p_dict)

                    existing_meta = json.loads(existing["metadata"] or "{}")
                    existing_meta.update(c.metadata)

                    self._db.execute(
                        "UPDATE candidates SET provenance = ?, metadata = ? WHERE candidate_id = ?",
                        (json.dumps(existing_prov_data), json.dumps(existing_meta), existing["candidate_id"]),
                    )
                    updated += 1
                else:
                    prov_json = json.dumps([p.model_dump() for p in c.provenance])
                    meta_json = json.dumps(c.metadata)
                    self._db.execute(
                        """
                        INSERT INTO candidates (
                            candidate_id, investigation_id, target_username, post_url,
                            original_url, shortcode, content_type, discovery_provider,
                            discovery_query, discovery_timestamp, post_owner, discovery_status,
                            inspection_status, provenance, metadata
                        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                        """,
                        (
                            c.candidate_id,
                            investigation_id,
                            c.target_username,
                            c.post_url,
                            c.original_url,
                            c.shortcode,
                            c.content_type.value,
                            c.discovery_provider,
                            c.discovery_query,
                            c.discovery_timestamp,
                            c.post_owner,
                            c.discovery_status.value,
                            c.inspection_status.value,
                            prov_json,
                            meta_json,
                        ),
                    )
                    inserted += 1

            # Update candidate counts in investigation
            unique_count = self._db.execute(
                "SELECT COUNT(DISTINCT shortcode) FROM candidates WHERE investigation_id = ?",
                (investigation_id,),
            ).fetchone()[0]

            self._db.execute(
                "UPDATE investigations SET unique_candidates = ?, total_candidates = total_candidates + ? WHERE investigation_id = ?",
                (unique_count, len(candidates), investigation_id),
            )

        return inserted, updated

    def get_candidates(
        self,
        investigation_id: str,
        status: Optional[InspectionStatus] = None,
        limit: Optional[int] = None,
    ) -> List[CandidatePost]:
        """Retrieves candidate records for an investigation."""
        query = "SELECT * FROM candidates WHERE investigation_id = ?"
        params: List[Any] = [investigation_id]

        if status:
            query += " AND inspection_status = ?"
            params.append(status.value)

        query += " ORDER BY discovery_timestamp ASC"

        if limit:
            query += " LIMIT ?"
            params.append(limit)

        with self._lock:
            rows = self._db.execute(query, params).fetchall()

        return [self._row_to_candidate(r) for r in rows]

    def get_candidate_by_id(self, candidate_id: str) -> Optional[CandidatePost]:
        with self._lock:
            row = self._db.execute("SELECT * FROM candidates WHERE candidate_id = ?", (candidate_id,)).fetchone()
        if not row:
            return None
        return self._row_to_candidate(row)

    def update_candidate_inspection_status(
        self,
        candidate_id: str,
        inspection_status: InspectionStatus,
        post_owner: Optional[str] = None,
        metadata_updates: Optional[Dict[str, Any]] = None,
    ) -> bool:
        with self._lock, self._db:
            row = self._db.execute(
                "SELECT metadata FROM candidates WHERE candidate_id = ?", (candidate_id,)
            ).fetchone()
            if not row:
                return False

            meta = json.loads(row["metadata"] or "{}")
            if metadata_updates:
                meta.update(metadata_updates)

            if post_owner:
                self._db.execute(
                    "UPDATE candidates SET inspection_status = ?, post_owner = ?, metadata = ? WHERE candidate_id = ?",
                    (inspection_status.value, post_owner, json.dumps(meta), candidate_id),
                )
            else:
                self._db.execute(
                    "UPDATE candidates SET inspection_status = ?, metadata = ? WHERE candidate_id = ?",
                    (inspection_status.value, json.dumps(meta), candidate_id),
                )
            return True

    @staticmethod
    def _row_to_candidate(row: sqlite3.Row) -> CandidatePost:
        prov_list = [
            DiscoveryProvenance(**p)
            for p in json.loads(row["provenance"] or "[]")
        ]
        return CandidatePost(
            candidate_id=row["candidate_id"],
            investigation_id=row["investigation_id"],
            target_username=row["target_username"],
            post_url=row["post_url"],
            original_url=row["original_url"],
            shortcode=row["shortcode"],
            content_type=ContentType(row["content_type"]),
            discovery_provider=row["discovery_provider"],
            discovery_query=row["discovery_query"],
            discovery_timestamp=row["discovery_timestamp"],
            post_owner=row["post_owner"],
            discovery_status=DiscoveryStatus(row["discovery_status"]),
            inspection_status=InspectionStatus(row["inspection_status"]),
            provenance=prov_list,
            metadata=json.loads(row["metadata"] or "{}"),
        )
