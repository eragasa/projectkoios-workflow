"""Verify repository-local architecture documentation and EEA policy evidence.

The test owner treats the current Git tree as the software-verification subject.
Filesystem paths come from the shared ``repository_root`` fixture. Literal
required filenames, boundary paths, declaration names, and rationale markers
are independent structural oracles. Passing establishes repository-local
document topology and retained policy evidence only; it does not approve the
architecture, authorize an effect, or establish release readiness.
"""

from __future__ import annotations

from pathlib import Path
from typing import ClassVar


class TestArchitectureDocumentation:
    """Own architecture-documentation topology and current EEA policy tests.

    The setup reads only files below the fixture-provided repository root. The
    oracles are literal required documents, stable issue fields, exact EEA
    boundary paths, explicit implementation names, and bounded rationale
    comment proximity. Acceptance is deterministic filesystem evidence. These
    tests do not assess architectural desirability, owner integration,
    production adoption, or scientific correctness.
    """

    _REQUIRED_DOCUMENTS: ClassVar[frozenset[str]] = frozenset(
        {"index.md", "schematics.md", "implementation.md"}
    )
    _MINIMUM_DOCUMENT_LENGTH: ClassVar[int] = 200
    _ISSUE_FIELDS: ClassVar[tuple[str, ...]] = (
        "- **Kind:**",
        "- **Status:**",
        "- **Workflow-local scope:**",
        "- **Authoritative owner:**",
        "## Problem or question",
        "## Current evidence",
        "## Consequence",
        "## Alternatives and recommendation",
        "## Resolution gate",
        "## Affected architecture",
    )
    _EEA_BOUNDARIES: ClassVar[tuple[str, ...]] = (
        "projectkoios/petrinet/cpn/binding",
        "projectkoios/petrinet/cpn/binding/state",
        "projectkoios/petrinet/cpn/binding/state/BindingState",
        "projectkoios/petrinet/cpn/binding/state/BindingVariableState",
        "projectkoios/workflow/execution",
        "projectkoios/workflow/execution/_scheduling",
        "projectkoios/workflow/execution/effectful",
        "projectkoios/workflow/execution/effectful/history",
        "projectkoios/workflow/execution/effectful/history/RunHistory",
        "projectkoios/workflow/execution/effectful/keys",
        "projectkoios/workflow/execution/effectful/plan",
        "projectkoios/workflow/execution/effectful/plan/WorkflowEffectfulPlan",
        "projectkoios/workflow/execution/effectful/ports",
        "projectkoios/workflow/execution/effectful/ports/InputMaterializer",
        "projectkoios/workflow/execution/effectful/ports/OwnerRecordLoader",
        "projectkoios/workflow/execution/effectful/ports/RunHistoryRepository",
        "projectkoios/workflow/execution/effectful/ports/TaskMethodHost",
        (
            "projectkoios/workflow/execution/effectful/ports/"
            "TaskMethodPreparationResult"
        ),
        (
            "projectkoios/workflow/execution/effectful/ports/"
            "StartAuthorizationAdmitter"
        ),
        (
            "projectkoios/workflow/execution/effectful/engine/"
            "WorkflowEffectfulOutcomeAdmission"
        ),
        "projectkoios/workflow/execution/effectful/scheduler",
        (
            "projectkoios/workflow/execution/effectful/scheduler/"
            "WorkflowEffectfulScheduler"
        ),
    )
    _EEA_IMPLEMENTATION_MARKERS: ClassVar[tuple[str, ...]] = (
        "BaseTypedRecord",
        "BindingState",
        "RunHistory",
        "RunHistoryRepository",
        "InputMaterializer",
        "OwnerRecordLoader",
        "TaskMethodHost",
        "TaskMethodPreparationResult",
        "StartAuthorizationAdmitter",
        "WorkflowEffectfulOutcomeAdmission",
        "WorkflowEffectfulPlan",
        "WorkflowEffectfulScheduler",
        "WorkflowSequentialSchedulingKernel",
    )
    _EEA_RATIONALE_COMMENT_MARKERS: ClassVar[dict[str, tuple[str, ...]]] = {
        "python/src/projectkoios/petrinet/cpn/binding/state.py": (
            "# Preserve definition-declared variable order",
            "# Decode each assignment through its owning record",
        ),
        "src/python/projectkoios/workflow/execution/effectful/keys.py": (
            "# Hash the canonical BindingState",
            "# Commit payload witnesses before deriving the attempt identity",
        ),
        "src/python/projectkoios/workflow/execution/effectful/history.py": (
            "# Reconstruct only the compact state needed to validate the log",
            "# Settlement wins once the committed count reaches the admission",
        ),
        "src/python/projectkoios/workflow/execution/effectful/ports.py": (
            "# Structural equality is insufficient here",
            "# This is the sole possible-entry seam",
        ),
        "src/python/projectkoios/workflow/execution/_scheduling.py": (
            "# Selection consumes this exact complete enablement result",
        ),
        "src/python/projectkoios/workflow/execution/effectful/plan.py": (
            "# Retain exact compiler-owned binding objects",
        ),
        (
            "python/tests/projectkoios/petrinet/cpn/binding/"
            "test__BindingState.py"
        ): ("# The literal assignment tuple locks definition order",),
        "tests/projectkoios/workflow/execution/effectful/test__RunHistory.py": (
            "# Replace only the valid settlement",
        ),
        (
            "tests/projectkoios/workflow/execution/effectful/"
            "test__effectful_ports.py"
        ): (
            "# Bypass full execution-plan construction deliberately",
            "# The zero counter is the effect-safety oracle",
        ),
        (
            "tests/projectkoios/workflow/execution/effectful/"
            "test__runtime_key_contract.py"
        ): ("# Rebuild every expected digest from literal mappings",),
        (
            "tests/projectkoios/workflow/execution/effectful/"
            "test__WorkflowEffectfulPlan.py"
        ): (
            "# Exact identity proves admission retained compiler-owned objects",
        ),
        (
            "tests/projectkoios/workflow/execution/effectful/"
            "test__WorkflowEffectfulScheduler.py"
        ): ("# Repeated observation of one immutable marking",),
    }

    def _architecture_directories(
        self, *, architecture_root: Path
    ) -> tuple[Path, ...]:
        """Return every repository architecture boundary.

        Parameters
        ----------
        architecture_root
            Fixture-derived root of the repository architecture hierarchy.

        Returns
        -------
        tuple[Path, ...]
            Root and descendant architecture directories in stable order.
        """
        return (
            architecture_root,
            *tuple(
                sorted(
                    path
                    for path in architecture_root.rglob("*")
                    if path.is_dir()
                )
            ),
        )

    def _has_explanatory_sentence(self, *, content: str) -> bool:
        """Return whether a document contains substantive prose outside fences.

        Parameters
        ----------
        content
            Complete Markdown document text.

        Returns
        -------
        bool
            ``True`` when at least one explanatory sentence is present.
        """
        in_fence: bool = False
        for raw_line in content.splitlines():
            line: str = raw_line.strip()
            if line.startswith("```"):
                in_fence = not in_fence
                continue
            if (
                in_fence
                or not line
                or line.startswith(("#", "-", "*", "[", "|", ">"))
            ):
                continue
            if len(line) >= 40 and any(
                mark in line for mark in (". ", ".", ":")
            ):
                return True
        return False

    def _comment_is_near_code(
        self,
        *,
        content: str,
        marker: str,
        maximum_line_gap: int,
    ) -> bool:
        """Return whether a rationale marker precedes nearby executable code.

        Parameters
        ----------
        content
            Complete Python source text.
        marker
            Exact first line of the required rationale comment.
        maximum_line_gap
            Maximum number of following lines inspected for executable code.

        Returns
        -------
        bool
            ``True`` when the marker exists and code follows within the bound.
        """
        lines: list[str] = content.splitlines()
        marker_indices: tuple[int, ...] = tuple(
            index for index, line in enumerate(lines) if marker in line
        )
        if len(marker_indices) != 1:
            return False
        marker_index: int = marker_indices[0]
        limit: int = min(len(lines), marker_index + maximum_line_gap + 1)
        for line in lines[marker_index + 1 : limit]:
            stripped: str = line.strip()
            if stripped and not stripped.startswith("#"):
                return True
        return False

    def test__every_architecture_level_has_the_required_documents(
        self, *, repository_root: Path
    ) -> None:
        """Require the complete document set at every architecture boundary.

        Parameters
        ----------
        repository_root
            Checkout root supplied by the shared pytest fixture.

        The setup enumerates every architecture directory. The literal
        three-filename set is the independent oracle. Acceptance requires all
        three files at every level. The test does not assess document substance
        beyond existence; separate tests own that evidence.
        """
        architecture_root: Path = repository_root / "docs" / "architecture"
        assert architecture_root.is_dir()
        for directory in self._architecture_directories(
            architecture_root=architecture_root
        ):
            names: frozenset[str] = frozenset(
                path.name for path in directory.iterdir() if path.is_file()
            )
            assert self._REQUIRED_DOCUMENTS <= names, directory.relative_to(
                architecture_root
            )

    def test__architecture_documents_state_local_responsibility(
        self, *, repository_root: Path
    ) -> None:
        """Require substantive responsibility text rather than link indexes.

        Parameters
        ----------
        repository_root
            Checkout root supplied by the shared pytest fixture.

        The setup reads every required architecture document. Minimum length,
        the literal responsibility heading, and prose outside diagrams/lists
        form the oracle. Acceptance rejects empty index collections. The test
        does not decide whether the stated architecture is technically sound.
        """
        architecture_root: Path = repository_root / "docs" / "architecture"
        for directory in self._architecture_directories(
            architecture_root=architecture_root
        ):
            for name in sorted(self._REQUIRED_DOCUMENTS):
                document: Path = directory / name
                content: str = document.read_text(encoding="utf-8")
                assert len(content) >= self._MINIMUM_DOCUMENT_LENGTH, document
                assert "## Responsibility" in content, document
                assert self._has_explanatory_sentence(content=content), document

    def test__petrinet_schematics_and_implementation_use_mermaid(
        self, *, repository_root: Path
    ) -> None:
        """Require diagrams for every canonical Petri-net boundary.

        Parameters
        ----------
        repository_root
            Checkout root supplied by the shared pytest fixture.

        The setup enumerates the Petri-net architecture subtree. A literal
        Mermaid-fence marker is the oracle for schematic and implementation
        documents. Acceptance requires a diagram at each boundary. Rendering
        and semantic diagram review remain separate validation evidence.
        """
        petrinet_root: Path = (
            repository_root
            / "docs"
            / "architecture"
            / "projectkoios"
            / "petrinet"
        )
        assert petrinet_root.is_dir()
        directories: tuple[Path, ...] = (
            petrinet_root,
            *tuple(
                sorted(
                    path for path in petrinet_root.rglob("*") if path.is_dir()
                )
            ),
        )
        for directory in directories:
            for name in ("schematics.md", "implementation.md"):
                document: Path = directory / name
                content: str = document.read_text(encoding="utf-8")
                assert "```mermaid\n" in content, document

    def test__eea_architecture_maps_the_implemented_vertical_slice(
        self, *, repository_root: Path
    ) -> None:
        """Require current EEA package, module, class, and evidence documents.

        Parameters
        ----------
        repository_root
            Checkout root supplied by the shared pytest fixture.

        Literal source-mirrored boundary paths and nominal declaration names are
        the independent oracles. Acceptance requires complete documents,
        substantive schematics, and implementation mapping for the current
        seams. The test does not imply owner adoption or effect authorization.
        """
        architecture_root: Path = repository_root / "docs" / "architecture"
        for relative in self._EEA_BOUNDARIES:
            directory: Path = architecture_root / relative
            assert directory.is_dir(), relative
            for name in sorted(self._REQUIRED_DOCUMENTS):
                content: str = (directory / name).read_text(encoding="utf-8")
                assert "## Responsibility" in content, (relative, name)
                if name == "schematics.md":
                    assert "```mermaid\n" in content, (relative, name)

        effectful_implementation: str = (
            architecture_root
            / "projectkoios/workflow/execution/effectful/implementation.md"
        ).read_text(encoding="utf-8")
        # These nominal declarations are the cross-module EEA seams;
        # requiring them prevents a generic page from masking missing mappings.
        for marker in self._EEA_IMPLEMENTATION_MARKERS:
            assert marker in effectful_implementation, marker

    def test__eea_rationale_comments_are_retained_near_code(
        self, *, repository_root: Path
    ) -> None:
        """Keep required EEA rationale adjacent to executable invariants.

        Parameters
        ----------
        repository_root
            Checkout root supplied by the shared pytest fixture.

        Exact comment starts are literal policy-evidence oracles. Acceptance
        requires each marker exactly once and executable code within six
        following lines, which prevents relocation to a detached comment block.
        The test checks presence and proximity, not the prose's technical truth.
        """
        for relative, markers in self._EEA_RATIONALE_COMMENT_MARKERS.items():
            content: str = (repository_root / relative).read_text(
                encoding="utf-8"
            )
            for marker in markers:
                assert self._comment_is_near_code(
                    content=content,
                    marker=marker,
                    maximum_line_gap=6,
                ), (relative, marker)

    def test__architecture_baseline_maps_current_execution(
        self, *, repository_root: Path
    ) -> None:
        """Reject the former claim that Workflow runtime is not implemented.

        Parameters
        ----------
        repository_root
            Checkout root supplied by the shared pytest fixture.

        The current baseline document is the setup subject. Literal pure and
        effectful boundary names plus the removed stale sentence are the oracle.
        Acceptance requires current-tree wording. The test does not certify
        production maturity or future checkpoint completion.
        """
        baseline: str = (
            repository_root / "docs" / "policies" / "architecture-baseline.md"
        ).read_text(encoding="utf-8")
        assert "Shared scheduling kernel" in baseline
        assert "Effectful execution" in baseline
        assert "Pure execution" in baseline
        assert "runtime is not implemented" not in baseline

    def test__workflow_issue_records_are_stable_and_complete(
        self, *, repository_root: Path
    ) -> None:
        """Require stable fields for repository-local architecture issues.

        Parameters
        ----------
        repository_root
            Checkout root supplied by the shared pytest fixture.

        The setup enumerates stable Workflow issue identifiers. Literal headings
        and fields are the independent completeness oracle. Acceptance also
        excludes assignee and ETA state from architecture records. The test does
        not resolve any issue or authorize its recommended action.
        """
        issue_root: Path = (
            repository_root
            / "docs"
            / "architecture"
            / "projectkoios"
            / "workflow"
            / "issues"
        )
        issues: tuple[Path, ...] = tuple(
            sorted(issue_root.glob("WF-ISSUE-[0-9][0-9][0-9][0-9].md"))
        )
        assert issues
        for issue in issues:
            content: str = issue.read_text(encoding="utf-8")
            assert content.startswith(f"# {issue.stem} — "), issue
            for field in self._ISSUE_FIELDS:
                assert field in content, (issue, field)
            assert "**Assignee:**" not in content, issue
            assert "**ETA:**" not in content, issue
