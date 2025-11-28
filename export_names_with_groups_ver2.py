#!/usr/bin/env python3
# export_names_with_groups_strict.py
# pip install python-docx

from docx import Document
import csv
import re
import sys
from pathlib import Path

# пропустить отчисленных
RE_SKIP = re.compile(r'\bотчислен(?:а)?\b', flags=re.IGNORECASE)
# шаблон "код группы" — буквы (можно кир/лат), опциональный дефис, цифры (например Юр-12, Юр12)
RE_GROUP_CODE = re.compile(r'\b[А-ЯЁA-Za-zЁёА-Яа-я\(\)\s]{1,20}-?\d{1,3}\b')
# удалить даты и очевидные пометки при анализе группы
RE_REMOVE_TOKENS = re.compile(r'(\d{1,2}\.\d{1,2}\.\d{2,4})|гос\.?грант|повт|АСО|УЗ|из\b', flags=re.IGNORECASE)
# разделители: таб или 2+ пробела
RE_TRIM_AFTER = re.compile(r'[\t]| {2,}')

def paragraph_has_bold_and_italic(paragraph):
    for r in paragraph.runs:
        if r.bold is True and r.italic is True:
            return True
    return False

def clean_name(text):
    if not text:
        return ''
    part = RE_TRIM_AFTER.split(text, maxsplit=1)[0]
    return part.strip()

def looks_like_name(text):
    """
    Простая эвристика: Ф.И.О. обычно — 2-4 слова, каждое начинается с заглавной буквы (кириллица).
    Если это так — считаем, что это имя.
    """
    if not text:
        return False
    words = [w for w in re.split(r'\s+', text) if w]
    if not (2 <= len(words) <= 4):
        return False
    # проверка, что первые буквы — кириллические заглавные (или латинские заглавные)
    uppercase_start = all(re.match(r'^[А-ЯЁA-Z]', w) for w in words)
    return uppercase_start

def extract_group_candidate_from_text(text):
    """
    Попытки извлечь корректную группу из произвольного текста:
    1) ищем 'из <группа>' и проверяем
    2) ищем явный код группы по шаблону
    Возвращает очищённую строку группы или None.
    """
    if not text:
        return None
    t = text.strip()
    # удалим служебные токены, чтобы они не мешали
    t_clean = RE_REMOVE_TOKENS.sub(' ', t).strip()

    # 1) попытка: "из Юр-12" или "из Юр-12 УЗ"
    m = re.search(r'из\s+([^\t,;]+)', text, flags=re.IGNORECASE)
    if m:
        cand = m.group(1).strip()
        # отрежем по таб/двойной пробел
        cand = RE_TRIM_AFTER.split(cand, 1)[0].strip()
        if RE_GROUP_CODE.search(cand) and not looks_like_name(cand):
            return RE_GROUP_CODE.search(cand).group(0).strip()

    # 2) попытка найти явный код группы в очищённом тексте
    m2 = RE_GROUP_CODE.search(t_clean)
    if m2:
        cand = m2.group(0).strip()
        if not looks_like_name(cand):
            return cand

    # 3) если параграф — жирный+курсивный и содержит короткую строку — можно вернуть всю строку, но только если код найден
    return None

def extract_names_with_groups(docx_path):
    doc = Document(docx_path)
    paragraphs = list(doc.paragraphs)
    current_group = ''
    results = []

    i = 0
    while i < len(paragraphs):
        para = paragraphs[i]
        txt = para.text.strip()
        if not txt:
            i += 1
            continue

        # Пропускаем явные "отчислен(а)"
        if RE_SKIP.search(txt):
            i += 1
            continue

        # Если параграф — потенциальный заголовок группы: проверим следующую строку и сам параграф
        if paragraph_has_bold_and_italic(para) or re.search(r'отделен|юриспруденц|факультет', txt, flags=re.IGNORECASE):
            # если следующая строка похожа на код группы — возьмём её
            next_txt = paragraphs[i+1].text.strip() if i+1 < len(paragraphs) else ''
            cand = extract_group_candidate_from_text(next_txt)
            if cand:
                current_group = cand
                i += 2
                continue
            # иначе проверим сам параграф на код группы
            cand2 = extract_group_candidate_from_text(txt)
            if cand2:
                current_group = cand2
                i += 1
                continue
            # не нашли валидной группы — не сбрасываем текущую, просто идём дальше
            i += 1
            continue

        # Иногда группа указывается в той же строке (например "...   из Юр-12 УЗ")
        group_from_line = extract_group_candidate_from_text(txt)
        # Но если это имя с пометкой "из Юр-12", group_from_line вернёт Юр-12 — ок
        if group_from_line and not looks_like_name(clean_name(txt)):
            # важно: не присваивать группу если сама строка — это имя (мы не хотим перезаписывать)
            # но в случаях типа "Абилькаримов ...   из Юр-12 УЗ" строка — имя -> looks_like_name True, поэтому ставим группу только если строка не имя
            current_group = group_from_line
            # даже если это строка с группой, возможно это не ФИО, поэтому не сохраняем как имя; идём дальше
            i += 1
            continue

        # Если строка похожа на Ф.И.О. — извлечём имя и сохраним вместе с текущей группой
        if looks_like_name(txt):
            full_name = clean_name(txt)
            results.append((full_name, current_group))
            i += 1
            continue

        # иначе: попытка очистить и проверить — может быть имя с пометками
        cleaned = clean_name(txt)
        if looks_like_name(cleaned):
            results.append((cleaned, current_group))
            i += 1
            continue

        # во всех остальных случаях просто продолжаем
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
        print("Использование: python export_names_with_groups_strict.py input.docx [output.csv]")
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
