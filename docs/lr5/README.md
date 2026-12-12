# ЛР5 Диаграммы логического уровня

Проект «ЧитЗал». Прототип моделирует выдачу и возврат экземпляров, расчёт штрафа и уведомление читателя.

| Материал | Расположение |
| --- | --- |
| Отчёт и контракты BON для `Loan.checkOverdue()` и `Loan.registerReturn()` | [Отчёт ЛР5 в PDF](LR5_ГруппаА_ЧитЗал.pdf) |
| Диаграммы последовательностей | [Выдача](../../uml/lr5/01-issue.puml), [возврат](../../uml/lr5/02-return.puml), [уведомление](../../uml/lr5/03-notification.puml) |
| Диаграмма активностей | [Возврат и расчёт штрафа](../../uml/lr5/04-return-activity.puml) |
| Диаграмма состояний | [Жизненный цикл выдачи](../../uml/lr5/05-loan-states.puml) |
| Фрагмент диаграммы классов | [Выдача и уведомления](../../uml/lr5/06-class-fragment.puml) |
| Исходный код и тесты | [`src`](../../src), [`tests`](../../tests) |
| Локальная демонстрация разрешения конфликта | [Вывод команд Git](git-demo.txt) |

## Проверка прототипа

Для запуска нужен Python 3.10 или новее. Выполните из корня репозитория в терминале macOS или Linux:

```bash
PYTHONPATH=src python -m unittest discover -s tests -v
```

В PowerShell:

```powershell
$env:PYTHONPATH = 'src'
python -m unittest discover -s tests -v
```

PlantUML собирает шесть диаграмм из исходников `.puml`. С установленной Java и файлом `plantuml.jar` выполните:

```bash
java -jar plantuml.jar -charset UTF-8 -tsvg "uml/lr5/*.puml"
```

`Loan.checkOverdue()` предназначен для вызова при проверке сроков. `QueuedNotifier.deliverNext()` может вызываться фоновым планировщиком. Тест использует подставной транспорт уведомлений.

Правила ветвления и ревью описаны в [CONTRIBUTING.md](../../CONTRIBUTING.md). Данные GitHub в PDF отражают состояние репозитория на дату подготовки отчёта.
