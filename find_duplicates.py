import pandas as pd
import argparse

def clean_column_names(cols):
    """Удаляет BOM, пробелы, приводит к нижнему регистру"""
    cleaned = []
    for c in cols:
        if not isinstance(c, str):
            cleaned.append(c)
        else:
            cleaned.append(c.strip().replace('\ufeff', '').lower())
    return cleaned

def find_duplicates(file_new, file_existing, key_column, output_file):
    # читаем оба файла
    df_new = pd.read_csv(file_new, dtype=str).fillna('')
    df_existing = pd.read_csv(file_existing, dtype=str).fillna('')

    # очистим названия столбцов
    df_new.columns = clean_column_names(df_new.columns)
    df_existing.columns = clean_column_names(df_existing.columns)

    # проверим, что указанный столбец есть в обоих файлах
    if key_column.lower() not in df_new.columns:
        raise ValueError(f"❌ В файле {file_new} нет колонки '{key_column}'")
    if key_column.lower() not in df_existing.columns:
        raise ValueError(f"❌ В файле {file_existing} нет колонки '{key_column}'")

    key = key_column.lower()

    # уберем пробелы и приведем к нижнему регистру для надёжного сравнения
    set_existing = set(df_existing[key].str.strip().str.lower())
    duplicates = df_new[df_new[key].str.strip().str.lower().isin(set_existing)]

    print(f"🔍 Найдено {len(duplicates)} совпадений из {len(df_new)} строк.")
    duplicates.to_csv(output_file, index=False, encoding='utf-8-sig')
    print(f"✅ Совпадения сохранены в файл: {output_file}")

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Поиск совпадающих строк между двумя CSV по столбцу.")
    parser.add_argument("new_csv", help="Первый CSV (например, новый список студентов)")
    parser.add_argument("existing_csv", help="Второй CSV (например, все студенты в группах)")
    parser.add_argument("--key", default="full_name", help="Имя столбца, по которому сравнивать (по умолчанию full_name)")
    parser.add_argument("--out", default="duplicates.csv", help="Файл, куда сохранить совпадения")
    args = parser.parse_args()

    find_duplicates(args.new_csv, args.existing_csv, args.key, args.out)
