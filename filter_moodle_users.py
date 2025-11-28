import pandas as pd
import argparse

# === FILES ===
parser = argparse.ArgumentParser(
    description='Фильтрация пользователей Moodle. Два входных файла + вывод в csv.'
)
parser.add_argument('all_csv', help='CSV файл: Все пользователи')
parser.add_argument('reg_csv', help='CSV файл: Зарегистрированные пользователи')
parser.add_argument('--output', '-o', default='buffer_output.csv', help='CSV файл вывода результата (по умолчанию buffer_output.csv)')
args = parser.parse_args()

file_all = args.all_csv
file_reg = args.reg_csv
buffer_output = args.output

# === LOAD CSV FILES ===
df_all = pd.read_csv(file_all)
df_reg = pd.read_csv(file_reg)

# === NORMALIZE NAMES FOR COMPARISON ===
df_all['firstname_norm'] = df_all['Имя'].str.lower().str.strip()
df_all['lastname_norm'] = df_all['Фамилия'].str.lower().str.strip()
df_all['fio_key_1'] = df_all['firstname_norm'] + ' ' + df_all['lastname_norm']
df_all['fio_key_2'] = df_all['lastname_norm'] + ' ' + df_all['firstname_norm']

df_reg['firstname_norm'] = df_reg['firstname'].str.lower().str.strip()
df_reg['lastname_norm'] = df_reg['lastname'].str.lower().str.strip()
df_reg['fio_key'] = df_reg['firstname_norm'] + ' ' + df_reg['lastname_norm']

# === STEP 1: FIND MATCHING ROWS BY NAME+SURNAME (IN ANY ORDER) ===
mask_fio1 = df_all['fio_key_1'].isin(df_reg['fio_key'])
mask_fio2 = df_all['fio_key_2'].isin(df_reg['fio_key'])
mask = mask_fio1 | mask_fio2

# === STEP 2: SAVE MATCHED ROWS INTO BUFFER ===
buffer = df_all[mask].copy()

# === STEP 3: REMOVE ROWS FROM BUFFER IF THEIR USERNAME EXISTS IN SECOND FILE ===
registered_usernames = set(df_reg['username'].str.lower().str.strip())
buffer = buffer[~buffer['Логин'].str.lower().str.strip().isin(registered_usernames)]

# === STEP 4: SAVE RESULT ===
buffer.to_csv(buffer_output, index=False)

print("Готово! Результат записан в:", buffer_output)
print("Количество строк в буфере:", len(buffer))
