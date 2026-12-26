# Экскурсионное бюро

Учебный проект для управления экскурсиями, гидами, клиентами и бронированиями. Приложение использует FastAPI, SQLite, SQL и Jinja2.

## База данных

Предметная область содержит четыре связанные таблицы:

- `guides` — гиды;
- `tours` — экскурсии, каждая из которых связана с гидом через `guide_id`;
- `clients` — клиенты;
- `bookings` — бронирования, связанные с экскурсией через `tour_id` и клиентом через `client_id`.

Внешние ключи и ограничения целостности описаны в `db/schema.sql`. Начальные данные добавляются SQL-запросами из `db/seed.sql`.

## Запуск

Требуется Python 3.11 или новее.

```bash
python3 -m venv .venv
. .venv/bin/activate
pip install -e '.[test]'
python -m app.init_db
uvicorn app.main:app --reload
```

Скрипт `python -m app.init_db` создаёт каталог `data`, файл `data/excursion_bureau.db`, таблицы и начальные записи. Файл БД не коммитится в Git. При необходимости путь можно изменить переменной окружения:

```bash
DATABASE_PATH=/path/to/excursion_bureau.db uvicorn app.main:app --reload
```

Откройте [http://127.0.0.1:8000](http://127.0.0.1:8000). Интерактивная документация API доступна по адресу [http://127.0.0.1:8000/docs](http://127.0.0.1:8000/docs).

## API

Для каждой таблицы есть endpoint получения списка и endpoint добавления записи:

| Таблица | Получить записи | Добавить запись |
| --- | --- | --- |
| Гиды | `GET /api/guides` | `POST /api/guides` |
| Экскурсии | `GET /api/tours` | `POST /api/tours` |
| Клиенты | `GET /api/clients` | `POST /api/clients` |
| Бронирования | `GET /api/bookings` | `POST /api/bookings` |

Пример добавления гида:

```bash
curl -X POST http://127.0.0.1:8000/api/guides \
  -H 'Content-Type: application/json' \
  -d '{"full_name":"Ольга Козлова","phone":"+7 900 000-00-01","email":"olga@example.com","experience_years":3}'
```

Поля и ограничения данных проверяются собственными классами валидации. Например, бронирование должно ссылаться на существующую экскурсию и клиента, а статус должен быть одним из `new`, `confirmed`, `cancelled`, `completed`.

## HTML-формы

На главной странице доступны списки всех таблиц и формы добавления записей:

- `GET /records/{table}/new` — форма новой записи;
- `POST /records/{table}/new` — сохранение записи;
- `GET /records/{table}` — таблица записей.

Шаблоны Jinja2 находятся в `app/templates`.

## XML импорт и экспорт

Страница [http://127.0.0.1:8000/xml](http://127.0.0.1:8000/xml) позволяет экспортировать любую таблицу и импортировать XML-файл.

Экспорт:

```bash
curl http://127.0.0.1:8000/xml/export/clients -o clients.xml
```

Импорт через API:

```bash
curl -X POST http://127.0.0.1:8000/api/xml/import/clients \
  -F 'file=@clients.xml'
```

XML имеет следующий формат:

```xml
<?xml version="1.0" encoding="utf-8"?>
<table name="clients">
  <row>
    <id>3</id>
    <full_name>Иван Иванов</full_name>
    <phone>+7 900 111-22-33</phone>
    <email>ivan@example.com</email>
  </row>
</table>
```

Импорт добавляет записи с указанными ID. Если ID или другие ограничения нарушаются, операция отменяется целиком.

## Тесты

```bash
.venv/bin/pytest
```
