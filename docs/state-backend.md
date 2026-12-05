# S3 state и блокировка (3.3)

Резервные `terraform.tfstate*` после миграции убираются из checkout, даже
если `.gitignore` их скрывает. Аудит по занятию 7 перенёс две оставшиеся
локальные копии с проверкой SHA256 в
`~/.local/state/anisimov-stage3/backups/audit-lesson7` (каталог 0700, файлы 0600).
Служебный `.terraform/terraform.tfstate` описывает подключение backend;
это не резервная копия ресурсов, удалять его для этой уборки не нужно.

OpenTofu >=1.10 использует S3 `use_lockfile`. MinIO создаётся отдельно от
управляемых ресурсов: `tofu destroy` не удаляет контейнер `praktikum-state`
или том `praktikum-state-data`. Оба принадлежат только этому учебному проекту.

## Подготовка в WSL

```bash
export PATH="$HOME/.local/share/anisimov-stage3-venv/bin:$PATH"
pip install boto3
bash tools/state/build-minio.sh
python3.12 tools/state/create_local_credentials.py
set -a
source ~/.local/state/anisimov-stage3/state.env
set +a
bash tools/state/start-minio.sh
python tools/state/init_bucket.py
```

Готовые публичные образы/бинарник MinIO оказались недоступны. Dockerfile собирает
официальный релиз RELEASE.2025-09-07T16-13-09Z; SHA256 архива и digest Go builder
закреплены. Контекст сборки содержит только исходники MinIO. Credentials в образ
не входят. Сборка ограничена двумя Go workers, чтобы не перегружать общий Docker.
При неисправном credential helper для публичных образов допускается временный
`DOCKER_CONFIG` с пустым `auths`; основной профиль авторизации не меняется.

Файл `state.env` создаётся с правами 0600 вне репозитория и не перезаписывается.
Не выводите его содержимое и не добавляйте credentials в backend config.
HTTP endpoint и console опубликованы только на 127.0.0.1:9000/9001.

## Миграция существующего состояния

Сначала завершите другие операции, сохраните копию исходного state и дамп БД
вне Git с правами 0600. Только затем, при выставленных AWS-переменных:

```bash
cd infra/terraform
tofu init -migrate-state
tofu plan -var=db_port=15433 -detailed-exitcode
```

После миграции план должен быть без изменений; если предлагается заново создать
все ресурсы, остановитесь и проверьте bucket/key/резервную копию. В bucket
`praktikum-state` объект `stand/terraform.tfstate`, versioning Enabled.
Старый локальный state и его backup могут содержать пароли: храните вне Git.

## Реальная блокировка

```bash
python tools/state/check_lock.py
```

Скрипт эксклюзивно создаёт временный output, запускает настоящий `tofu apply`
без auto-approve, ждёт S3 lockfile и запускает второй `plan -lock-timeout=5s`.
Он обязан получить ошибку блокировки. Затем первый процесс получает `no`,
временный output удаляется, следующий план обязан показать отсутствие изменений.
Force-unlock не используется. Не запускайте опыт параллельно с чужим apply.

## Ограничения учебного варианта

Это отдельное хранилище, но не полноценный общий backend двух компьютеров:
localhost каждого участника — его собственный MinIO/Docker, а не общий сервер.
Блокировка защищает только один и тот же bucket/key на одном endpoint.
Для реальной общей работы нужны доступный обоим endpoint, TLS, отдельные
минимальные права пользователей, защищённые резервные копии и отказоустойчивость.
Версионирование помогает восстановить прежний объект, но не заменяет backup.
Другой стенд обязан использовать отдельные bucket/key и имена ресурсов.

## Фактическая проверка 4 декабря 2026

MinIO собран локально из указанного релиза. Bucket versioning Enabled.
Миграция выполнена после backup; все семь resource IDs совпали с исходным
state, следующий plan — No changes. Новый backend переинициализировал
метаданные lineage/serial; проверка сохранности выполнена именно по ID ресурсов.
Provider 3.9.0 закреплён по фактически установленной версии.

Проверка lock: второй plan отклонён настоящим S3 state lock; первый apply
отменён ответом no; последующий plan успешно завершился без изменений.
Временный output удалён. make lint прошёл. Из-за сетевого сбоя registry
init завершён из копии уже установленного provider через `-plugin-dir`;
credentials и профиль Docker/GitHub при этом не менялись.
