#!/usr/bin/env python3
# make_users_with_group.py
"""
Скрипт читает CSV с колонками full_name и group (по умолчанию),
разбирает full_name на firstname/lastname, формирует username и password,
и сохраняет выходной CSV с колонками:
username, password, firstname, lastname, full_name, group
"""

import pandas as pd
import re
import random
import string
import argparse
import difflib

# --- Простейшая таблица транслитерации кириллицы -> латиница ---
CYR_TO_LAT = {
    'А':'A','Б':'B','В':'V','Г':'G','Д':'D','Е':'E','Ё':'E','Ж':'J','З':'Z',
    'И':'I','Й':'Y','К':'K','Л':'L','М':'M','Н':'N','О':'O','П':'P','Р':'R',
    'С':'S','Т':'T','У':'U','Ф':'F','Х':'Kh','Ц':'Ts','Ч':'Ch','Ш':'Sh','Щ':'Sh',
    'Ъ':'','Ы':'Y','Ь':'','Э':'E','Ю':'U','Я':'Ya', 'Ә': 'A', 'Қ': 'Q', 'Ұ': 'U',
    'Ғ': 'G', 'Ң': 'N', 'Ө': 'O', 'Ү': 'U', 'І': 'I', 'Һ': 'H'
}
CYR_TO_LAT.update({k.lower(): v.lower() for k, v in list(CYR_TO_LAT.items())})

def translit(text: str) -> str:
    """Транслитерирует строку - оставляет латинские буквы/цифры, убирает лишнее."""
    if not isinstance(text, str):
        return ''
    text = text.strip()
    result = []
    for ch in text:
        if ch in CYR_TO_LAT:
            result.append(CYR_TO_LAT[ch])
        else:
            # разрешаем латинские буквы и цифры
            if re.match(r'[A-Za-z0-9]', ch):
                result.append(ch)
            # пробелы и прочее опускаем
    s = ''.join(result)
    s = re.sub(r'[^A-Za-z0-9._-]', '', s)
    return s

def make_password(length=8):
    return "12345678Pass!"

def clean_colname(c):
    if not isinstance(c, str):
        return c
    return c.strip().replace('\ufeff','')

def find_column(columns, candidates):
    """
    Попытка найти колонку среди списка candidates (регистронезависимо).
    Вернёт имя колонки из columns или None.
    """
    cols_clean = [clean_colname(c) for c in columns]
    cols_lower = [c.lower() for c in cols_clean]
    for cand in candidates:
        if cand.lower() in cols_lower:
            return cols_clean[cols_lower.index(cand.lower())]
    # fuzzy: попробуем близкое совпадение с 'full' или 'name' или 'group'
    for cand in candidates:
        matches = difflib.get_close_matches(cand, cols_clean, n=1, cutoff=0.6)
        if matches:
            return matches[0]
    # try contains heuristics
    for i,c in enumerate(cols_lower):
        for cand in ['name','full','фио','фамил','group','групп']:
            if cand in c:
                return cols_clean[i]
    return None

def process_csv(input_csv, output_csv, fio_arg=None, group_arg=None, domain='mail.com'):
    # пробуем кодировки
    encodings = ["utf-8", "utf-8-sig", "cp1251", "iso-8859-1"]
    df = None
    used_enc = None
    last_err = None
    for enc in encodings:
        try:
            df = pd.read_csv(input_csv, encoding=enc, dtype=str)
            used_enc = enc
            break
        except Exception as e:
            last_err = e
    if df is None:
        raise RuntimeError(f"Не удалось прочитать {input_csv}. Последняя ошибка: {last_err}")

    # очистка названий колонок
    df.columns = [clean_colname(c) for c in df.columns]

    # определить колонку full_name и group
    fio_candidates = ['full_name', 'fullname', 'full name', 'ф.И.О', 'фио', 'fio', 'name']
    group_candidates = ['group', 'группа', 'grp']

    fio_col = None
    group_col = None

    if fio_arg:
        # если пользователь указал, попытаться сопоставить в любом регистре
        matches = [c for c in df.columns if isinstance(c, str) and c.lower() == fio_arg.lower()]
        if matches:
            fio_col = matches[0]
    if not fio_col:
        fio_col = find_column(df.columns, fio_candidates)

    if group_arg:
        matches = [c for c in df.columns if isinstance(c, str) and c.lower() == group_arg.lower()]
        if matches:
            group_col = matches[0]
    if not group_col:
        group_col = find_column(df.columns, group_candidates)

    if fio_col is None:
        available = ", ".join(f"'{c}'" for c in df.columns)
        raise ValueError(f"Не найдена колонка с полным Ф.И.О. Доступные колонки: {available}. "
                         "Укажи её через --fio если нужно.")

    if group_col is None:
        # если группы нет в файле — будем писать пустую колонку group
        print("⚠️ Колонка группы не найдена в входном файле — в выходной файл будет добавлена пустая колонка 'group'.")
    
    # подготовка выходных списков
    usernames = []
    passwords = []
    full_names = []
    groups = []

    for idx, row in df.iterrows():
        fio_value = str(row.get(fio_col, '')).strip()
        full_names.append(fio_value)

        tokens = [t for t in re.split(r'\s+', fio_value) if t]
        lastname = tokens[0] if len(tokens) >= 1 else ''
        firstname = tokens[1] if len(tokens) >= 2 else ''

        lat_last = translit(lastname).lower() or 'unknown'
        lat_first = translit(firstname).lower() or 'user'

        local_part = f"{lat_last}.{lat_first}"
        username = f"{local_part}@{domain}"
        password = make_password()

        group_value = ''
        if group_col and group_col in df.columns:
            group_value = str(row.get(group_col, '')).strip()

        usernames.append(username)
        passwords.append(password)
        groups.append(group_value)

    out_df = pd.DataFrame({
        'username': usernames,
        'password': passwords,
        'full_name': full_names,
        'group': groups
    })

    out_df.to_csv(output_csv, index=False, encoding='utf-8-sig')
    print(f"Готово — создан файл: {output_csv} ({len(out_df)} строк). Использована кодировка: {used_enc}. Колонка ФИО: '{fio_col}'"
          + (f", колонка group: '{group_col}'." if group_col else "."))

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Создать CSV с username/password/firstname/lastname/full_name/group")
    parser.add_argument("input", help="входной CSV")
    parser.add_argument("output", help="выходной CSV")
    parser.add_argument("--fio", help="имя колонки с полным Ф.И.О. (по умолчанию full_name или похожие)")
    parser.add_argument("--group", help="имя колонки с группой (по умолчанию group или похожие)")
    parser.add_argument("--domain", default="mail.com", help="домен для username (по умолчанию mail.com)")
    args = parser.parse_args()

    process_csv(args.input, args.output, fio_arg=args.fio, group_arg=args.group, domain=args.domain)
