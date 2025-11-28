# run_all.ps1
# Автоматический запуск Python-скриптов для файлов 1–5

$ErrorActionPreference = "Stop"

for ($i = 4; $i -le 5; $i++) {

    Write-Host "=== file №$i ===" -ForegroundColor Cyan

    $inputDocx = "input$($i).docx"
    $outputCsv = "output$($i)_with_groupes.csv"
    $toRegister = "to_register$($i).csv"
    $toRegisterGroups = "to_register$($i)_with_groupes.csv"

    if (Test-Path $inputDocx) {
        Write-Host "→ export full names from $inputDocx to $outputCsv"
        python export_names_with_groups_ver2.py $inputDocx $outputCsv

        Write-Host "→ generate $toRegister from $outputCsv"
        python make_users_csv.py $outputCsv $toRegister

        Write-Host "→ create $toRegisterGroups from $outputCsv"
        python make_users_with_group.py $outputCsv $toRegisterGroups

        Write-Host "=== done: $i ===" -ForegroundColor Green
    }
    else {
        Write-Host "skip: file $inputDocx not found" -ForegroundColor Yellow
    }

    Write-Host ""
}

Write-Host "all files processed successfully!" -ForegroundColor Yellow