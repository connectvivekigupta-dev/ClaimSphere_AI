"""Non-critical background tasks: policy re-indexing and report packaging."""
from __future__ import annotations

from backend.app.rag.ingestion.parser import parse_policy_wordings
from worker.celery_app import celery_app


@celery_app.task(name="claimsphere.reindex_policies", bind=True, max_retries=3)
def reindex_policies_task(self, data_dir: str = "./data") -> dict:
    """Re-parse and validate policy wordings in background."""
    clauses = parse_policy_wordings(data_dir)
    return {"status": "ok", "clauses_indexed": len(clauses)}
