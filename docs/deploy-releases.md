# Установка версий на оба сервера

Контроллер — прежний WSL, inventory генерируется из OpenTofu. Нужны коллекции
из `infra/ansible/requirements.yml`, deploy и прежний id_ed25519. Перед первым
запуском получите SHA256 нужного wheel из доверенного SHA256SUMS выбранного
публичного Release. Имя репозитория по умолчанию — Dratog/AnisimovParhomenko.

```bash
bash tools/deploy.sh v0.1.0 sha256:ЗАМЕНИТЬ_НА_64_HEX_СИМВОЛА
curl --fail http://127.0.0.1:8101/health
curl --fail http://127.0.0.1:8102/health
# Повтор с теми же параметрами должен дать changed=0 на обоих серверах.
bash tools/deploy.sh v0.1.0
```

Команда автоматически загружает wheel на контроллер с проверкой SHA256,
проверяет SHA256 целевой копии, устанавливает отдельный
`/opt/orders/releases/VERSION/venv`, сверяет metadata. Только затем
атомарно переключает `/opt/orders/current`. Supervisor использует
`current/venv/bin/uvicorn`; общие .env и orders.db остаются вне releases.
Старое окружение не удаляется. Завершённый release.json не позволяет
подменить установленный номер другими байтами или checksum.

После handler роль ожидает HTTP 200, status=ok и точный номер версии.
`serial: 1` и `any_errors_fatal` прекращают обновление до второго сервера
при ошибке первого. Ошибка checksum происходит до переключения current.
Для нового выпуска SHA обязателен, для уже сохранённого окружения он берётся
из локального release.json; повторные загрузка wheel и pip для возврата не нужны.
Базовая роль также проверяет системные пакеты и может обновить просроченный APT cache.
Команда started также восстанавливает службу после явного stop.

После этапа 4 `tools/stand.sh up` требует VERSION и, при первом развёртывании,
RELEASE_CHECKSUM. Он получает опубликованный пакет вместо сборки произвольного
checkout. До публикации первого Release используйте только явно обозначенный
лабораторный способ ниже; не выдавайте его за проверку GitHub Release.

## Лабораторная проверка до разрешённых тегов

```bash
export PATH="$HOME/.local/share/anisimov-stage3-venv/bin:$PATH"
python tools/release_lab.py build 3ea275f 0.1.0
python tools/release_lab.py deploy 0.1.0 --label install-0_1_0
python tools/release_lab.py deploy 0.1.0 --cached --label repeat-0_1_0
```

Инструмент собирает неизменяемый wheel из указанного реального Git-коммита,
проверяет pyproject/metadata, сохраняет SHA256SUMS и provenance вне Git.
HTTP-сервер слушает случайный порт только 127.0.0.1 на время Ansible.
Используется тот же get_url/checksum/pip/current/health путь, но источник —
локальный fixture. Отчёт содержит код возврата, длительность, число HTTP
запросов и оба /health до/после. Все данные и журналы — в
`~/.local/state/anisimov-stage4` (0700/0600), в PR их целиком не загружают.

## Реальные результаты

Установлен wheel 0.1.0 из коммита 3ea275f на двух серверах; SHA256
`c53edd7bf2c419d4b2c58ef05cc27e8df6cfee037559cfdaf7d6d92e7e9cc45e`.
Первая установка заняла 115,253 с, оба health показали 0.1.0. Повтор —
24,802 с, changed=0 на обоих, HTTP-запросов к fixture 0.
Неверный orders_bind_port=8005 на первом сервере обнаружен за 45,159 с:
health connection refused, exit code 2; второй сервер остался рабочим.
Повтор с правильными параметрами восстановил оба health за 35,029 с.
Это лабораторный HTTP-источник, а не уже опубликованный GitHub Release.

## Публичная проверка 17.12.2026

После Approve и включения #49–#53 в main опубликованы v0.1.0 и v0.2.0.
Обе версии установлены штатным Ansible из GitHub Releases на обоих узлах;
проверены SHA256, metadata, pip check и точные health. Повтор каждой версии
дал changed=0 на обоих. Возврат публичной 0.2.0 → 0.1.0 занял **32.898 с**, exit=0; оба health=0.1.0.
БД сохранены; прежние лабораторные releases архивированы, их маркеры не
подменялись. Полная таблица измерений и SHA — finalization-2026-12-17.md;
логи/проверки — ~/.local/state/anisimov-finalization/20261217/public вне Git.
