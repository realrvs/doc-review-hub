#!/usr/bin/env python
"""CI-чекер: проверяет соответствие реализации C4-архитектуре.

Сканирует puml-файлы, извлекает ожидаемые компоненты/контейнеры/внешние
системы и проверяет, что они представлены в файловой системе и зависимостях.

Выходные коды:
  0 — всё соответствует архитектуре
  1 — найдены расхождения
"""

from __future__ import annotations

import os
import re
import sys
from pathlib import Path

# Fix Windows console encoding
os.environ['PYTHONUTF8'] = '1'

if sys.stdout.encoding != 'utf-8':
    import io
    sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')
if sys.stderr.encoding != 'utf-8':
    import io
    sys.stderr = io.TextIOWrapper(sys.stderr.buffer, encoding='utf-8')

# ---------------------------------------------------------------------------
# 1. Парсинг puml-файлов
# ---------------------------------------------------------------------------

# Паттерны для извлечения элементов из C4-PlantUML
_RE_ELEMENT = re.compile(
    r'\b(Person|System|System_Ext|Container|Container_Ext|Component)\s*\('
    r'\s*(\w+)\s*,\s*"([^"]+)"'
)

# Паттерны для извлечения связей
_RE_REL = re.compile(
    r'\bRel\s*\(\s*(\w+)\s*,\s*(\w+)\s*,\s*"([^"]*)"'
)


def parse_puml(path: Path) -> tuple[list[dict], list[dict]]:
    """Возвращает (элементы, связи) из puml-файла."""
    content = path.read_text(encoding='utf-8')
    elements = []
    for m in _RE_ELEMENT.finditer(content):
        elements.append({
            'type': m.group(1),
            'id': m.group(2),
            'name': m.group(3),
        })
    relations = []
    for m in _RE_REL.finditer(content):
        relations.append({
            'src': m.group(1),
            'dst': m.group(2),
            'label': m.group(3),
        })
    return elements, relations


# ---------------------------------------------------------------------------
# 2. Сбор ожидаемых артефактов из архитектуры
# ---------------------------------------------------------------------------

def collect_expected(
    context: list[dict],
    container: list[dict],
    component: list[dict],
) -> dict:
    """Формирует словарь ожидаемых артефактов."""
    expected: dict = {
        'components': [],     # scripts/*.py из C4Component
        'containers': [],     # CLI-контейнеры из C4Container
        'ext_systems': [],    # System_Ext / Container_Ext
        'deps': [],           # внешние зависимости
        'entry_points': [],   # CLI-команды
    }

    for el in component:
        if el['type'] == 'Component':
            expected['components'].append(el['name'])

    for el in container:
        if el['type'] == 'Container' and el['id'] not in ('user',):
            expected['containers'].append(el['name'])
        if el['type'] in ('Container_Ext', 'System_Ext'):
            expected['ext_systems'].append(el['name'])

    # CLI-команды из entry-points pyproject.toml
    pyproject = Path('pyproject.toml')
    if pyproject.exists():
        content = pyproject.read_text()
        # Извлекаем entry points из [project.scripts]
        ep_match = re.search(
            r'\[project\.scripts\](.*?)\[', content, re.DOTALL
        )
        if ep_match:
            for line in ep_match.group(1).splitlines():
                line = line.strip()
                if '=' in line and not line.startswith('#'):
                    ep_name = line.split('=')[0].strip()
                    expected['entry_points'].append(ep_name)

        # Извлекаем dependencies из [project]
        deps_match = re.search(
            r'dependencies\s*=\s*\[(.*?)\]', content, re.DOTALL
        )
        if deps_match:
            for dep in deps_match.group(1).splitlines():
                dep = dep.strip().strip('"').strip("'").strip(',')
                if dep:
                    # Извлекаем имя пакета (до ~ или >=)
                    pkg_name = re.split(r'[~>=<!]', dep)[0].strip().lower()
                    expected['deps'].append(pkg_name)

    return expected


# ---------------------------------------------------------------------------
# 3. Проверки
# ---------------------------------------------------------------------------

def check_scripts(expected: dict, scripts_dir: Path) -> list[str]:
    """Проверяет наличие скриптов из C4Component."""
    issues = []
    for comp in expected['components']:
        # Ищем файл scripts/<comp>
        script_path = scripts_dir / comp
        if not script_path.exists():
            issues.append(f"MISSING script: {comp}")
    return issues


def check_cli_commands(expected: dict, commands_dir: Path) -> list[str]:
    """Проверяет наличие CLI-команд из C4Container."""
    issues = []
    for cmd in expected['containers']:
        # Ищем совпадение по имени (без описания технологии в скобках)
        base_name = re.split(r'\s*\(', cmd)[0].strip().lower().replace('-', '')
        found = False
        for f in commands_dir.glob('*.py'):
            stem = f.stem.lower()
            # Проверяем взаимное вхождение (команда может быть частью имени или наоборот)
            if base_name in stem or stem in base_name:
                found = True
                break
        if not found:
            issues.append(f"MISSING CLI command: {cmd}")
    return issues


def check_entry_points(expected: dict) -> list[str]:
    """Проверяет entry points в pyproject.toml."""
    issues = []
    pyproject = Path('pyproject.toml')
    if not pyproject.exists():
        return ['MISSING pyproject.toml']

    content = pyproject.read_text()
    ep_match = re.search(
        r'\[project\.scripts\](.*?)\[', content, re.DOTALL
    )
    if not ep_match:
        return ['NO [project.scripts] in pyproject.toml']

    defined_eps = set()
    for line in ep_match.group(1).splitlines():
        line = line.strip()
        if '=' in line and not line.startswith('#'):
            defined_eps.add(line.split('=')[0].strip())

    for ep in expected['entry_points']:
        if ep not in defined_eps:
            issues.append(f"MISSING entry-point: {ep}")

    return issues


def check_dependencies(expected: dict) -> list[str]:
    """Проверяет зависимости из pyproject.toml."""
    issues = []
    pyproject = Path('pyproject.toml')
    if not pyproject.exists():
        return ['MISSING pyproject.toml']

    content = pyproject.read_text()
    deps_match = re.search(
        r'dependencies\s*=\s*\[(.*?)\]', content, re.DOTALL
    )
    if not deps_match:
        return ['NO dependencies in pyproject.toml']

    defined_deps = set()
    for dep in deps_match.group(1).splitlines():
        dep = dep.strip().strip('"').strip("'").strip(',')
        if dep:
            pkg_name = re.split(r'[~>=<!]', dep)[0].strip().lower()
            defined_deps.add(pkg_name)

    # Критические зависимости, которые должны быть
    critical = {'python-docx', 'click', 'pyyaml'}
    for dep in critical:
        if dep not in defined_deps:
            issues.append(f"MISSING critical dependency: {dep}")

    return issues


# ---------------------------------------------------------------------------
# 4. Точка входа
# ---------------------------------------------------------------------------

def main() -> int:
    """Возвращает 0 при успехе, 1 при ошибках."""
    puml_dir = Path('docs/architecture/c4')
    scripts_dir = Path('scripts')
    commands_dir = Path('doc_review_hub/commands')

    # Парсим все puml
    context, _ = parse_puml(puml_dir / 'context.puml')
    container, _ = parse_puml(puml_dir / 'container.puml')
    component, _ = parse_puml(puml_dir / 'component.puml')

    expected = collect_expected(context, container, component)

    issues: list[str] = []

    # Проверяем скрипты (C4Component)
    issues += check_scripts(expected, scripts_dir)

    # Проверяем CLI-команды (C4Container)
    issues += check_cli_commands(expected, commands_dir)

    # Проверяем entry points
    issues += check_entry_points(expected)

    # Проверяем зависимости
    issues += check_dependencies(expected)

    if issues:
        print('❌ Архитектурные расхождения:')
        for issue in issues:
            print(f'  - {issue}')
        return 1

    print('✅ Архитектура соответствует реализации')
    return 0


if __name__ == '__main__':
    sys.exit(main())
