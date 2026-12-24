# ПР8. Файлове сховище: бакети

Варіант 6: автомобілі компанії. До автомобіля прикріплюються фото, скан техпаспорта та страховка.

## Запуск (Windows, Python 3.10+)

```
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
copy .env.example .env
```

У `.env` вставити рядок підключення в `AZURE_CONNECTION_STRING`. Далі:

```
python main.py               # застосунок
python demo_large_file.py    # файл 15 МБ частинами в обидва сховища
```

## Перемикання сховищ

- `STORAGE=filesystem` або `STORAGE=azure` у `.env` задає сховище при запуску;
- пункт 10 у меню перемикає під час роботи.

## Структура

| Файл | Що робить |
|---|---|
| `storage/base.py` | інтерфейс `FileStorage` |
| `storage/filesystem.py` | реалізація на диску, сесія = тимчасова папка з частинами |
| `storage/azure_blob.py` | реалізація в Azure, сесія = блоки block blob |
| `storage/__init__.py` | вибір реалізації за назвою |
| `transfer.py` | читання частинами по 1 МБ, прогрес, SHA-256 |
| `repository.py` | автомобілі та метадані файлів у SQLite |
| `main.py` | консольне меню |
| `demo_large_file.py` | перевірка з файлом 15 МБ |
