# file: make_users_csv_auto.py
import pandas as pd
import re
import random
import string
import argparse
import difflib

CYR_TO_LAT = {
    'А':'A','Б':'B','В':'V','Г':'G','Д':'D','Е':'E','Ё':'E','Ж':'J','З':'Z',
    'И':'I','Й':'Y','К':'K','Л':'L','М':'M','Н':'N','О':'O','П':'P','Р':'R',
    'С':'S','Т':'T','У':'U','Ф':'F','Х':'Kh','Ц':'Ts','Ч':'Ch','Ш':'Sh','Щ':'Sh',
    'Ъ':'','Ы':'Y','Ь':'','Э':'E','Ю':'U','Я':'Ya', 'Ә': 'A', 'Қ': 'Q', 'Ұ': 'U',
    'Ғ': 'G', 'Ң': 'N', 'Ө': 'O', 'Ү': 'U', 'І': 'I', 'Һ': 'H'
}
CYR_TO_LAT.update({k.lower(): v.lower() for k, v in list(CYR_TO_LAT.items())})

def translit(text: str) -> str:
    if not isinstance(text, str):
        return ''
    text = text.strip()
    res = ''.join(CYR_TO_LAT.get(ch, ch) for ch in text)
    res = re.sub(r'[^A-Za-z0-9]+', '', res)
    return res

def make_password(length=8):
    return "12345678Pass!"

def clean_colname(c):
    if not isinstance(c, str):
        return c
    return c.strip().replace('\ufeff','')

def find_fio_column(columns, wanted_names=None):
    """Ищем подходящую колонку по списку желаемых имён (регистронезависимо), 
       или по близким совпадениям (difflib)."""
    cols_clean = [clean_colname(c) for c in columns]
    cols_lower = [c.lower() for c in cols_clean]
    if wanted_names is None:
        wanted_names = ['ф.И.О', 'ф.и.о', 'фио', 'фамилия имя', 'fullname', 'full_name', 'name', 'full name', 'fullName']
    # try exact lower match
    for want in wanted_names:
        want_l = want.lower()
        if want_l in cols_lower:
            return cols_clean[cols_lower.index(want_l)]
    # try fuzzy match
    matches = difflib.get_close_matches('full_name', cols_clean, n=1, cutoff=0.6)
    if matches:
        return matches[0]
    # try any column containing 'name' or 'фам'
    for i, c in enumerate(cols_lower):
        if 'name' in c or 'фам' in c or 'фио' in c:
            return cols_clean[i]
    return None

def process_csv(input_csv: str, output_csv: str, fio_column_arg: str = None, domain: str = 'mail.com'):
    # Попробуем разные кодировки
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
        raise RuntimeError(f'Не удалось прочитать {input_csv}. Последняя ошибка: {last_err}')

    # очистка названий колонок
    df.columns = [clean_colname(c) for c in df.columns]

    # определить колонку ФИО
    if fio_column_arg and fio_column_arg in df.columns:
        fio_col = fio_column_arg
    else:
        # попробуем найти автоматически
        fio_col = find_fio_column(df.columns)
        if fio_column_arg and fio_column_arg.lower() in [c.lower() for c in df.columns]:
            # если пользователь передал имя колонки в другом регистре
            fio_col = [c for c in df.columns if c.lower() == fio_column_arg.lower()][0]

    if fio_col is None:
        # покажем пользователю список доступных колонок и выкидываем понятное исключение
        available = ", ".join(f"'{c}'" for c in df.columns)
        raise ValueError(f'Не найдена колонка с Ф.И.О. Доступные колонки: {available}. '
                         'Запусти с параметром --fio и укажи точное имя (например --fio full_name).')

    usernames, passwords, firstnames, lastnames, emails = [], [], [], [], []

    for idx, fio in enumerate(df[fio_col].fillna(''), start=1):
        tokens = [t for t in re.split(r'\s+', str(fio).strip()) if t]
        lastname = tokens[0] if len(tokens) >= 1 else ''
        firstname = tokens[1] if len(tokens) >= 2 else ''

        lat_last = translit(lastname).lower()
        lat_first = translit(firstname).lower()

        if not lat_last:
            lat_last = 'unknown'
        if not lat_first:
            lat_first = 'user'

        local_part = f"{lat_last}.{lat_first}"
        username = f"{local_part}@{domain}"
        email = username
        password = make_password()

        usernames.append(username)
        passwords.append(password)
        firstnames.append(firstname)
        lastnames.append(lastname)
        emails.append(email)

    out_df = pd.DataFrame({
        'username': usernames,
        'password': passwords,
        'firstname': firstnames,
        'lastname': lastnames,
        'email': emails
    })

    out_df.to_csv(output_csv, index=False, encoding='utf-8-sig')
    print(f"Создан файл: {output_csv} ({len(out_df)} строк). Использована кодировка: {used_enc}. Колонка ФИО: '{fio_col}'")

if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('input', help='входной CSV')
    parser.add_argument('output', help='выходной CSV')
    parser.add_argument('--fio', help='имя колонки с Ф.И.О (точно, например full_name)')
    parser.add_argument('--domain', default='mail.com', help='домен для email (по умолчанию mail.com)')
    args = parser.parse_args()

    process_csv(args.input, args.output, fio_column_arg=args.fio, domain=args.domain)
