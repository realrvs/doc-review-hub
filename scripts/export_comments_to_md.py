#!/usr/bin/env python3
"""
Экспорт комментариев из DOCX в Markdown и YAML.

Экспортирует комментарии из DOCX, привязанные к параграфам,
в структурированный формат.

Использование:
    # Первичный экспорт (создаёт threads.yaml)
    python scripts/export_comments_to_md.py \\
        --docx document.docx \\
        --yaml comments/threads.yaml

    # Мёрж в существующий threads.yaml (обновляет + добавляет новые)
    python scripts/export_comments_to_md.py \\
        --docx document.docx \\
        --yaml comments/threads.yaml \\
        --merge

    # Только Markdown
    python scripts/export_comments_to_md.py \\
        --docx document.docx \\
        --md comments_export.md
"""

import argparse
import hashlib
import re
import sys
import xml.etree.ElementTree as ET
from datetime import datetime, timezone
from pathlib import Path

import yaml

from doc_review_hub.core import (
    compute_anchor_hash,
    load_threads_yaml,
    save_threads_yaml,
    find_thread_by_anchor,
    find_entry_by_source_id,
)


COMMENT_NS = 'http://schemas.openxmlformats.org/wordprocessingml/2006/main'
COMMENT_ATTR = '{' + COMMENT_NS + '}'


# === Экстракция из DOCX ===


def extract_comments_from_docx(docx_path: str) -> list:
    """Извлекает комментарии из DOCX с source_id (w:id)."""
    import zipfile

    with zipfile.ZipFile(docx_path, 'r') as zf:
        xml_content = zf.read('word/comments.xml')
        tree = ET.fromstring(xml_content)

    comments = {}
    for c in tree.findall(f'{COMMENT_ATTR}comment'):
        cid = c.get(f'{COMMENT_ATTR}id')
        author = c.get(f'{COMMENT_ATTR}author', 'Unknown')
        text = ''
        for t in c.iter(f'{COMMENT_ATTR}t'):
            if t.text:
                text += t.text
        comments[cid] = {
            'source_id': cid,
            'author': author,
            'text': text.strip(),
            'timestamp': datetime.now(timezone.utc).isoformat(),
        }

    return comments


def extract_paragraphs_with_comments(docx_path: str) -> list:
    """Извлекает параграфы с привязанными комментариями."""
    import zipfile
    import re

    with zipfile.ZipFile(docx_path, 'r') as zf:
        doc_xml = zf.read('word/document.xml')
        doc_tree = ET.fromstring(doc_xml)

    result = []
    para_idx = 0
    for p in doc_tree.iter('{%s}p' % COMMENT_NS):
        text_parts = []
        has_comment_ref = False
        comment_ids = []

        for run in p:
            if 'r' in run.tag:
                for child in run:
                    if 'commentReference' in child.tag:
                        has_comment_ref = True
                        cid = child.attrib.get('{%s}id' % COMMENT_NS)
                        if not cid:
                            m = re.search(
                                r'w:id="(\d+)"',
                                ET.tostring(child, encoding='unicode'),
                            )
                            if m:
                                cid = m.group(1)
                        if cid:
                            comment_ids.append(cid)
                    elif 't' in child.tag:
                        if child.text:
                            text_parts.append(child.text)

        para_text = ''.join(text_parts).strip()

        if has_comment_ref and comment_ids:
            result.append({
                'index': para_idx,
                'text': para_text,
                'comment_ids': comment_ids,
            })

        para_idx += 1

    return result


def build_comment_tree(paragraphs: list, comments: dict) -> list:
    """Строит дерево комментариев по цепочкам."""
    chains = []
    for para in paragraphs:
        para_comments = []
        for cid in para['comment_ids']:
            if cid in comments:
                para_comments.append(comments[cid])

        chains.append({
            'paragraph_text': para['text'],
            'paragraph_index': para['index'],
            'comments': para_comments,
        })

    return chains


# === Генерация выходных файлов ===


def generate_md(chains: list, output_path: str) -> None:
    """Генерирует Markdown-файл."""
    lines = []
    lines.append("# Комментарии к документу")
    lines.append("")
    lines.append(f"Всего комментариев: {sum(len(c['comments']) for c in chains)}")
    lines.append(f"Цепочек обсуждений: {len(chains)}")
    lines.append("")
    lines.append("---")
    lines.append("")

    chain_num = 0
    for chain in chains:
        if not chain['comments']:
            continue

        chain_num += 1

        lines.append(f"## Цепочка #{chain_num}")
        lines.append("")
        lines.append(f"**Привязано к параграфу {chain['paragraph_index']}**")
        lines.append("")
        lines.append(f"> {chain['paragraph_text']}")
        lines.append("")

        for comment in chain['comments']:
            lines.append(f"### #{comment['source_id']} | {comment['author']}")
            lines.append("")
            lines.append(f"> {comment['text']}")
            lines.append("")

        lines.append("---")
        lines.append("")

    lines.append("## Сводка по авторам")
    lines.append("")
    author_counts = {}
    for chain in chains:
        for comment in chain['comments']:
            author = comment['author']
            author_counts[author] = author_counts.get(author, 0) + 1

    for author, count in sorted(author_counts.items(), key=lambda x: -x[1]):
        lines.append(f"- **{author}**: {count} комментарий(ев)")
    lines.append("")

    output = Path(output_path)
    output.write_text('\n'.join(lines), encoding='utf-8')
    print(f"[OK] Markdown создан: {output_path}")
    print(f"  Цепочек: {chain_num}")
    print(f"  Всего комментариев: {sum(len(c['comments']) for c in chains)}")


def generate_yaml(chains: list, output_path: str) -> None:
    """Генерирует YAML-файл с threads.yaml структурой."""
    threads = []
    thread_num = 0

    for chain in chains:
        if not chain['comments']:
            continue

        thread_num += 1
        thread_id = f"TH-{thread_num:03d}"

        source_ids = [c['source_id'] for c in chain['comments'] if c['source_id']]

        anchor = chain['paragraph_text'][:100]
        anchor_hash = f"sha256:{hashlib.sha256(anchor.encode('utf-8')).hexdigest()[:16]}"

        entries = []
        for i, comment in enumerate(chain['comments']):
            entry_id = f"C-{thread_num * 100 + i + 1:03d}"
            parent_id = None
            if i > 0:
                parent_id = entries[-1]['id']

            entries.append({
                'id': entry_id,
                'source_id': comment['source_id'],
                'author': comment['author'],
                'timestamp': comment['timestamp'],
                'text': comment['text'],
                'parent_id': parent_id,
            })

        threads.append({
            'id': thread_id,
            'anchor': anchor,
            'anchor_hash': anchor_hash,
            'status': 'open',
            'created': datetime.now(timezone.utc).isoformat(),
            'source_ids': source_ids,
            'entries': entries,
        })

    yaml_data = {'threads': threads}

    output = Path(output_path)
    with open(output, 'w', encoding='utf-8') as f:
        yaml.dump(yaml_data, f, allow_unicode=True, default_flow_style=False)

    print(f"[OK] YAML создан: {output_path}")
    print(f"  Threads: {len(threads)}")


# === Мёрж ===


def compute_anchor_hash(anchor: str) -> str:
    """Вычисляет хеш anchor-текста."""
    return f"sha256:{hashlib.sha256(anchor.encode('utf-8')).hexdigest()[:16]}"


def find_thread_by_anchor(threads: list, anchor: str) -> dict | None:
    """Находит thread по anchor-тексту."""
    for thread in threads:
        if thread['anchor'] == anchor:
            return thread
    return None


def find_entry_by_source_id(thread: dict, source_id: str) -> dict | None:
    """Находит entry по source_id внутри thread."""
    for entry in thread['entries']:
        if entry.get('source_id') == source_id:
            return entry
    return None


def merge_into_threads(
    docx_comments: list,
    threads_data: dict,
) -> tuple[dict, list]:
    """
    Мёржит комментарии из DOCX в threads.yaml.

    Algorithm:
    1. w:id в source_ids thread → обновить entry
    2. w:id новый, anchor+author совпадают → добавить entry
    3. w:id новый, anchor новый → новый thread
    4. w:id пропал → orphaned
    """
    threads = threads_data.get('threads', [])
    actions = []

    # Создаём map: source_id → thread
    source_to_thread = {}
    for thread in threads:
        for entry in thread['entries']:
            sid = entry.get('source_id')
            if sid:
                source_to_thread[sid] = thread

    # Process new/updated comments from DOCX
    for comment in docx_comments:
        source_id = comment['source_id']
        anchor = comment['anchor']
        author = comment['author']
        text = comment['text']
        timestamp = comment['timestamp']

        # Step 1: existing entry in existing thread?
        existing_thread = source_to_thread.get(source_id)
        if existing_thread:
            entry = find_entry_by_source_id(existing_thread, source_id)
            if entry:
                entry['text'] = text
                entry['timestamp'] = timestamp
                actions.append(f"UPDATE {source_id} in {existing_thread['id']}")
                continue

        # Step 2: find thread by anchor
        thread = find_thread_by_anchor(threads, anchor)

        if thread:
            if source_id not in thread['source_ids']:
                thread['source_ids'].append(source_id)

            existing_entry = find_entry_by_source_id(thread, source_id)
            if existing_entry:
                existing_entry['text'] = text
                # Не обновляем timestamp — для идемпотентности
                actions.append(f"UPDATE {source_id} in {thread['id']}")
            else:
                new_id = f"C-{len(threads) * 100 + len(thread['entries']) + 1:03d}"
                parent_id = thread['entries'][-1]['id'] if thread['entries'] else None
                thread['entries'].append({
                    'id': new_id,
                    'source_id': source_id,
                    'author': author,
                    'timestamp': timestamp,
                    'text': text,
                    'parent_id': parent_id,
                })
                actions.append(f"ADD entry {new_id} to {thread['id']}")
        else:
            # Step 3: create new thread
            new_thread_id = f"TH-{len(threads) + 1:03d}"
            new_entry_id = f"C-{(len(threads) + 1) * 100 + 1:03d}"
            threads.append({
                'id': new_thread_id,
                'anchor': anchor,
                'anchor_hash': compute_anchor_hash(anchor),
                'status': 'open',
                'created': timestamp,
                'source_ids': [source_id],
                'entries': [{
                    'id': new_entry_id,
                    'source_id': source_id,
                    'author': author,
                    'timestamp': timestamp,
                    'text': text,
                    'parent_id': None,
                }],
            })
            actions.append(f"NEW thread {new_thread_id}")

    # Step 4: check for orphaned comments
    all_docx_ids = {c['source_id'] for c in docx_comments}
    for thread in threads:
        for entry in thread['entries']:
            sid = entry.get('source_id')
            if sid and sid not in all_docx_ids:
                if thread.get('status') != 'orphaned':
                    thread['status'] = 'orphaned'
                actions.append(f"ORPHAN {sid} in {thread['id']}")

    threads_data['threads'] = threads
    return threads_data, actions


def save_yaml(threads_data: dict, output_path: str) -> None:
    """Сохраняет threads_data в YAML."""
    output = Path(output_path)
    with open(output, 'w', encoding='utf-8') as f:
        yaml.dump(threads_data, f, allow_unicode=True, default_flow_style=False)
    print(f"[OK] {output} обновлён ({len(threads_data.get('threads', []))} threads)")


# === Main ===


def main():
    parser = argparse.ArgumentParser(
        description='Экспорт комментариев из DOCX в Markdown и YAML'
    )
    parser.add_argument(
        '--docx', '-d', required=True,
        help='Входной DOCX с комментариями',
    )
    parser.add_argument(
        '--md', '-m', default=None,
        help='Выходной Markdown (по умолчанию: comments_export.md)',
    )
    parser.add_argument(
        '--yaml', '-y', default='comments/threads.yaml',
        help='Выходной YAML (по умолчанию: comments/threads.yaml)',
    )
    parser.add_argument(
        '--merge', action='store_true',
        help='Мёрж в существующий threads.yaml (не перезапись)',
    )

    args = parser.parse_args()

    if not Path(args.docx).exists():
        print(f"Error: DOCX not found: {args.docx}", file=sys.stderr)
        sys.exit(1)

    # Извлекаем комментарии из DOCX
    print("Извлечение комментариев из DOCX...")
    comments = extract_comments_from_docx(args.docx)
    print(f"  Найдено {len(comments)} комментариев")

    print("\nИзвлечение параграфов с привязками...")
    paragraphs = extract_paragraphs_with_comments(args.docx)
    print(f"  Найдено {len(paragraphs)} привязок")

    print("\nПостроение цепочек...")
    chains = build_comment_tree(paragraphs, comments)

    # Markdown (всегда генерируем, если запрошено)
    if args.md:
        print("\nГенерация Markdown...")
        generate_md(chains, args.md)

    # YAML
    if args.yaml:
        if args.merge:
            # Мёрж в существующий YAML
            print("\nМёрж в существующий threads.yaml...")
            yaml_path = Path(args.yaml)
            if yaml_path.exists():
                with open(yaml_path, 'r', encoding='utf-8') as f:
                    threads_data = yaml.safe_load(f)
            else:
                threads_data = {'threads': []}

            # Подготавливаем comments для merge (нужны anchor + timestamp)
            merge_comments = []
            for chain in chains:
                for comment in chain['comments']:
                    c = dict(comment)
                    c['anchor'] = chain['paragraph_text']
                    merge_comments.append(c)

            threads_data, actions = merge_into_threads(merge_comments, threads_data)

            print(f"\nИзменения ({len(actions)}):")
            for action in actions:
                print(f"  - {action}")

            save_yaml(threads_data, args.yaml)
        else:
            # Первичная генерация
            print("\nГенерация YAML...")
            generate_yaml(chains, args.yaml)


if __name__ == '__main__':
    main()
