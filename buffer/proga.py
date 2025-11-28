import pandas as pd
import re
import tkinter as tk
from tkinter import filedialog, messagebox
from tkcalendar import DateEntry
from datetime import datetime
import time

def select_file():
    file_path = filedialog.askopenfilename(filetypes=[("Excel files", "*.xlsx *.xls")])
    file_entry.delete(0, tk.END)
    file_entry.insert(0, file_path)

def convert_to_csv():
    file_path = file_entry.get()
    course_id = course_entry.get()
    enrol_start = enrol_start_entry.get_date()
    enrol_end = enrol_end_entry.get_date()
    password = "123456Aa!"  # Заданный пароль для всех пользователей

    if not file_path:
        messagebox.showwarning("Ошибка", "Пожалуйста, выберите файл.")
        return

    if not course_id:
        messagebox.showwarning("Ошибка", "Пожалуйста, укажите идентификатор курса.")
        return

    # Диалоговое окно для выбора места сохранения CSV файла
    save_path = filedialog.asksaveasfilename(defaultextension=".csv", filetypes=[("CSV files", "*.csv")])
    if not save_path:
        messagebox.showwarning("Ошибка", "Пожалуйста, укажите место сохранения файла.")
        return

    try:
        # Преобразование дат в строковый формат 'YYYY-MM-DD'
        starttime = enrol_start.strftime('%Y-%m-%d')
        endtime = enrol_end.strftime('%Y-%m-%d')

        # Вычисление разницы в днях
        enrol_period = (enrol_end - enrol_start).days

        # Чтение данных из Excel файла
        df = pd.read_excel(file_path, engine='openpyxl')

        # Создание списка для хранения обработанных данных
        processed_data = []

        for index, row in df.iterrows():
            group = row.iloc[0]  # Первая колонка - Группа
            full_name = row.iloc[1]  # Вторая колонка - ФИО

            # Удаляем часть с "(бывш. ...)", если она есть, используя регулярное выражение
            full_name = re.sub(r'\(бывш\..*?\)', '', full_name).strip()

            # Разделяем обновленное ФИО на составляющие
            name_parts = full_name.split()
            email = row.iloc[2]  # Третья колонка - Почта

            # Разделение ФИО на Фамилию, Имя и Отчество, если оно присутствует
            if len(name_parts) >= 2:  # Учитываем минимум две части для фамилии и имени
                last_name = name_parts[0]
                first_name = name_parts[1]
                # Отчество будет игнорироваться в случае его наличия
            else:
                continue  # Пропуск строк, если формат ФИО не соответствует ожидаемому

            # Используем email как username
            username = email

            # Добавление обработанных данных в список
            processed_data.append({
                'username': username,
                'password': password,
                'firstname': first_name,
                'lastname': last_name,
                'email': email,
                'course1': course_id,
                'role1': 'student',
                'group1': group,
                'enroltimestart1': starttime,
                'enrolperiod1': enrol_period
            })

        # Создание DataFrame и сохранение в CSV файл с поддержкой кириллицы
        output_df = pd.DataFrame(processed_data)
        output_df.to_csv(save_path, index=False, encoding='utf-8-sig')

        messagebox.showinfo("Успех", f"Данные успешно конвертированы и сохранены в файл {save_path}")

    except Exception as e:
        messagebox.showerror("Ошибка", f"Произошла ошибка при обработке файла: {e}")

# Создание графического интерфейса
root = tk.Tk()
root.title("Конвертитор Excel в CSV")

frame = tk.Frame(root)
frame.pack(padx=10, pady=10)

file_label = tk.Label(frame, text="Выберите Excel файл:")
file_label.grid(row=0, column=0, sticky="e")

file_entry = tk.Entry(frame, width=40)
file_entry.grid(row=0, column=1, padx=5)

file_button = tk.Button(frame, text="Обзор...", command=select_file)
file_button.grid(row=0, column=2)

course_label = tk.Label(frame, text="Введите идентификатор курса:")
course_label.grid(row=1, column=0, sticky="e")

course_entry = tk.Entry(frame, width=40)
course_entry.grid(row=1, column=1, padx=5)

enrol_start_label = tk.Label(frame, text="Дата начала:")
enrol_start_label.grid(row=2, column=0, sticky="e")

enrol_start_entry = DateEntry(frame, width=37, background='darkblue', foreground='white', borderwidth=2, date_pattern='y-mm-dd')
enrol_start_entry.grid(row=2, column=1, padx=5)

enrol_end_label = tk.Label(frame, text="Дата окончания:")
enrol_end_label.grid(row=3, column=0, sticky="e")

enrol_end_entry = DateEntry(frame, width=37, background='darkblue', foreground='white', borderwidth=2, date_pattern='y-mm-dd')
enrol_end_entry.grid(row=3, column=1, padx=5)

convert_button = tk.Button(frame, text="Конвертировать в CSV", command=convert_to_csv)
convert_button.grid(row=4, column=0, columnspan=3, pady=10)

root.mainloop()
