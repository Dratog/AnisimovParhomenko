# Параметры, секреты и восстановление (3.4)

## Разделение

`terraform.tfvars.example` содержит только параметры: имя проекта, путь к
публичному ключу и `db_port=15433`. Рабочий `local.auto.tfvars` исключён из Git.
Для рабочего пароля у переменной `db_password` нет default, требуется минимум
16 символов. Значение передаётся только через `TF_VAR_db_password`.

`tools/state/secrets.env.example` перечисляет имена без значений. Генератор
`create_local_credentials.py` создаёт случайные доступы вне Git, в
`~/.local/state/anisimov-stage3/state.env` (0600, каталог 0700), существующие
MinIO credentials не перезаписывает. Закрытый SSH-ключ остаётся в `~/.ssh`.
Ни wheel, ни Dockerfile, ни inventory не содержат закрытого ключа или пароля.

State содержит credentials даже при sensitive=true; bucket и backups — такие
же секретные данные. Нельзя прикладывать state, saved plans, .env, tfvars или
SQL/SQLite snapshots к PR/Actions artifacts. Временный HTTP MinIO доступен
только локально, но не обеспечивает полноценную облачную защиту.

## Actions Secrets

Однократная настройка владельцем Dratog:

```bash
python3.12 tools/state/create_local_credentials.py
python3.12 tools/state/store_ci_secret.py
```

Второй скрипт отказывается менять чужой аккаунт или перезаписывать существующий
`STAGE3_DB_PASSWORD`; значение отправляется gh через stdin и хранится GitHub
зашифрованным. Для ротации существующего секрета требуется отдельное осознанное
действие владельца. Токен GitHub не копируется и не изменяется.

Job «Сборка с Actions Secrets» получает пароль через secrets-контекст, запускает
изолированную PostgreSQL, проверяет пароль реальным TCP-подключением и собирает
orders wheel. Значения не логируются и не попадают в артефакт. На fork PR job
не запускается, поскольку secrets туда не передаются. Четыре прежних обязательных
проверки сохраняются; правила main не изменяются. MinIO root credentials не
передаются GitHub runner: локальный backend не доступен облачному runner и
для сборки они не нужны.

## Восстановление

Сначала сохраните `tofu state pull`, pg_dump и согласованные SQLite backups
в защищённом каталоге вне checkout. Сверьте план destroy: допустимы только
семь ресурсов собственного state, включая praktikum-db и два praktikum-server.
Не включайте MinIO в этот state и не используйте Docker prune.

```bash
set -a
source ~/.local/state/anisimov-stage3/state.env
set +a
# Сначала просмотрите план, затем подтвердите удаление только своего стенда.
bash tools/stand.sh destroy
bash tools/stand.sh up
```

`up` загружает секреты из файла с правами 0600, инициализирует S3 backend,
создаёт ресурсы, генерирует inventory и настраивает Ansible. Если registry
временно недоступен, можно передать `TOFU_PLUGIN_DIR` с проверенной локальной
копией provider 3.9.0. Это не замена загрузке зависимостей на чистой машине.

После создания восстановите SQL через psql с ON_ERROR_STOP. Для восстановления
SQLite остановите orders через Supervisor, верните snapshot с владельцем deploy
и запустите службу. Не копируйте живую SQLite без backup API. Затем повторите
Ansible (changed=0), проверьте оба health и plan No changes. Сверьте ID контейнера
MinIO и посторонних контейнеров до/после; они должны остаться прежними.

Напарник использует свои параметры, секреты и независимый bucket/key; localhost
на другом компьютере не является общим backend. Его самостоятельный запуск
и вход по настоящему второму public key остаются отдельным доказательством пары.

## Проверено 4 декабря 2026

Перед пересозданием сохранены state, pg_dump и SQLite snapshots обоих серверов
в `~/.local/state/anisimov-stage3/backups/20261204` вне Git с правами 0600.
План destroy проверен программно: удаляются ровно семь ресурсов собственного
стенда. Затем выполнены destroy, `bash tools/stand.sh up`, восстановление SQL
и SQLite при остановленном orders. ID MinIO и трёх посторонних контейнеров
сверены до/после и не изменились.

Повтор Ansible: `changed=0`, `failed=0`, `unreachable=0` на обоих серверах.
Оба внешних `/health` вернули 200, OpenTofu plan — `No changes`.
Новый пароль проверен реальным TCP-подключением к PostgreSQL на 15433.
`make test`: 40 passed, покрытие 97,16%; `make lint` успешен.
Локальные журналы находятся в `~/.local/state/anisimov-stage3` и не публикуются.
