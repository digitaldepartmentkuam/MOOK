#!/usr/bin/env python3
# export_names_with_groups.py
# Требует: pip install python-docx

from docx import Document
import csv
import re
import sys
from pathlib import Path

RE_SKIP = re.compile(r'\bотчислен(?:а)?\b', flags=re.IGNORECASE)
RE_TRIM_AFTER = re.compile(r'[\t]| {2,}')  # split by tab or 2+ spaces
RE_GROUP_CODE = re.compile(r'[A-ЯA-яA-Za-zёЁ0-9\-–]{1,}\d{1,}')  # пример: Юр-12, ДОк-11 и т.п.

def paragraph_has_bold_and_italic(paragraph):
    """
    Возвращает True, если в параграфе есть хотя бы один run, у которого одновременно bold и italic = True.
    (python-docx может возвращать None, значит не явное значение — проверяем на True)
    """
    for r in paragraph.runs:
        if r.bold is True and r.italic is True:
            return True
    return False

def looks_like_group_code(text):
    """Простая проверка: есть ли в тексте шаблон с дефисом+цифрой или буквы+число (Юр-12, ДОк-11, ФКСр-2 и т.п.)."""
    if not text:
        return False
    return bool(RE_GROUP_CODE.search(text))

def is_possible_group_heading(paragraph_text, paragraph):
    """
    Дополнительная эвристика: если параграф содержит слова 'отделение' или 'Юриспруденция' (т.е. полное название),
    и следующая строка — код группы (например 'Юр-12'), будем считать это заголовком группы (возьмём вторую строку).
    Или если параграф форматирован жирно+курсивно — это тоже группа.
    """
    low = paragraph_text.lower()
    if paragraph_has_bold_and_italic(paragraph):
        return True
    if 'отделен' in low or 'юриспруденц' in low or re.search(r'\b[А-ЯЁа-яё]+\s*\(', paragraph_text):
        return True
    return False

def clean_name(text):
    """
    Оставляет только начальную часть строки до таба или двойного пробела (как в примерах).
    Удаляет ведущие/замыкающие пробелы.
    """
    if not text:
        return ''
    part = RE_TRIM_AFTER.split(text, maxsplit=1)[0]
    return part.strip()

def looks_like_name(text):
    """
    Простая эвристика: строка содержит минимум 2 слова (фамилия и имя), и не содержит ключевых слов типа 'заочное', 'грант' и т.п.
    """
    if not text:
        return False
    # пропускаем явные служебные пометки
    if re.search(r'\b(заочн|грант|приказ|акад|перев|из )', text, flags=re.IGNORECASE):
        # но всё равно если это явно имя - вернём True ниже
        pass
    words = [w for w in re.split(r'\s+', text) if w.strip()]
    return len(words) >= 2 and not RE_SKIP.search(text)

def extract_names_with_groups(docx_path):
    doc = Document(docx_path)
    paragraphs = list(doc.paragraphs)
    current_group = ''  # группа действует на последующие строки до новой группы
    results = []  # list of (full_name, group)

    i = 0
    while i < len(paragraphs):
        para = paragraphs[i]
        txt = para.text.strip()
        if not txt:
            i += 1
            continue

        # 1) Определяем — это строка заголовка группы?
        if is_possible_group_heading(txt, para):
            # если заголовок состоит из двух строк, часто следующая параграф — код группы (короткий: Юр-12)
            next_txt = paragraphs[i+1].text.strip() if i+1 < len(paragraphs) else ''
            if next_txt and looks_like_group_code(next_txt):
                current_group = next_txt
                i += 2
                continue
            # иначе, если сам параграф содержит код, используем его, иначе используем сам текст (но пользователь просил вторую строку, поэтому предпочтение — следующая)
            if looks_like_group_code(txt):
                current_group = txt
                i += 1
                continue
            # если нет кода — сохраняем whole heading as group (fallback)
            current_group = txt
            i += 1
            continue

        # 2) Строки с пометкой 'отчислен' пропускаем
        if RE_SKIP.search(txt):
            i += 1
            continue

        # 3) Попробуем определить — это имя?
        # Часто имя — это отдельная строка с минимум 2 словами
        if looks_like_name(txt):
            full_name = clean_name(txt)
            # Дополнительно: если имя всё ещё содержит слова-пометки (напр., 'заочное отделение' и т.п.)
            # можно дополнительно удалить явные окончания после двух-трёх слов, но это рискованно — поэтому пока только split-by-tab/2-spaces
            results.append((full_name, current_group))
            i += 1
            continue

        # 4) В остальных случаях — просто пропускаем
        i += 1

    return results

def save_to_csv(rows, out_path):
    with open(out_path, 'w', newline='', encoding='utf-8') as f:
        writer = csv.writer(f)
        writer.writerow(['full_name', 'group'])
        for name, group in rows:
            writer.writerow([name, group])

def main():
    if len(sys.argv) < 2:
        print("Использование: python export_names_with_groups.py input.docx [output.csv]")
        sys.exit(1)

    input_path = Path(sys.argv[1])
    if not input_path.exists():
        print(f"Файл не найден: {input_path}")
        sys.exit(1)

    output_path = Path(sys.argv[2]) if len(sys.argv) >= 3 else input_path.with_name(input_path.stem + '_students.csv')

    rows = extract_names_with_groups(input_path)
    if not rows:
        print("Не найдено подходящих Ф.И.О. по заданным правилам.")
    else:
        save_to_csv(rows, output_path)
        print(f"Экспортировано {len(rows)} записей в {output_path}")

if __name__ == '__main__':
    main()
