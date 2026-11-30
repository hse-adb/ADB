## Dynamically served website / Динамичный сайт
Установка зависимостей:
```bash
pip install clld[initdb]
pip install -e .
```
Запуск:
```bash
clld initdb --cldf .\ADB\data\metadata.json "development.ini"
pserve --reload development.ini
```
Сайт доступен до тех пор пока 

## Static website / Статичный сайт

### Компиляция сайта
Установка зависимостей:
```bash
pip install -r scripts\static_requirements.txt
playwright install chromium
```
Запуск компиляции:
```bash
python scripts/build_static.py
```
Обратите внимание: компиляция большого количества страниц это очень длительный процесс &mdash; закладывайте на отработку скрипта много времени

Скомпилированный сайт будет сохранён в папке `static-site`

### Перекомпиляция отдельной страницы
Чтобы пересобрать одну страницу, не трогая остальные:
```bash
python scripts/build_static.py --page /languages
```
Флаг `--page` можно указывать несколько раз. Страницы, на которые ведут ссылки с указанных, тоже пересобираются; все прочие файлы в `static-site` остаются без изменений. Полная компиляция должна быть выполнена раньше.

### Тестирование сайта
```bash
cd static-site
python -m http.server 8000
```
Сайт станет доступен по адресу `localhost:8000`. `8000` во второй команде можно заменить на произвольный порт. Статичный сайт можно сохранить в репозитории GitHub и хостить через GitHub Pages

### Выгрузка в репозиторий
Чтобы привязать репозиторий к папке:
```bash
cd static-site
git init
git remote add origin https://github.com/hse-adb/hse-adb.github.io.git  # Ссылка на репозиторий
git fetch
git reset origin/main  # Требуется для случая когда папка уже содержала файлы до "git init".
git checkout -t origin/main
```
