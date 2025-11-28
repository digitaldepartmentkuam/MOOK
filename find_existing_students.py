import pandas as pd
import re
import argparse

def try_read_csv(path):
    encodings = ["utf-8", "utf-8-sig", "cp1251", "iso-8859-1"]
    last_err = None
    for enc in encodings:
        try:
            df = pd.read_csv(path, encoding=enc, dtype=str)
            return df, enc
        except Exception as e:
            last_err = e
    raise RuntimeError(f"Не удалось прочитать {path}. Последняя ошибка: {last_err}")

def clean_colname(c):
    if not isinstance(c, str):
        return c
    s = c.replace('\ufeff', '')  # BOM
    s = re.sub(r'[\u00A0\u2007\u202F]', ' ', s)
    return s.strip()

def normalize_for_compare(s):
    if not isinstance(s, str):
        return ''
    s = s.replace('\ufeff', '')
    s = s.strip().lower()
    s = re.sub(r'\.', '', s)
    s = re.sub(r'\s+', ' ', s)
    return s

def find_fio_column(columns, user_provided=None):
    cols_clean = [clean_colname(c) for c in columns]
    cols_norm = [normalize_for_compare(c) for c in cols_clean]

    if user_provided:
        up_norm = normalize_for_compare(user_provided)
        for i, cn in enumerate(cols_norm):
            if cn == up_norm:
                return cols_clean[i]
        for i, cn in enumerate(cols_norm):
            if up_norm in cn or cn in up_norm:
                return cols_clean[i]

    wanted = ['фио студента', 'фио', 'ф.и.о', 'фамилия имя', 
              'fullname', 'full_name', 'full name', 'name', 'имя', 'фамилия']
    for want in wanted:
        for i, cn in enumerate(cols_norm):
            if want in cn:
                return cols_clean[i]

    for i, cn in enumerate(cols_norm):
        if 'name' in cn or 'фам' in cn or 'фио' in cn:
            return cols_clean[i]

    return None

def normalize_person_name(s):
    if not isinstance(s, str):
        return ''
    s = s.strip()
    s = re.sub(r'\s+', ' ', s)
    return s.lower()

def find_existing(first_file, second_file, output_file, fio_arg=None):
    df_first, enc1 = try_read_csv(first_file)
    df_second, enc2 = try_read_csv(second_file)

    df_first.columns = [clean_colname(c) for c in df_first.columns]
    df_second.columns = [clean_colname(c) for c in df_second.columns]

    print(f"\nКолонки первого файла ({first_file}): {df_first.columns.tolist()}")
    print(f"Колонки второго файла ({second_file}): {df_second.columns.tolist()}")

    fio_col = find_fio_column(df_first.columns, user_provided=fio_arg)
    if fio_col is None:
        raise ValueError(
            "❌ Не найдена колонка с ФИО в первом файле.\n"
            f"Доступные колонки: {df_first.columns.tolist()}\n"
            "Попробуй указать вручную с флагом --fio 'ФИО студента'"
        )

    print(f"✅ Используется колонка ФИО: '{fio_col}' (кодировка: {enc1})")

    required_cols = {'firstname', 'lastname', 'username'}
    if not required_cols.issubset(df_second.columns):
        raise ValueError(
            f"❌ Во втором файле должны быть колонки {required_cols}, "
            f"но найдены: {df_second.columns.tolist()}"
        )

    first_names_set = set()
    for v in df_first[fio_col].fillna(''):
        norm = normalize_person_name(str(v))
        if norm:
            first_names_set.add(norm)

    matches = []
    for _, row in df_second.iterrows():
        fn = normalize_person_name(row.get('firstname', ''))
        ln = normalize_person_name(row.get('lastname', ''))
        cand1 = (fn + ' ' + ln).strip()
        cand2 = (ln + ' ' + fn).strip()
        if cand1 in first_names_set or cand2 in first_names_set:
            matches.append({
                'firstname': row.get('firstname', ''),
                'lastname': row.get('lastname', ''),
                'username': row.get('username', '')
            })

    if matches:
        res_df = pd.DataFrame(matches)
        res_df.to_csv(output_file, index=False, encoding='utf-8-sig')
        print(f"✅ Найдено {len(res_df)} совпадений. Сохранено в '{output_file}'.")
    else:
        print("⚠️ Совпадений не найдено.")

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Найти существующих студентов и вывести username.")
    parser.add_argument("first", help="CSV с колонкой ФИО (например to_register.csv)")
    parser.add_argument("second", help="CSV со студентами (firstname, lastname, username)")
    parser.add_argument("output", help="Выходной CSV с совпадениями")
    parser.add_argument("--fio", help="Имя колонки с ФИО, если нужно указать явно")
    args = parser.parse_args()

    find_existing(args.first, args.second, args.output, fio_arg=args.fio)
