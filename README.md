# Олимп — тесты и грамоты на Django

Платформа для учителя: тесты разных типов, ключи доступа, автоматическая проверка, таблица результатов и сертификаты.

## Вопросы с одним вариантом ответа и видео
В типе **«Выбрать один вариант»** студенту показываются круглые radio-переключатели; при отправке выбранное значение сравнивается с правильным ответом. Видео YouTube/Vimeo вставляется как встроенный проигрыватель, а прямая ссылка на файл `.mp4` или `.webm` — как видеоплеер HTML5. Обычная ссылка на страницу YouTube не является прямой ссылкой на файл, поэтому её нужно вставлять в поле медиа типа «Видео» (сайт преобразует её в плеер). Владелец видео должен разрешать встраивание, браузеру нужен доступ к видеосервису.

## Локальный запуск (Windows)
```cmd
py -m venv .venv
.venv\Scripts\activate.bat
py -m pip install -r requirements.txt
py manage.py makemigrations tests_app
py manage.py migrate
py manage.py createsuperuser
py manage.py runserver
```
Если миграция приложения уже создана, `makemigrations` может сообщить `No changes detected`; это нормально. Откройте http://127.0.0.1:8000/.

## Локальный запуск (macOS / Linux)
```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python manage.py makemigrations tests_app
python manage.py migrate
python manage.py createsuperuser
python manage.py runserver
```

Добавляйте вопросы по одному: выберите тип слева, заполните вопрос и поля ответа, нажмите **Сохранить вопрос и добавить следующий**. Для видео задайте медиа типа «Видео» и ссылку на YouTube/Vimeo или прямой видеофайл. Удаление теста необратимо и удаляет связанные вопросы, участников и результаты.
