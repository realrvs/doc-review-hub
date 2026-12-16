# Specification: docs-pipeline

## ADDED Requirements

### Requirement: Comment Markup Convention in Markdown (FR-001)
СИСТЕМА SHALL использовать blockquote с маркером `[!COMMENT]` для хранения
комментариев заказчика в Markdown-источнике.

Каждый блок комментария имеет структуру:
```markdown
> [!COMMENT] author=ИмяФамилия date=YYYY-MM-DD status=open
> Текст комментария заказчика
```

Поля:
- `author` — обязательный, имя автора комментария
- `date` — обязательный, ISO-8601 дата
- `status` — опциональный, `open` (по умолчанию), `resolved`, `wontfix`

#### Scenario: Корректная разметка комментария
- **GIVEN** существует Markdown-файл с заголовком `## Введение`
- **WHEN** автор добавляет блок `[!COMMENT]` после заголовка
- **THEN** комментарий привязывается к ближайшему предыдущему заголовку

#### Scenario: Множественные комментарии к одному блоку
- **GIVEN** существует абзац текста
- **WHEN** добавляются два блока `[!COMMENT]` подряд
- **THEN** оба комментария привязываются к одному заголовку-контексту

#### Scenario: Неверный формат маркера
- **GIVEN** существует блокquote без маркера `[!COMMENT]`
- **WHEN** запускается финальная сборка
- **THEN** блокquote обрабатывается как обычная цитата (не фильтруется)

#### Scenario: Пустой комментарий
- **GIVEN** существует блок `[!COMMENT]` без текста
- **WHEN** запускается импорт в DOCX
- **THEN** создаётся пустой комментарий Word с метаданными

### Requirement: Review Build with Visible Comments (FR-002)
СИСТЕМА SHALL генерировать DOCX-файл, в котором блоки `[!COMMENT]`
отображаются как видимые цитаты со стилем «Комментарий».

#### Scenario: Генерация review DOCX
- **GIVEN** существует Markdown-файл с 3 блоками `[!COMMENT]`
- **WHEN** запускается CI-job `build:review`
- **THEN** генерируется `review.docx` с 3 видимыми цитатами-комментариями

#### Scenario: Сохранение метаданных в DOCX
- **GIVEN** комментарий с полями `author`, `date`, `status`
- **WHEN** генерируется review DOCX
- **THEN** метаданные отображаются в начале блока цитаты

#### Scenario: Отсутствие комментариев в источнике
- **GIVEN** Markdown-файл без блоков `[!COMMENT]`
- **WHEN** запускается `build:review`
- **THEN** генерируется DOCX без дополнительных цитат

### Requirement: Final Build with Comment Stripping (FR-003)
СИСТЕМА SHALL генерировать «чистый» DOCX без блоков `[!COMMENT]`
через Lua-фильтр `strip-comments.lua`.

#### Scenario: Фильтрация комментариев
- **GIVEN** Markdown-файл с 5 блоками `[!COMMENT]` и 10 обычными цитатами
- **WHEN** запускается CI-job `build:final` с Lua-фильтром
- **THEN** в `final.docx` нет ни одного блока `[!COMMENT]`, обычные цитаты сохранены

#### Scenario: Lua-фильтр не затрагивает обычные цитаты
- **GIVEN** Markdown-файл с обычными blockquote (без `[!COMMENT]`)
- **WHEN** запускается `build:final`
- **THEN** обычные цитаты присутствуют в `final.docx`

#### Scenario: Падение Lua-фильтра
- **GIVEN** невалидный Lua-фильтр
- **WHEN** запускается `build:final`
- **THEN** CI прерывается с ошибкой линтинга (см. NFR-SEC-003)

### Requirement: Reverse Import of Word Comments to Markdown (FR-004)
СИСТЕМА SHALL извлекать «живые» комментарии из DOCX (файл `word/comments.xml`)
и дописывать блоки `[!COMMENT]` в исходный Markdown.

#### Scenario: Импорт комментариев из DOCX
- **GIVEN** существует DOCX с 3 комментариями Word
- **WHEN** запускается `import_comments.py --docx feedback.docx --md source.md`
- **THEN** в `source.md` добавлены 3 блока `[!COMMENT]`

#### Scenario: Привязка к ближайшему заголовку
- **GIVEN** DOCX с комментарием, привязанным к абзацу в разделе «2. Методы»
- **WHEN** запускается импорт
- **THEN** блок `[!COMMENT]` дописывается после заголовка `## Методы`

#### Scenario: Дедупликация по хешу
- **GIVEN** Markdown уже содержит блок `[!COMMENT]` с текстом «Убрать абзац»
- **WHEN** импортируется DOCX с таким же комментарием
- **THEN** новый блок не добавляется (проверка по хешу текста)

#### Scenario: DOCX без комментариев
- **GIVEN** существует DOCX без `word/comments.xml`
- **WHEN** запускается импорт
- **THEN** выводится предупреждение, Markdown не изменяется

### Requirement: Idempotent Import (FR-005)
СИСТЕМА SHALL обеспечивать идемпотентность обратного импорта:
многократный запуск не должен дублировать комментарии.

#### Scenario: Повторный импорт одинакового DOCX
- **GIVEN** Markdown с 2 блоками `[!COMMENT]`, полученными из DOCX
- **WHEN** тот же DOCX импортируется повторно
- **THEN** Markdown не изменяется (0 новых блоков)

#### Scenario: Обновлённый DOCX
- **GIVEN** Markdown с блоком `[!COMMENT]` и DOCX с изменённым текстом комментария
- **WHEN** запускается импорт
- **THEN** старый блок заменяется на новый (удаление + добавление)

## Non-Functional Requirements

### Requirement: Build Performance (NFR-001)
СИСТЕМА SHALL завершать обе сборки (review и final) за ≤ 2 минуты
для документа до 50 страниц.

#### Scenario: Сборка 50-страничного документа
- **GIVEN** Markdown-файл с 50 страницами и 10 комментариями
- **WHEN** запускается `build:review`
- **THEN** генерация `review.docx` занимает ≤ 2 мин

#### Scenario: Сборка с Lua-фильтром
- **GIVEN** Markdown-файл с 50 страницами и 10 комментариями
- **WHEN** запускается `build:final`
- **THEN** генерация `final.docx` занимает ≤ 2 мин

### Requirement: Cross-Platform CI (NFR-002) <!-- WONTFIX -->
СИСТЕМА SHALL работать на GitHub Actions runners (ubuntu-latest, windows-latest, macos-latest).

#### Scenario: Сборка на Ubuntu
- **GIVEN** ubuntu-latest runner с Pandoc 3.x
- **WHEN** запускаются оба CI-job
- **THEN** генерируются review.docx и final.docx

#### Scenario: Сборка на Windows
- **GIVEN** windows-latest runner с Pandoc 3.x
- **WHEN** запускаются оба CI-job
- **THEN** генерируются review.docx и final.docx

### Requirement: Idempotent Reverse Import (NFR-003)
СИСТЕМА SHALL обеспечивать идемпотентность обратного импорта комментариев.

#### Scenario: Двойной импорт
- **GIVEN** DOCX с комментариями, импортированными в Markdown
- **WHEN** тот же DOCX импортируется повторно
- **THEN** Markdown не содержит дубликатов

### Requirement: Security Baseline — DOCX Validation (NFR-SEC-001)
СИСТЕМА SHALL валидировать структуру импортируемого DOCX перед обработкой.

Валидация включает:
- Проверка наличия `word/comments.xml`
- Проверка соответствия XML схеме Word Comments
- Проверка размера файла (макс. 50 МБ)

#### Scenario: Валидный DOCX
- **GIVEN** корректный DOCX с комментариями
- **WHEN** запускается импорт
- **THEN** валидация проходит, импорт выполняется

#### Scenario: Битый DOCX
- **GIVEN** ZIP-архив с расширением `.docx`, не являющийся DOCX
- **WHEN** запускается импорт
- **THEN** выводится ошибка валидации, обработка прерывается

#### Scenario: DOCX без comments.xml
- **GIVEN** DOCX без `word/comments.xml`
- **WHEN** запускается импорт
- **THEN** выводится предупреждение, обработка продолжается

#### Scenario: oversized DOCX
- **GIVEN** DOCX размером > 50 МБ
- **WHEN** запускается импорт
- **THEN** выводится ошибка превышения размера

### Requirement: Security Baseline — Clean Final Output (NFR-SEC-002)
СИСТЕМА SHALL гарантировать, что final-DOCX не содержит никаких блоков `[!COMMENT]`.

#### Scenario: Snapshot-тест final DOCX
- **GIVEN** Markdown с 5 блоками `[!COMMENT]`
- **WHEN** генерируется `final.docx`
- **THEN** извлечение текста из `final.docx` не содержит строки `[!COMMENT]`

#### Scenario: Regular цитаты сохранены
- **GIVEN** Markdown с 3 обычными цитатами и 2 блоками `[!COMMENT]`
- **WHEN** генерируется `final.docx`
- **THEN** 3 обычные цитаты присутствуют, `[!COMMENT]` отсутствуют

### Requirement: Security Baseline — Lua Linting (NFR-SEC-003)
СИСТЕМА SHALL проверять Lua-фильтры линтером `luacheck` в pre-commit и CI.

#### Scenario: Валидный Lua-фильтр проходит линтинг
- **GIVEN** `strip-comments.lua` с корректным синтаксисом
- **WHEN** запускается `luacheck ci/strip-comments.lua`
- **THEN** 0 ошибок, 0 предупреждений

#### Scenario: Невалидный Lua-фильтр блокирует коммит
- **GIVEN** `strip-comments.lua` с синтаксической ошибкой
- **WHEN** запускается pre-commit hook
- **THEN** коммит отклоняется с сообщением об ошибке линтинга

#### Scenario: Невалидный Lua-фильтр блокирует CI
- **GIVEN** невалидный Lua-фильтр в ветке
- **WHEN** запускается CI
- **THEN** job `build:final` прерывается на этапе линтинга

### Requirement: Comment Preservation (NFR-004) <!-- WONTFIX -->
СИСТЕМА SHALL сохранять 100% комментариев заказчика при генерации review DOCX.

#### Scenario: Все комментарии присутствуют в review
- **GIVEN** Markdown с 15 блоками `[!COMMENT]`
- **WHEN** генерируется `review.docx`
- **THEN** в `review.docx` извлекается ровно 15 комментариев

#### Scenario: Метаданные сохранены
- **GIVEN** комментарий с `author="Иванов А.А."`, `date="2026-12-01"`, `status="open"`
- **WHEN** генерируется `review.docx`
- **THEN** все три поля доступны при извлечении из DOCX

## OVERRIDING Requirements

Нет — требования docs-pipeline не переопределяют требования md-converter.
Два пайплайна работают параллельно над разными артефактами.

## DELETED Requirements

Нет — все требования добавлены, ничего не удалено.
