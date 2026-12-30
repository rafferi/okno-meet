# Материалы для проверки

[Окно на GitHub](https://github.com/rafferi/okno-meet) ищет общее время встречи в разных часовых поясах. В рамках задания с нуля созданы алгоритм подбора, пример данных, HTML-отчёт с фильтрами, экспорт .ics, автоматические тесты и два workflow.

## Quality CI

[Конфигурация](.github/workflows/quality.yml) · [Запуски для main](https://github.com/rafferi/okno-meet/actions/workflows/quality.yml?query=branch%3Amain) · [Проверка кода 26fabea](https://github.com/rafferi/okno-meet/actions/runs/52821370563)

В задаче quality откройте шаги Ruff и Test scheduling. Ruff проверяет ошибки в коде и порядок импортов. В выводе pytest видны 12 проверок, включая пересечение рабочих часов, границы занятости, выбор лучшего времени, отсутствие вариантов, некорректные данные и содержимое календарного файла. Локально Ruff и все тесты прошли с первого запуска.

## Project CI

[Конфигурация](.github/workflows/project.yml) · [Ручной запуск](https://github.com/rafferi/okno-meet/actions/workflows/project.yml) · [Запуск для 26fabea](https://github.com/rafferi/okno-meet/actions/runs/52821370069) · [Результат в разделе Artifacts](https://github.com/rafferi/okno-meet/actions/runs/52821370069#artifacts)

При публикации программы workflow читает [расписания](data/week.json), ищет встречи на 45 минут и загружает новый index.html в okno-report. Войдите в GitHub, скачайте архив из Artifacts и откройте распакованный файл в браузере. Если срок хранения истёк, запустите Run workflow с параметром 45.

Проверьте результат на примере Леи. Из 10 вариантов первым будет 2 февраля с 14:15 до 15:00. При выборе 1 февраля останется четыре варианта. Кнопка «В календарь» скачивает файл .ics с временем в UTC.

## Ограничения и ИИ

Поддерживаются фиксированные целочасовые смещения UTC и рабочие смены в пределах суток. Для интерактивных функций нужен JavaScript. При разработке использовался ИИ. [Декларация моделей](AI_MODELS.md).
