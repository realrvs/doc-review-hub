# doc-review-hub

[![pytest](https://github.com/realrvs/doc-review-hub/actions/workflows/pytest.yml/badge.svg)](https://github.com/realrvs/doc-review-hub/actions/workflows/pytest.yml)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](https://opensource.org/licenses/MIT)
[![Pandoc](https://img.shields.io/badge/Pandoc-3.x-blue.svg)](https://pandoc.org/)
[![Python](https://img.shields.io/badge/Python-3.12%2B-blue.svg)](https://www.python.org/)
[![PowerShell](https://img.shields.io/badge/PowerShell-5391FE.svg?logo=powershell&logoColor=white)](https://microsoft.com/powershell)

Система управления ревью документов: конвертация Markdown в DOCX с видимыми комментариями, потоковыми обсуждениями и CI-интеграцией.

**Ключевые возможности:**
- 📝 Видимые blockquote-комментарии `[!COMMENT]` в Markdown
- 🔄 Обратный импорт комментариев из DOCX в Markdown
- 📊 Журнал потоковых обсуждений (`threads.yaml`)
- 🏗️ CI-пайплайн: review-DOCX + final-DOCX без комментариев
- 🤖 GitHub Actions: автоматическая обработка комментариев в PR

## Возможности

- **Генерация DOCX** из Markdown через Pandoc
- **Извлечение комментариев** из аннотаций DOCX
- **Извлечение авторов** из комментариев
- **Привязка комментариев** к строкам текста документа
- **Генерация таблиц** с комментариями и ответами в формате Markdown
- **Живые комментарии Word** — конвертация Markdown-комментариев в реальные аннотации Word
- **Журнал потоковых обсуждений** — структурированное отслеживание обсуждений на основе YAML
- **CI-интеграция** — автоматическое извлечение и публикация комментариев в PR

## Архитектура

Диаграммы модели C4 (3 уровня) — [docs/architecture/c4/](docs/architecture/c4/).
Рендеринг в PNG выполняется в CI (`pytest.yml → c4`), артефакты публикуются на ветке `docs`:

| Уровень | Диаграмма | Описание |
|---|---|---|
| Контекст (Level 1) | ![Контекст](https://raw.githubusercontent.com/realrvs/doc-review-hub/docs/images/C4Context.png) | Система, внешние зависимости |
| Контейнеры (Level 2) | ![Контейнеры](https://raw.githubusercontent.com/realrvs/doc-review-hub/docs/images/C4Container.png) | CLI, Pandoc, форматы данных |
| Компоненты (Level 3) | ![Компоненты](https://raw.githubusercontent.com/realrvs/doc-review-hub/docs/images/C4Component.png) | Пайплайн docs-pipeline |

## Структура проекта

```
├── text.md                  # Исходный Markdown
├── text_with_comments.md    # Markdown с комментариями
├── text_with_comments.docx  # DOCX с комментариями
├── images/                  # Изображения + диаграммы C4
├── comments/                # Файлы комментариев
│   ├── threads.yaml         # Журнал потоковых обсуждений (YAML)
│   ├── unified.json         # Привязанные комментарии
│   └── *.docx               # Исходные DOCX-файлы
├── scripts/                 # Скрипты пайплайна
│   ├── export_comments_to_md.py  # DOCX -> threads.yaml + MD
│   ├── merge_comments.py         # DOCX + threads.yaml -> обновление
│   ├── apply_comments.py         # threads.yaml -> DOCX с комментариями
│   ├── render_register.py        # threads.yaml -> register.md
│   ├── import_comments.py        # DOCX -> добавление [!COMMENT] в MD
│   └── validate_docx.py          # Валидация структуры DOCX
├── doc_review_hub/              # Python-пакет
│   ├── cli.py               # Точка входа CLI (click)
│   ├── config.py            # Загрузчик конфигурации
│   └── commands/            # Реализация команд
│       ├── docx.py          # Генератор DOCX
│       └── extract.py       # Извлекатель комментариев
├── openspec/                # Наборы изменений OpenSpec
│   ├── comments/            # Начальный пайплайн комментариев
│   ├── conversations/       # Разметка комментариев + фильтрация
│   └── comment-register/    # Журнал потоковых обсуждений
├── tests/                   # Набор тестов
│   ├── test_build.py        # Тесты пайплайна сборки
│   ├── test_extract.py      # Тесты извлечения комментариев
│   ├── test_import.py       # Тесты обратного импорта
│   ├── test_merge.py        # Тесты алгоритма слияния
│   ├── test_e2e.py          # Тест полного пайплайна
│   ├── test_full_cycle.py   # Полный цикл с эмуляцией Word
│   ├── test_strip_comments.py # Test-spec ADR-002 (Lua-фильтр)
│   ├── test_real_word_comment.py # Test-spec ADR-008 (Word 365)
│   └── fixtures/            # Фикстуры для тестов
├── docs/architecture/c4/    # C4-диаграммы (PlantUML)
├── .github/workflows/       # GitHub Actions
│   ├── docs.yml             # Сборка review + final DOCX
│   └── process-comments.yml # Извлечение комментариев в PR
├── config.yaml              # Конфигурация проекта
├── pyproject.toml           # Конфигурация Python-пакета
└── README.md
```

## Быстрый старт

### За 5 минут: от `pip install` до review-DOCX

```bash
# 1. Установка
pip install -e .

# 2. Создание нового проекта
md-review threads init my-project
cd my-project

# 3. Добавление комментария в Markdown
echo '
> [!COMMENT] Заказчик, 2024-06-10
> Предлагаю изменить формулировку в этом абзаце.
>
> Статус: открыт
' >> text.md

# 4. Генерация review-DOCX (с комментариями)
pandoc text.md \
  --reference-doc=openspec/changes/conversations/docs/reference.docx \
  --output=review.docx --standalone

# 5. Генерация final-DOCX (без комментариев)
pandoc text.md \
  --lua-filter=openspec/changes/conversations/ci/strip-comments.lua \
  --output=final.docx --standalone
```

Результат: `review.docx` с видимыми комментариями в полях, `final.docx` — чистый документ.

### Генерация документов

```bash
# Установка
pip install -e .

# Генерация DOCX из Markdown
md2docx -i text.md -o document.docx

# Извлечение комментариев из DOCX
extract-comments comments/*.docx -o comments/unified.json
```

### CI-сборка (локально)

```bash
# Review-DOCX с комментариями
pandoc text.md \
  --reference-doc=openspec/changes/conversations/docs/reference.docx \
  --output=review.docx --standalone

# Final-DOCX без комментариев
pandoc text.md \
  --lua-filter=openspec/changes/conversations/ci/strip-comments.lua \
  --output=final.docx --standalone
```

## Требования

- **Pandoc** 3.x — движок конвертации Markdown → DOCX
- **Python** 3.12+
- **Зависимости Python:**
  - `python-docx >= 1.0.0` — создание и модификация DOCX (включая аннотации)
  - `click >= 8.0.0` — CLI-интерфейс
  - `pyyaml >= 6.0` — работа с YAML (threads.yaml)

## Установка

```bash
pip install -e .
```

## Использование

```bash
# Генерация DOCX
md2docx -i document.md -o document.docx

# Извлечение комментариев из файлов
extract-comments comments/*.docx -o result.json
```

> **Примечание:** `generate-docx.py` — legacy-скрипт, оставлен для обратной совместимости. Основной интерфейс — CLI (`md2docx`, `extract-comments`).

## OpenSpec документация

Проект использует [OpenSpec](https://github.com/openspec/openspec) для управления изменениями. Артефакты по каждому изменению хранятся в `openspec/changes/`:

| Набор изменений | Описание | Ключевые артефакты |
|---|---|---|
| [comments](openspec/changes/comments/) | Начальный пайплайн комментариев и CLI | proposal, specs, ADR-001…004, threat-model |
| [conversations](openspec/changes/conversations/) | Видимые blockquote-комментарии + Lua-фильтр + обратный импорт | proposal, specs, design, ADR-002, tasks (T-001…T-013), test-specs |
| [comment-register](openspec/changes/comment-register/) | Журнал потоковых обсуждений (threads.yaml) | proposal, design, ADR-005…007, specs, test-specs |

### Архитектура

- [ADR-001](openspec/changes/comments/adr/ADR-001-cli-interface.md) — CLI интерфейс (click)
- [ADR-002](openspec/changes/conversations/adr/ADR-002-comment-markup-and-filtering.md) — Разметка комментариев + Lua-фильтр
- [ADR-003](openspec/changes/comments/adr/ADR-003-error-handling.md) — Обработка ошибок
- [ADR-004](openspec/changes/comments/adr/ADR-004-configuration.md) — Конфигурация
- [ADR-005…007](openspec/changes/comment-register/adr/) — Журнал обсуждений (threads.yaml, мёрж, anchor-текст)

### Спецификации

- [docs-pipeline spec](openspec/changes/conversations/specs/docs-pipeline/spec.md) — FR/NFR для docs-pipeline
- [md-converter spec](openspec/changes/comments/specs/md-converter/spec.md) — FR/NFR для md-converter
- [test-specs](openspec/changes/conversations/test-specs/docs-pipeline/tests.md) — Тестовые кейсы (TC-DOCX-001…)

### Pipeline разработки

```
proposal → specs → design → threat-model → adr
         → api-contract → test-specs → tasks → apply
```

## Пайплайн живых комментариев Word

Генерация реальных аннотаций Word из Markdown-комментариев:

```bash
# 1. Создание чистого DOCX из Markdown
md2docx -i text.md -o document.docx

# 2. Экспорт комментариев в Markdown (из существующего DOCX)
python scripts/export_comments_to_md.py

# 3. Применение комментариев к чистому DOCX
python scripts/apply_comments.py \
    --docx document.docx \
    --comments comments_export.md \
    --output document_final.docx
```

Это создаёт **реальные пузыри комментариев Word** (comments) в полях, а не просто текст.

## Пайплайн потоковых обсуждений

Структурированный журнал комментариев на основе YAML со слиянием, применением и рендерингом:

```bash
# 1. Экспорт комментариев из DOCX с комментариями
python scripts/export_comments_to_md.py \
    --docx review.docx \
    --yaml comments/threads.yaml

# 2. Слияние дополнительных комментариев из обновлённого DOCX
python scripts/merge_comments.py \
    --docx review_updated.docx \
    --yaml comments/threads.yaml

# 3. Применение комментариев к чистому DOCX
python scripts/apply_comments.py \
    --docx document.docx \
    --yaml comments/threads.yaml \
    --output document_final.docx

# 4. Генерация журнала комментариев
python scripts/render_register.py \
    --yaml comments/threads.yaml \
    --output comments_register.md
```

> **Примечание:** CLI (`md2docx`, `extract-comments`) покрывает базовые сценарии генерации и извлечения. Пайплайны потоковых обсуждений используют прямые вызовы скриптов — в планах добавить CLI-команды `md-review threads export/merge/apply/render`.

## Совместимость

| Компонент | Проверено на | Известные ограничения |
|---|---|---|
| **DOCX-генерация** (Pandoc) | Pandoc 3.x, Windows/Linux | — |
| **Живые комментарии Word** | Word 365 (23H2), LibreOffice 7.6 | LibreOffice может отображать пузыри комментариев иначе |
| **Lua-фильтр** | Pandoc 3.x | Работает только с DOCX-экспортом |
| **CLI** | Python 3.12+, Windows/Linux/macOS | — |

## Известные ограничения

### Живые комментарии Word
- **Не поддерживаются:** таблицы, списки, сноски внутри комментариев — могут отображаться некорректно в LibreOffice
- **Версии Word:** Word 365 (2402+) — полная поддержка; Word 2021 — частичная; Word 2019 — не тестируется
- **Anchor-привязка:** при сдвиге текста (вставка/удаление параграфов) anchor-текст остаётся стабильным, но индекс параграфа меняется

### Anchor-привязка
- **Сдвиг текста:** если заказчик переписал anchor-текст, привязка потеряется (сработает fallback на fuzzy-match)
- **Уникальность:** anchor-текст должен быть уникальным в документе; дубликаты приведут к неоднозначной привязке

### threads.yaml
- **Формат:** schema_version=1.0; обратная несовместимость при изменении схемы
- **Кодировка:** только UTF-8; не тестируется с другими кодировками

### CI/CD
- **Платформы:** CI-матрица: Python 3.12/3.13 × Linux/Windows/macOS
- **Pandoc:** требуется 3.x; версии 2.x не поддерживаются

## End-to-end пример

Полный цикл ревью:

```
1. Автор пишет текст.md
2. Заказчик получает review.docx (с комментариями в полях)
3. Заказчик правит Word → комментарии появляются в DOCX
4. Автор запускает:
   extract-comments review.docx -o comments/unified.json
5. Комментарии привязываются к тексту → threads.yaml
6. Обратный импорт:
   python scripts/import_comments.py --docx review.docx --md text.md
7. text.md теперь содержит [!COMMENT] блоки
8. CI собирает final.docx (без комментариев) + публикует сводку в PR
```

Результат в PR:
```
## 📝 Обработанные комментарии

Найдено: 3

| Автор | Комментарий | Файл | Привязан к |
|-------|-------------|------|------------|
| Иванов И.И. | Предлагаю изменить формулировку | review.docx | Глава 1, абзац 2 |
| Петрова А.С. | Добавить ссылку на ГОСТ | review.docx | Приложение А |
```

## GitHub Actions

Проект включает GitHub Actions-пайплайн, который автоматически обрабатывает DOCX-файлы в pull requests. При создании PR с файлами комментариев пайплайн:

1. Определяет все DOCX-файлы в PR
2. Извлекает комментарии и авторов
3. Привязывает комментарии к тексту документа
4. Создаёт комментарий в PR с таблицей результатов

## Лицензия

MIT
