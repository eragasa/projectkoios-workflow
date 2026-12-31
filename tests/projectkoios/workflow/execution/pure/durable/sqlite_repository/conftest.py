"""Independent SQLite revision vectors for the synthetic five-event run.

The store is real and isolated. The vectors are not evidence of CPN replay,
owner invocation, crash recovery or production durability.
"""

from __future__ import annotations

import hashlib
import pathlib

import pytest
from projectkoios.workflow.persistence import sqlite, store


@pytest.fixture
def database(*, tmp_path: pathlib.Path) -> sqlite.SQLiteAtomicRevisionStore:
    """Provide an unopened private SQLite store for one test.

    Parameters
    ----------
    tmp_path
        Per-test root for the database and its private parent.

    Returns
    -------
    SQLiteAtomicRevisionStore
        Store configured for the full version-one event capacity.
    """
    return sqlite.SQLiteAtomicRevisionStore(
        database_path=tmp_path / "private" / "runs.sqlite3",
        max_payload_bytes=67_108_864,
    )


@pytest.fixture
def golden_commits(
    *, repository_root: pathlib.Path
) -> tuple[store.RevisionCommit, ...]:
    """Bind the maintained wires to independently specified store coordinates.

    Parameters
    ----------
    repository_root
        Checkout containing the five version-one golden event documents.

    Returns
    -------
    tuple of RevisionCommit
        Expected stream, predecessor, revision, schema, content and global key
        for each event. No production event codec or key builder is used.
    """
    resources: pathlib.Path = (
        repository_root
        / "tests/projectkoios/workflow/execution/pure/durable/resources"
    )
    preimage: bytes = (
        b'{\n  "domain": "projectkoios.workflow.durable-pure.run-stream:1",\n'
        b'  "state": {\n    "run_identity": "run"\n  }\n}\n'
    )
    stream: str = (
        "projectkoios.workflow.durable-pure.run:1:"
        + hashlib.sha256(data=preimage).hexdigest()
    )
    vectors: tuple[tuple[str, str], ...] = (
        (
            "run_started",
            "863f277fabea0e86f9fc5e600b7454e257f011b5f8e89dcaee1cde69c8766fba",
        ),
        (
            "routing_committed",
            "52c2a19c3aa491623dd5a3902e6f39b77e0a821ed2d0e033da8150e228aa165c",
        ),
        (
            "task_requested",
            "44c2452edce2759db0c447efa8fc4cf383dd623c52bc01b31df68ad7839d0deb",
        ),
        (
            "task_committed",
            "fde2dbd58319e76575ba873d47ad42faabe6c500a1bb2f4edccf56d3c68abe6a",
        ),
        (
            "run_settled",
            "4e42f8857cd796d8562ba3a28ea7db725a695b98164a6630581fe9e8d0fb0524",
        ),
    )
    proposals: list[store.RevisionCommit] = []
    predecessor: str | None = None
    for label, digest in vectors:
        wire: bytes = (resources / f"{label}.json").read_bytes()
        proposals.append(
            store.RevisionCommit(
                expected_revision_identity=predecessor,
                candidate=store.Revision(
                    stream_identity=stream,
                    revision_identity=digest,
                    predecessor_revision_identity=predecessor,
                    schema_identity="projectkoios.workflow.durable-pure.event:1",
                    content_identity=hashlib.sha256(data=wire).hexdigest(),
                    payload=wire,
                ),
                idempotency_identity="projectkoios.workflow.durable-pure.append:1:"
                + digest,
            )
        )
        predecessor = digest
    return tuple(proposals)
