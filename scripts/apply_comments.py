#!/usr/bin/env python3
"""
Применяет комментарии из threads.yaml к DOCX,
создавая настоящие «живые» комментарии Word.

Читает comments/threads.yaml, находит параграфы по anchor-тексту
и добавляет комментарии через doc.add_comment().

Использование:
    python scripts/apply_comments.py \\
        --docx document.docx \\
        --yaml comments/threads.yaml \\
        --output document_final.docx

Или обратная совместимость со старым форматом:
    python scripts/apply_comments.py \\
        --docx document.docx \\
        --comments comments_export.md \\
        --output document_final.docx
"""

import argparse
import hashlib
import re
import sys
from pathlib import Path

import yaml

from doc_review_hub.core import (
    compute_anchor_hash,
    load_threads_yaml,
    save_threads_yaml,
)


def compute_anchor_hash(anchor: str) -> str:
    """Вычисляет хеш anchor-текста."""
    return f"sha256:{hashlib.sha256(anchor.encode('utf-8')).hexdigest()[:16]}"


def extract_initials(author: str) -> str:
    """Извлекает инициалы из ФИО."""
    parts = author.split()
    if len(parts) >= 2:
        initials = ''.join(
            p[0] for p in parts[1:] if p and p[0].isalpha()
        )[:2]
        return initials if initials else author[0]
    return author[0] if author else '?'


# --- Новый формат: threads.yaml ---

def apply_from_yaml(
    docx_path: str,
    yaml_path: str,
    output_path: str,
) -> tuple[int, int, int]:
    """
    Применяет комментарии из threads.yaml к DOCX.

    Returns:
        (applied, skipped, orphaned)
    """
    from docx import Document

    # Загружаем threads.yaml
    with open(yaml_path, 'r', encoding='utf-8') as f:
        data = yaml.safe_load(f)

    threads = data.get('threads', [])
    doc = Document(docx_path)

    applied = 0
    skipped = 0
    orphaned = 0

    for thread in threads:
        anchor = thread.get('anchor', '')
        anchor_hash = thread.get('anchor_hash', '')

        # Ищем параграф по anchor-тексту
        matched_para = None
        for para in doc.paragraphs:
            if anchor in para.text[:100]:
                matched_para = para
                break

        if matched_para is None:
            # Anchor не найден — orphaned thread
            print(
                f"[WARN] Anchor не найден: «{anchor}» "
                f"(thread {thread['id']})"
            )
            orphaned += 1
            continue

        # Проверяем anchor_hash (если есть)
        if anchor_hash:
            expected_hash = compute_anchor_hash(anchor)
            if anchor_hash != expected_hash:
                print(
                    f"[WARN] Anchor hash mismatch для {thread['id']}: "
                    f"expected={expected_hash}, stored={anchor_hash}"
                )

        runs = matched_para.runs if matched_para.runs else \
            [matched_para.add_run(matched_para.text)]

        for entry in thread.get('entries', []):
            author = entry.get('author', 'Unknown')
            text = entry.get('text', '')

            if not text:
                continue

            try:
                initials = extract_initials(author)
                doc.add_comment(
                    runs=runs,
                    text=text,
                    author=author,
                    initials=initials,
                )
                applied += 1
            except Exception as e:
                print(f"[WARN] Ошибка при добавлении комментария "
                      f"({author}): {e}")
                skipped += 1

    doc.save(output_path)
    print(f"[OK] Применено: {applied} комментариев")
    if skipped:
        print(f"[WARN] Пропущено: {skipped}")
    if orphaned:
        print(f"[WARN] Orphaned threads: {orphaned}")
    print(f"[OK] Сохранено: {output_path}")

    return applied, skipped, orphaned


# --- Старый формат: comments_export.md ---

def parse_comments_md(md_path: str) -> list:
    """Парсит comments_export.md и возвращает список цепочек."""
    text = Path(md_path).read_text(encoding='utf-8')
    chains = []

    # Разбиваем по "## Цепочка #N"
    blocks = re.split(r'## Цепочка #\d+', text)[1:]
    for block in blocks:
        # Индекс параграфа
        para_match = re.search(
            r'\*\*Привязано к параграфу (\d+)\*\*', block
        )
        para_index = int(para_match.group(1)) - 1 if para_match else None

        # Текст-якорь
        anchor_match = re.search(r'\n>\s*(.+)', block)
        anchor = anchor_match.group(1).strip() if anchor_match else None

        # Комментарии
        comments = []
        comment_blocks = re.split(r'### #\d+ \| ', block)
        for cb in comment_blocks[1:]:
            lines = cb.strip().split('\n')
            if lines:
                author = lines[0].strip()
                text_lines = []
                for line in lines[1:]:
                    line = line.strip()
                    if line.startswith('>'):
                        text_lines.append(line[1:].strip())
                    elif line.startswith('---'):
                        break
                    elif line:
                        text_lines.append(line)
                text = ' '.join(text_lines).strip()
                if text:
                    comments.append({
                        'id': '',
                        'author': author,
                        'text': text,
                    })

        if para_index is not None and comments:
            chains.append({
                'para_index': para_index,
                'anchor': anchor,
                'comments': comments,
            })

    return chains


def apply_from_md(
    docx_path: str,
    comments_md: str,
    output_path: str,
) -> tuple[int, int]:
    """Применяет комментарии из comments_export.md к DOCX."""
    from docx import Document

    doc = Document(docx_path)
    chains = parse_comments_md(comments_md)

    applied = 0
    skipped = 0

    for chain in chains:
        idx = chain['para_index']

        if idx < 0 or idx >= len(doc.paragraphs):
            print(f"[WARN] Параграф {idx} не найден (всего {len(doc.paragraphs)})")
            skipped += len(chain['comments'])
            continue

        para = doc.paragraphs[idx]
        runs = para.runs if para.runs else [para.add_run(para.text)]

        for comment in chain['comments']:
            try:
                initials = extract_initials(comment['author'])
                doc.add_comment(
                    runs=runs,
                    text=comment['text'],
                    author=comment['author'],
                    initials=initials,
                )
                applied += 1
            except Exception as e:
                print(f"[WARN] Ошибка при добавлении комментария "
                      f"к параграфу {idx}: {e}")
                skipped += 1

    doc.save(output_path)
    print(f"[OK] Применено: {applied} комментариев")
    if skipped:
        print(f"[WARN] Пропущено: {skipped} комментариев")
    print(f"[OK] Сохранено: {output_path}")

    return applied, skipped


def main():
    parser = argparse.ArgumentParser(
        description='Применяет комментарии к DOCX из threads.yaml или comments_export.md'
    )
    parser.add_argument(
        '--docx', '-d', required=True,
        help='Входной DOCX (без комментариев)',
    )
    parser.add_argument(
        '--yaml', '-y', '--threads',
        help='threads.yaml (новый формат, предпочтительный)',
    )
    parser.add_argument(
        '--comments', '-c',
        help='comments_export.md (старый формат, устарел)',
    )
    parser.add_argument(
        '--output', '-o', required=True,
        help='Выходной DOCX с комментариями',
    )

    args = parser.parse_args()

    if not Path(args.docx).exists():
        print(f"Error: DOCX not found: {args.docx}", file=sys.stderr)
        sys.exit(1)

    # Определяем формат
    if args.yaml:
        if not Path(args.yaml).exists():
            print(f"Error: YAML not found: {args.yaml}", file=sys.stderr)
            sys.exit(1)
        print(f"Читаем из threads.yaml: {args.yaml}")
        apply_from_yaml(args.docx, args.yaml, args.output)
    elif args.comments:
        if not Path(args.comments).exists():
            print(f"Error: Comments not found: {args.comments}", file=sys.stderr)
            sys.exit(1)
        print(f"Читаем из comments_export.md: {args.comments}")
        apply_from_md(args.docx, args.comments, args.output)
    else:
        parser.error("Необходимо указать --yaml или --comments")


if __name__ == '__main__':
    main()
