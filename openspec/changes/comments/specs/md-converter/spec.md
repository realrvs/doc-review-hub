# Specification: md-converter

## ADDED Requirements

### Requirement: PDF Generation from Markdown (FR-001)
Система SHALL конвертировать Markdown-файл в PDF с минималистичным оформлением через Pandoc и XeLaTeX.

#### Scenario: Успешная генерация PDF
- **GIVEN** существует файл `text.md` с заголовками, текстом и изображениями
- **WHEN** пользователь запускает `md-mmd-pdf pdf -i text.md -o text.pdf`
- **THEN** генерируется файл `text.pdf` с оглавлением, Arial шрифтом и полями 20-25mm

#### Scenario: Генерация с кастомными стилями
- **GIVEN** существует файл `text.md` и `style.tex` с пользовательскими стилями
- **WHEN** пользователь запускает `md-mmd-pdf pdf -i text.md -o text.pdf -s style.tex`
- **THEN** генерируется файл `text.pdf` с применёнными пользовательскими стилями LaTeX

#### Scenario: Отсутствие Pandoc
- **GIVEN** Pandoc не установлен в системе
- **WHEN** пользователь запускает генерацию PDF
- **THEN** выводится понятное сообщение об ошибке с инструкцией по установке

### Requirement: DOCX Generation from Markdown (FR-002)
Система SHALL конвертировать Markdown-файл в DOCX с сохранением структуры заголовков и абзацев.

#### Scenario: Успешная генерация DOCX
- **GIVEN** существует файл `text.md` с заголовками и текстом
- **WHEN** пользователь запускает `md-mmd-pdf docx -i text.md -o text.docx`
- **THEN** генерируется файл `text.docx` с сохранённой иерархией заголовков

### Requirement: PDF Annotation Extraction (FR-003)
Система SHALL извлекать аннотации (комментарии) из PDF-файлов с автором и текстом.

#### Scenario: Извлечение комментариев из PDF
- **GIVEN** существует PDF-файл с аннотациями-комментариями (автор: "Роман Соколов", текст: "комментарий 1")
- **WHEN** пользователь запускает `md-mmd-pdf extract text1.pdf`
- **THEN** в output JSON создаётся запись с полями: `content`, `author`, `page`, `type`, `source`, `format`

#### Scenario: PDF без аннотаций
- **GIVEN** существует PDF-файл без аннотаций
- **WHEN** пользователь запускает `md-mmd-pdf extract text1.pdf`
- **THEN** создаётся пустой массив комментариев, выводится предупреждение

### Requirement: DOCX Comment Extraction (FR-004)
Система SHALL извлекать комментарии из DOCX-файлов с привязкой к тексту.

#### Scenario: Извлечение комментариев из DOCX
- **GIVEN** существует DOCX-файл с комментариями (автор: "Анна Иванова", текст: "Убрать этот абзац")
- **WHEN** пользователь запускает `md-mmd-pdf extract text1.docx`
- **THEN** в output JSON создаётся запись с полями: `text`, `author`, `bound_to`, `source`, `format`

#### Scenario: DOCX без комментариев
- **GIVEN** существует DOCX-файл без комментариев
- **WHEN** пользователь запускает `md-mmd-pdf extract text1.docx`
- **THEN** создаётся пустой массив комментариев, выводится предупреждение

### Requirement: Anchor-Based Comment Rebinding (FR-005)
Система SHALL привязывать комментарии к строкам исходного Markdown-файла по уникальному тексту (anchor), а не по номеру строки.

#### Scenario: Привязка к существующему тексту
- **GIVEN** существует `text.md` со строкой "Жили были..." и комментарий с anchor "Жили были..."
- **WHEN** запускается извлечение комментариев с указанием `--md text.md`
- **THEN** комментарий получает `line_number: 2` и `rebound: true`

#### Scenario: Anchor не найден
- **GIVEN** существует `text.md` и комментарий с anchor "Не существует"
- **WHEN** запускается извлечение комментариев
- **THEN** комментарий получает `line_number: null` и `rebound: false`

### Requirement: Unified Comments Aggregation (FR-006)
Система SHALL объединять комментарии из нескольких PDF и DOCX файлов в единый JSON.

#### Scenario: Объединение из нескольких файлов
- **GIVEN** существуют `text1.pdf` (1 комментарий), `text2.pdf` (1 комментарий), `text1.docx` (1 комментарий)
- **WHEN** пользователь запускает `md-mmd-pdf extract text1.pdf text2.pdf text1.docx -o unified.json`
- **THEN** создаётся `unified.json` с 3 комментариями, каждый с полем `source`

#### Scenario: Пустой список файлов
- **GIVEN** пользователь не указал файлы
- **WHEN** запускается `md-mmd-pdf extract`
- **THEN** создаётся пустой JSON-массив, выводится предупреждение

### Requirement: CLI Interface with Configuration (FR-007)
Система SHALL предоставлять CLI-интерфейс с поддержкой конфигурации через YAML.

#### Scenario: Использование конфига по умолчанию
- **GIVEN** существует `config.yaml` с настройками
- **WHEN** пользователь запускает `md-mmd-pdf pdf` без аргументов
- **THEN** используются значения из `config.yaml` (markdown_file, pdf_output, fonts, margins)

#### Scenario: Переопределение конфига через CLI
- **GIVEN** существует `config.yaml` и пользователь указал `-i custom.md -o custom.pdf`
- **WHEN** пользователь запускает `md-mmd-pdf pdf -i custom.md -o custom.pdf`
- **THEN** CLI-аргументы переопределяют значения из конфига

#### Scenario: Кастомный конфиг через `-c`
- **GIVEN** существует `my-config.yaml`
- **WHEN** пользователь запускает `md-mmd-pdf pdf -c my-config.yaml`
- **THEN** используется указанный конфиг вместо `config.yaml`

### Requirement: Cross-Platform PDF Generation (FR-008) <!-- WONTFIX -->
Система SHALL поддерживать генерацию PDF на Windows, Linux и macOS через кроссплатформенный bash-скрипт.

#### Scenario: Генерация на Linux/macOS
- **GIVEN** установлена Python 3.12+, Pandoc 3.x, XeLaTeX
- **WHEN** пользователь запускает `./generate.sh`
- **THEN** генерируется PDF без ошибок

### Requirement: GitHub Actions Auto-Processing (FR-009) <!-- WONTFIX -->
Система SHALL автоматически извлекать комментарии из PDF/DOCX файлов при создании PR.

#### Scenario: PR с PDF/DOCX файлами
- **GIVEN** создан PR с файлами `test1.pdf` и `test1.docx`
- **WHEN** GitHub Actions workflow запускается
- **THEN** создаётся комментарий в PR с таблицей извлечённых комментариев

### Requirement: Graceful Error Handling (FR-010)
Система SHALL корректно обрабатывать отсутствующие файлы, пустые каталоги и ошибки чтения.

#### Scenario: Файл не найден
- **GIVEN** пользователь указал несуществующий файл
- **WHEN** запускается извлечение
- **THEN** выводится предупреждение, обработка продолжается для остальных файлов

#### Scenario: Файл заблокирован
- **GIVEN** файл открыт в другом процессе
- **WHEN** запускается извлечение
- **THEN** выводится ошибка чтения, обработка продолжается

## Non-Functional Requirements

### Requirement: Performance (NFR-001)
Система SHALL обрабатывать 1 PDF/DOCX файл с комментариями за ≤ 3 секунды.

#### Scenario: Извлечение из одного файла
- **GIVEN** PDF с 5 аннотациями
- **WHEN** запускается `md-mmd-pdf extract file.pdf`
- **THEN** выполнение занимает ≤ 3 секунды

### Requirement: Cross-Platform Compatibility (NFR-002) <!-- WONTFIX -->
Система SHALL работать на Windows, Linux и macOS без изменений кода.

#### Scenario: Запуск на Linux
- **GIVEN** Linux с Python 3.12+, Pandoc 3.x, XeLaTeX
- **WHEN** запускаются все CLI-команды
- **THEN** все команды выполняются без ошибок

### Requirement: Configuration Flexibility (NFR-003)
Система SHALL позволять изменять шрифты, поля и пути без правки кода.

#### Scenario: Изменение шрифта через конфиг
- **GIVEN** `config.yaml` с `fonts.main: "Times New Roman"`
- **WHEN** запускается генерация PDF
- **THEN** используется Times New Roman вместо Arial

### Requirement: Test Coverage (NFR-004) <!-- WONTFIX -->
Система SHALL иметь ≥ 30 unit-тестов с покрытием критических путей.

#### Scenario: Запуск тестов
- **GIVEN** установлены зависимости (`pip install -e .[dev]`)
- **WHEN** запускается `python -m pytest tests/ -v`
- **THEN** ≥ 30 тестов проходят успешно

### Requirement: Documentation (NFR-005)
Система SHALL иметь README с описанием структуры, команд запуска, поведения на краевых случаях и таблицы платформ.

#### Scenario: Чтение README
- **GIVEN** пользователь открыл `README.md`
- **WHEN** читает документацию
- **THEN** находит: структуру проекта, быстрый старт, требования, таблицу платформ, раздел краевых случаев

### Requirement: Security Baseline (NFR-SEC-001)
Система SHALL не выполнять сетевых запросов и не обрабатывать чувствительные данные.

#### Scenario: Локальная обработка
- **GIVEN** пользователь запускает извлечение комментариев
- **WHEN** выполняется обработка
- **THEN** нет исходящих сетевых соединений, файлы обрабатываются только локально

### Requirement: Unicode Support (NFR-SEC-002)
Система SHALL корректно обрабатывать кириллицу в PDF-аннотациях (UTF-16BE с BOM).

#### Scenario: Извлечение кириллического комментария
- **GIVEN** PDF с аннотацией автора "Роман Соколов" (UTF-16BE)
- **WHEN** запускается извлечение
- **THEN** автор корректно декодируется в "Роман Соколов"
