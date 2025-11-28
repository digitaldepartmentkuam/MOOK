@echo off
REM === Запуск цепочки Python-скриптов для файлов 1–5 ===

for /L %%i in (4,1,5) do (
    echo ============================
    echo Обработка файла №%%i
    echo ============================

    set "input=input%%i.docx"
    set "output=output%%i_with_groupes.csv"
    set "register=to_register%%i.csv"
    set "registerGroups=to_register%%i_with_groupes.csv"

    if exist "%input%" (
        echo → Экспорт из %input% в %output%
        python export_names_with_groups_ver2.py "%input%" "%output%"

        echo → Создание %register%
        python make_users_csv.py "%output%" "%register%"

        echo → Создание %registerGroups%
        python make_users_with_group.py "%output%" "%registerGroups%"

        echo Готово для файла %%i!
    ) else (
        echo ⚠️ Файл %input% не найден, пропуск
    )

    echo.
)

echo ✅ Все файлы обработаны!
pause
