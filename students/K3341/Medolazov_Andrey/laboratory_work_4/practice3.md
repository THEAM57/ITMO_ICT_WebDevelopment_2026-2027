# Практическая работа 4.3. Настройка CORS

Медолазов Андрей Андреевич, К3341.

Клиент Vue и Django работают на разных портах. Я подключил `django-cors-headers` к серверу ЛР3 и добавил `CorsMiddleware` в начало `MIDDLEWARE`. В режиме разработки разрешены источники `http://127.0.0.1:5173` и `http://localhost:5173` для практической, а также те же хосты на порту 5180 для основного клиента. Настройка применяется к путям `/api/`, `/auth/` и `/practice/`. [Методичка](https://docs.google.com/document/d/1diaE5abmxSYEpLCwAp-or9c_h11-wR8ZSGQl3_b0nsc/edit).

## Проверка

На запущенном сервере можно проверить предварительный запрос для создания воина:

```bash
curl -i -X OPTIONS http://127.0.0.1:8003/practice/warriors/ \
  -H 'Origin: http://127.0.0.1:5173' \
  -H 'Access-Control-Request-Method: POST' \
  -H 'Access-Control-Request-Headers: authorization,content-type'
```

В проверке оба запроса OPTIONS вернули HTTP 200. Для источника на порту 5173 сервер добавил `Access-Control-Allow-Origin: http://127.0.0.1:5173`, разрешил метод POST и заголовки `authorization` и `content-type`. Для источника на порту 5174 заголовка `Access-Control-Allow-Origin` в ответе не было.

В браузере запросы видны во вкладке Network. При входе и отправке формы клиент отправляет JSON. Запрос списка передаёт токен в `Authorization`, поэтому браузер тоже может отправить OPTIONS перед GET. Права на запись по-прежнему проверяет Django REST Framework.
