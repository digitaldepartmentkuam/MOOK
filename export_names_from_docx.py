#!/usr/bin/env python3
# export_names_from_docx.py
# Требует: pip install python-docx

from docx import Document
import csv
import re
import sys
from pathlib import Path

def is_numbered_paragraph(paragraph):
    """
    Попытка определить, является ли параграф элементом нумерованного/маркированного списка.
    python-docx не даёт прямого public API для этого, поэтому проверяем наличие numPr в xml.
    """
    p = paragraph._p
    pPr = getattr(p, "pPr", None)
    if pPr is None:
        return False
    numPr = getattr(pPr, "numPr", None)
    return numPr is not None

def strip_leading_numbering(text):
    """
    Убирает ведущую нумерацию вида "1. ", "1) ", "1 - " или "1) Иванов..." и лишние пробелы.
    """
    return re.sub(r'^\s*\d+\s*[\.\)\-:]*\s*', '', text).strip()

def extract_numbered_paragraphs(docx_path):
    doc = Document(docx_path)
    items = []
    for para in doc.paragraphs:
        if is_numbered_paragraph(para):
            txt = para.text.strip()
            if not txt:
                continue
            txt = strip_leading_numbering(txt)
            if txt: 
                items.append(txt)
    return items

def save_to_csv(items, out_path):
    with open(out_path, 'w', newline='', encoding='utf-8') as f:
        writer = csv.writer(f)
        writer.writerow(['index', 'full_name'])
        for i, name in enumerate(items, start=1):
            writer.writerow([i, name])

def main():
    if len(sys.argv) < 2:
        print("Использование: python export_names_from_docx.py input.docx [output.csv]")
        sys.exit(1)

    input_path = Path(sys.argv[1])
    if not input_path.exists():
        print(f"Файл не найден: {input_path}")
        sys.exit(1)

    output_path = Path(sys.argv[2]) if len(sys.argv) >= 3 else input_path.with_suffix('.csv')

    items = extract_numbered_paragraphs(input_path)
    if not items:
        print("Не найдено элементов нумерованного списка в документе.")
    else:
        save_to_csv(items, output_path)
        print(f"Экспортировано {len(items)} записей в {output_path}")

if __name__ == "__main__":
    main()
