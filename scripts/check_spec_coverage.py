#!/usr/bin/env python
"""Проверка покрытия spec-требований тестами.

Парсит spec.md файлы из openspec/, извлекает все FR-NNN / NFR-NNN,
сверяет с тестами.md (маппинг TC→FR) и фактическими тестами в tests/.

Выходные коды:
  0 — все требования покрыты
  1 — есть непокрытые требования
"""

from __future__ import annotations

import os
import re
import sys
from dataclasses import dataclass, field
from pathlib import Path

# Fix Windows console encoding
os.environ["PYTHONUTF8"] = "1"
if sys.stdout.encoding != "utf-8":
    sys.stdout = __import__("io").TextIOWrapper(
        sys.stdout.buffer, encoding="utf-8"
    )
if sys.stderr.encoding != "utf-8":
    sys.stderr = __import__("io").TextIOWrapper(
        sys.stderr.buffer, encoding="utf-8"
    )

# ---------------------------------------------------------------------------
# 1. Парсинг spec.md — извлекаем требования
# ---------------------------------------------------------------------------

_RE_REQ_ID = re.compile(r"(FR|NFR)-(\d+)")
_RE_REQ_TITLE = re.compile(
    r"^(?:Requirement|### Requirement):\s*(.+)", re.IGNORECASE
)


@dataclass
class Requirement:
    id: str
    title: str
    source: str  # путь к spec.md


def parse_specs(root: Path) -> list[Requirement]:
    """Возвращает список всех требований из spec.md файлов."""
    reqs: list[Requirement] = []
    for spec_file in sorted(root.rglob("spec.md")):
        content = spec_file.read_text(encoding="utf-8")
        current_title = ""
        for line in content.splitlines():
            m_title = _RE_REQ_TITLE.match(line)
            if m_title:
                current_title = m_title.group(1).strip()
            for m_id in _RE_REQ_ID.finditer(line):
                reqs.append(
                    Requirement(
                        id=f"{m_id.group(1)}-{m_id.group(2)}",
                        title=current_title,
                        source=str(spec_file.relative_to(root.parent.parent)),
                    )
                )
    return reqs


# ---------------------------------------------------------------------------
# 2. Парсинг tests.md — маппинг TC → FR/NFR
# ---------------------------------------------------------------------------

_RE_TC_ID = re.compile(r"TC-(\d+)")
_RE_FR_ID = re.compile(r"\b((?:FR|NFR)-\d+)\b")


@dataclass
class TestMapping:
    tc_id: str
    fr_ids: list[str]
    source: str


def parse_test_specs(root: Path) -> list[TestMapping]:
    """Возвращает маппинг TC-NNN → [FR-NNN, ...].

    Формат tests.md:
    ### TC-001: Название
    - **Type**: Functional
    - **Covers**: FR-001

    Логика: для каждого TC ищем FR/NFR на строках в радиусе ±2 строк.
    """
    mappings: list[TestMapping] = []
    test_files = list(root.rglob("tests.md"))
    for tests_file in sorted(test_files):
        content = tests_file.read_text(encoding="utf-8")
        lines = content.splitlines()
        for i, line in enumerate(lines):
            m_tc = _RE_TC_ID.search(line)
            if not m_tc:
                continue
            tc_id = f"TC-{m_tc.group(1)}"
            # Ищем FR/NFR в строках ±3 от TC
            fr_ids: list[str] = []
            for j in range(max(0, i - 1), min(len(lines), i + 4)):
                for m_fr in _RE_FR_ID.finditer(lines[j]):
                    fr_id = m_fr.group(1).upper()
                    if fr_id not in fr_ids:
                        fr_ids.append(fr_id)
            if fr_ids:
                mappings.append(
                    TestMapping(
                        tc_id=tc_id,
                        fr_ids=fr_ids,
                        source=str(
                            tests_file.relative_to(root.parent.parent)
                        ),
                    )
                )
    return mappings


# ---------------------------------------------------------------------------
# 3. Парсинг тестов — какие TC реализованы
# ---------------------------------------------------------------------------

_RE_TC_IN_DOCSTRING = re.compile(r"TC-(\d+)")


def find_implemented_tcs(tests_dir: Path) -> dict[str, str]:
    """Возвращает {TC-NNN: test_file} для всех реализованных тестов."""
    implemented: dict[str, str] = {}
    for test_file in sorted(tests_dir.glob("test_*.py")):
        content = test_file.read_text(encoding="utf-8")
        for m in _RE_TC_IN_DOCSTRING.finditer(content):
            tc_id = f"TC-{m.group(1)}"
            if tc_id not in implemented:
                implemented[tc_id] = str(
                    test_file.relative_to(tests_dir.parent.parent)
                )
    return implemented


# ---------------------------------------------------------------------------
# 4. Проверка покрытия
# ---------------------------------------------------------------------------

@dataclass
class CoverageReport:
    covered: list[tuple[str, str, str]] = field(default_factory=list)
    missing_tests: list[tuple[str, str, str]] = field(default_factory=list)
    missing_requirements: list[tuple[str, str]] = field(default_factory=list)
    wontfix: list[tuple[str, str, str]] = field(default_factory=list)


def _is_wontfix(spec_path: Path, req_id: str) -> bool:
    """Проверяет, помечено ли требование как WONTFIX."""
    if spec_path.exists():
        content = spec_path.read_text(encoding="utf-8")
        # Проверяем несколько вариантов форматирования
        patterns = [
            f"{req_id} <!-- WONTFIX -->",
            f"({req_id}) <!-- WONTFIX -->",
            f"(ID: {req_id}) <!-- WONTFIX -->",
        ]
        return any(p in content for p in patterns)
    return False


def check_coverage(
    reqs: list[Requirement],
    mappings: list[TestMapping],
    implemented: dict[str, str],
) -> CoverageReport:
    """Сверяет требования с реализованными тестами."""
    # Строим маппинг FR → TC
    fr_to_tcs: dict[str, list[str]] = {}
    for m in mappings:
        for fr_id in m.fr_ids:
            fr_to_tcs.setdefault(fr_id, []).append(m.tc_id)

    # Строим маппинг TC → файл
    tc_to_file: dict[str, str] = {
        tc_id: file for tc_id, file in implemented.items()
    }

    report = CoverageReport()

    for req in reqs:
        # Проверяем WONTFIX
        spec_path = Path(req.source)
        if _is_wontfix(spec_path, req.id):
            report.wontfix.append((req.id, req.title, req.source))
            continue

        tc_ids = fr_to_tcs.get(req.id, [])
        if not tc_ids:
            report.missing_requirements.append(
                (req.id, req.title, req.source)
            )
            continue

        covered_tcs = [tc for tc in tc_ids if tc in tc_to_file]
        if covered_tcs:
            for tc in covered_tcs:
                report.covered.append(
                    (req.id, req.title, tc_to_file[tc])
                )
        else:
            report.missing_tests.append(
                (req.id, req.title, ", ".join(tc_ids))
            )

    return report


# ---------------------------------------------------------------------------
# 5. Вывод отчёта
# ---------------------------------------------------------------------------

def print_report(report: CoverageReport) -> int:
    """Выводит отчёт, возвращает 0 при успехе, 1 при ошибках."""
    print("=" * 70)
    print("  Spec Coverage Report")
    print("=" * 70)

    # Покрытые
    print(f"\n✅ Покрыто тестами: {len(report.covered)}")
    seen: set[str] = set()
    for req_id, title, source in report.covered:
        if req_id not in seen:
            print(f"  {req_id}  {title}")
            seen.add(req_id)

    # WONTFIX
    if report.wontfix:
        print(f"\n⏭️  WONTFIX (пропущено): {len(report.wontfix)}")
        for req_id, title, source in report.wontfix:
            print(f"  {req_id}  {title}")
            print(f"         → {source}")

    # Непокрытые требования (нет маппинга TC)
    if report.missing_requirements:
        print(f"\n⚠️  Нет маппинга TC: {len(report.missing_requirements)}")
        for req_id, title, source in report.missing_requirements:
            print(f"  {req_id}  {title}")
            print(f"         → {source}")

    # Непокрытые требования (есть TC, но нет теста)
    if report.missing_tests:
        print(f"\n❌ Нет реализованных тестов: {len(report.missing_tests)}")
        for req_id, title, tc_ids in report.missing_tests:
            print(f"  {req_id}  {title}")
            print(f"         → TC: {tc_ids}")

    print()
    total = len(report.covered) + len(report.missing_tests)
    missing = len(report.missing_tests) + len(report.missing_requirements)
    wontfix = len(report.wontfix)
    print(f"Итого: {total + wontfix} требований, {len(report.covered)} покрыто, "
          f"{missing} непокрыто, {wontfix} WONTFIX")
    print("=" * 70)

    return 1 if missing > 0 else 0


# ---------------------------------------------------------------------------
# 6. Точка входа
# ---------------------------------------------------------------------------

def main() -> int:
    root = Path("openspec")
    tests_dir = Path("tests")

    if not root.exists():
        print(f"❌ {root} not found", file=sys.stderr)
        return 1

    reqs = parse_specs(root)
    mappings = parse_test_specs(root)
    implemented = find_implemented_tcs(tests_dir)

    if not reqs:
        print("⚠️  spec.md файлы не найдены", file=sys.stderr)
        return 0

    report = check_coverage(reqs, mappings, implemented)
    return print_report(report)


if __name__ == "__main__":
    sys.exit(main())
