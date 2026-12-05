# Настройка учебного стенда (3.1)

Ниже сохранены команды и доказательства bootstrap этапа 3. После внедрения
этапа 4 роль app устанавливает выпуски: актуальная команда, SHA256 и структура
releases/current описаны в [установке версий](deploy-releases.md).

Контроллер работает в WSL; целевые серверы — только контейнеры собственного
OpenTofu state. PostgreSQL опубликован на 15433. Частный ключ
`~/.ssh/id_ed25519` остаётся в WSL, в репозиторий и wheel не копируется.
Роли адаптированы из примера занятия 6. Docker-контроллер из примера не нужен,
поскольку в этой среде уже используется Linux WSL.

```bash
python3.12 -m venv ~/.local/share/anisimov-stage3-venv
export PATH="$HOME/.local/share/anisimov-stage3-venv/bin:$PATH"
pip install 'ansible-core>=2.19,<2.20' build setuptools wheel
ansible-galaxy collection install -r infra/ansible/requirements.yml
python -m build --wheel --no-isolation --outdir dist services/orders
export ANSIBLE_CONFIG="$PWD/infra/ansible/ansible.cfg"
cp infra/ansible/inventory.example.ini infra/ansible/inventory.ini
# WSL: ansible_host=127.0.0.1, ansible_user=deploy,
# ansible_ssh_private_key_file=~/.ssh/id_ed25519; порты 2201/2202.
cp infra/ansible/local.example.yml infra/ansible/local.yml
ansible-playbook -i infra/ansible/inventory.ini infra/ansible/site.yml --syntax-check
ansible-playbook -i infra/ansible/inventory.ini infra/ansible/site.yml -e @infra/ansible/local.yml
ansible-playbook -i infra/ansible/inventory.ini infra/ansible/site.yml -e @infra/ansible/local.yml
curl --fail http://127.0.0.1:8101/health
curl --fail http://127.0.0.1:8102/health
```

В `local.yml` нужно добавить публичный ключ напарника в `partner_public_keys`.
Роль сохраняет bootstrap-ключ и устанавливает дополнительные ключи без удаления
существующих. Не создавайте подставной ключ вместо настоящего ключа напарника.

На повторном запуске ожидается `changed=0`, `failed=0`, `unreachable=0`.
Wheel переустанавливается при изменении его содержимого или версии. Перезапуск
Supervisor выполняет handler после изменения артефакта или шаблона, затем
роль проверяет `/health` внутри каждого сервера. Для чистой SQLite создаются
таблицы до запуска Uvicorn. Проверка создания заказа дополнительно требует
доступного accounts по указанному URL; `/health` от accounts не зависит.

Перед пересозданием сделайте защищённую копию state и `pg_dump` вне Git.
Проверьте `tofu plan -destroy` и принадлежность всех ресурсов своему state.
Нельзя применять `docker system prune` или удалять посторонние контейнеры.
После `tofu destroy` и `tofu apply` повторите настройку и второй запуск.

## Проверено 4 декабря 2026

Ansible core 2.19.15; коллекции posix 2.1.0 и community.general 11.4.0.
Первый запуск на двух серверах: `changed=6`, `failed=0`, `unreachable=0`.
Повтор: `changed=0` на обоих. После защищённого backup проверен план удаления
ровно семи ресурсов `praktikum`, выполнены destroy/apply, настройка и повтор:
снова `changed=6`, затем `changed=0`. Оба внешних `/health` вернули 200 и
`{"status":"ok","service":"orders"}`. Посторонние windows-data-stack контейнеры
сохранены. Журналы находятся вне Git, рядом с защищёнными резервными копиями.

У напарника A13xSuX нет опубликованных GitHub SSH-ключей. Добавление его
реального public key и независимый запуск на его машине остаются приёмочными
проверками пары; они не отмечены как выполненные.

## Inventory и одна команда (3.2)

`bash tools/stand.sh up` создаёт стенд, получает inventory только из OpenTofu
output, собирает wheel и запускает роли. `bash tools/stand.sh destroy`
показывает план и требует подтверждение. До destroy сохраните нужные данные.
State-хранилище (с карточки 3.3) в этот state не включается.

`python3.12 scripts/write_inventory.py` записывает UTF-8 без BOM атомарно и
не выгружает чувствительный `database_url`. SSH-порты берутся из ресурсов,
число строк автоматически меняется с `server_count`. В WSL используется
127.0.0.1; для Docker-контроллера передайте `ansible_host=host.docker.internal`.
Отключение сохранения host keys допустимо только для этого пересоздаваемого
локального стенда. Напарник создаёт отдельные Docker-ресурсы и отдельный state.

Проверка 3.2: `tofu validate` успешен, output применён без пересоздания ресурсов.
Генератор создал UTF-8 inventory, `ansible-inventory` показал два узла;
реальный playbook завершился `changed=0` на обоих. `make lint` успешен.
