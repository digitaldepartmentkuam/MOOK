import csv

FULL = 'ouptput_with_groupes_full.csv'
MAIN = 'output_with_group.csv'
RESULT = 'not_in_main.csv'

# Читаем полный файл
with open(FULL, encoding='utf-8') as f:
    reader = list(csv.reader(f))
    full_header, *full_rows = reader

# Читаем основной файл
with open(MAIN, encoding='utf-8') as f:
    reader = list(csv.reader(f))
    main_header, *main_rows = reader

# Сравниваем по всей строке, либо по полю (например, full_name)
# Здесь пример сравнения по полю full_name
main_fullnames = {row[0] for row in main_rows}
diff_rows = [row for row in full_rows if row[0] not in main_fullnames]

# Сохраняем результат
with open(RESULT, 'w', newline='', encoding='utf-8') as f:
    writer = csv.writer(f)
    writer.writerow(full_header)
    writer.writerows(diff_rows)

print(f'Готово! Создан файл: {RESULT}')