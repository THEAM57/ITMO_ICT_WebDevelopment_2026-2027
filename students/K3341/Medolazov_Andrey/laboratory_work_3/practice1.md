# Практическое занятие №3.1

## Django Web framework. Запросы и их выполнение

Источник: [практическая работа 3.1](https://rendex85.github.io/ITMO_ICT_WebDevelopment_Docs/lab3/practice1/).

В практической используются модели автовладельца `Owner`, автомобиля `Car`, удостоверения `License` и владения `Ownership`. Удостоверение связано с владельцем один к одному. Автомобили и владельцы связаны многие ко многим через `Ownership`, где хранятся начало и конец владения.

Модели находятся в приложении `cars`.

[![Схема автовладельцев в dbdiagram.io](assets/practice1-dbdiagram.jpg)](assets/practice1-dbdiagram.jpg)

Схема из dbdiagram.io. [Исходник DBML](assets/practice1.dbml).

## Практическое задание 1

Я создал 7 автовладельцев и 6 автомобилей. У каждого владельца есть удостоверение и от 1 до 3 автомобилей. Всего получилось 13 записей владения. Одним автомобилем в учебных данных могут владеть несколько человек.

Запуск из `airport_project` после миграций:

```bash
python manage.py practice_orm
```

Код находится в `cars/management/commands/practice_orm.py`. Я использовал `get_or_create`, чтобы при повторном запуске записи не дублировались.

Запись периода владения:

```python
Ownership.objects.get_or_create(
    owner=owner,
    car=cars[(i + j) % len(cars)],
    date_from=date(2010 + i, 1, 10 + j),
    defaults={'date_to': date(2017 + i, 12, 1)},
)
```

В `Ownership` я указываю владельца, автомобиль и даты владения. Для каждого периода создаётся своя запись.

## Практическое задание 2

Фильтрация по марке автомобиля:

```python
Car.objects.filter(brand='Toyota')
```

Фильтрация владельцев по имени:

```python
Owner.objects.filter(first_name='Олег')
```

Получение удостоверения по идентификатору выбранного владельца:

```python
owner_id = owners[0].pk
License.objects.get(owner_id=owner_id)
```

Владельцы красных автомобилей:

```python
Owner.objects.filter(cars__color='красный').distinct()
```

Владельцы, у которых период владения начинается в 2010 году:

```python
Owner.objects.filter(ownerships__date_from__year=2010).distinct()
```

Через обратное имя `ownerships` я обращаюсь к периодам владения. `distinct()` убирает повторы, если условию подходят несколько машин одного владельца.

## Практическое задание 3

Дата самого старого водительского удостоверения:

```python
License.objects.aggregate(oldest=Min('issued_at'))
```

Самая поздняя дата окончания владения Toyota Camry:

```python
Ownership.objects.filter(
    car__brand='Toyota', car__model='Camry',
).aggregate(latest=Max('date_to'))
```

Здесь я ищу последнюю дату окончания владения. У записей Toyota Camry поле `date_to` заполнено.

Количество автомобилей у каждого владельца:

```python
Owner.objects.annotate(
    cars_count=Count('cars', distinct=True),
).values('id', 'last_name', 'cars_count')
```

Количество автомобилей каждой марки:

```python
Car.objects.order_by().values('brand').annotate(count=Count('id')).order_by('brand')
```

Сортировка владельцев по дате выдачи удостоверения:

```python
Owner.objects.order_by('license__issued_at', 'id').distinct()
```

`aggregate` возвращает одно итоговое значение для всей выборки. `annotate` добавляет вычисленное поле к каждой группе или объекту. `values('brand')` перед `annotate` группирует автомобили по марке.

## Результаты

[Вывод запросов на PostgreSQL](practice_orm_results.json). Тесты проверяют число объектов, наличие удостоверения у каждого владельца и число его автомобилей.
