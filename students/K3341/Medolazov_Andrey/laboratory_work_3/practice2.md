# Практическое занятие №3.2

## Django REST Framework

Источник: [практическая работа 3.2](https://rendex85.github.io/ITMO_ICT_WebDevelopment_Docs/lab3/practice2/).

Я создал приложение `warriors` с моделями `Warrior`, `Profession`, `Skill` и `SkillOfWarrior`. У воина одна профессия и несколько навыков. Связь многие ко многим проходит через `SkillOfWarrior`, где записан уровень освоения конкретного навыка.

[![Схема воинов в dbdiagram.io](assets/practice2-dbdiagram.jpg)](assets/practice2-dbdiagram.jpg)

Схема из dbdiagram.io. [Исходник DBML](assets/practice2.dbml). Профессия может быть не указана, а пара воина и навыка в `SkillOfWarrior` уникальна.

Для обратной связи используются `Skill.warriors` и `Warrior.skill_levels`.

После `python manage.py fill_db` доступны демонстрационные воины. Сервер запускается общей командой `python manage.py runserver 8003`. Правила входа и токенов описаны в [документации API](api.md).

## Практическое задание. Эндпоинты для скилов

Для добавления и просмотра навыков я использовал `APIView`:

```python
class SkillListCreateView(APIView):
    def get(self, request):
        return Response(SkillSerializer(Skill.objects.all(), many=True).data)

    def post(self, request):
        serializer = SkillSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        serializer.save()
        return Response(serializer.data, status=status.HTTP_201_CREATED)
```

`GET /practice/skills/` возвращает массив навыков без пагинации. `POST /practice/skills/` принимает `title`, создаёт навык и возвращает HTTP 201. Пустое или повторяющееся название возвращает HTTP 400.

```bash
curl -X POST http://127.0.0.1:8003/practice/skills/ \
  -H "Authorization: Token $TOKEN" -H 'Content-Type: application/json' \
  -d '{"title":"SQL"}'
```

## Практическое задание. CRUD-эндпоинты для воинов

Для остальных запросов я использовал generic-классы DRF.

| Требование | Запрос |
| --- | --- |
| Все воины с профессиями | `GET /practice/warriors/professions/` |
| Все воины с навыками | `GET /practice/warriors/skills/` |
| Воин по id с профессией и навыками | `GET /practice/warriors/{id}/` |
| Удаление по id | `DELETE /practice/warriors/{id}/` |
| Редактирование | `PUT` или `PATCH /practice/warriors/{id}/` |

Дополнительные запросы для заполнения данных:

| Путь | Методы | Поля для записи |
| --- | --- | --- |
| `/practice/professions/` | GET, POST | `title`, `description` |
| `/practice/professions/{id}/` | GET, PUT, PATCH, DELETE | `title`, `description` |
| `/practice/warriors/` | GET, POST | `name`, `race`, необязательно `level`, `profession` |
| `/practice/skill-levels/` | GET, POST | `warrior`, `skill`, необязательно `level` |
| `/practice/skill-levels/{id}/` | GET, PUT, PATCH, DELETE | `warrior`, `skill`, `level` |

Все списки кроме `/practice/skills/` используют общую пагинацию по 20 записей. Профессия у воина может отсутствовать. `race` принимает `s`, `d`, `t`. Это студент, разработчик и тимлид из модели методички. Уровень должен быть неотрицательным.

Профессия передаётся идентификатором, а читается также вложенным объектом `profession_details`. Навыки возвращаются в `skills`, а уровень каждого навыка в `skill_levels`. Чтобы привязать навык, нужно создать запись через `/practice/skill-levels/`. Повторная пара воин и навык возвращает HTTP 400.

Вложенные данные задаются сериализаторами:

```python
class WarriorSerializer(serializers.ModelSerializer):
    profession_details = ProfessionSerializer(source='profession', read_only=True)
    skills = SkillSerializer(many=True, read_only=True)
    skill_levels = SkillOfWarriorSerializer(many=True, read_only=True)
    race_name = serializers.CharField(source='get_race_display', read_only=True)
```

Профессию я загружаю через `select_related`, навыки через `prefetch_related`. Клиент получает их в одном HTTP-ответе. Сервер выполняет несколько SQL-запросов, но не запрашивает навыки отдельно для каждого воина.

## Проверка

Тесты создают навык, профессию и воина, проверяют вложенные ответы, изменяют и удаляют записи. После удаления воина его строки в `SkillOfWarrior` тоже удаляются. [Ответы API практической](evidence/api_examples.json).
