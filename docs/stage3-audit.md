# Аудит по занятию 7

Проверены все слайды 1–15 DevOps_practic_7.pdf. Контроллер и OpenTofu
работают в существующем WSL по требованию владельца; Docker Desktop и стенд
сохранены. Это заменяет PowerShell/контейнер контроллера из примера,
не меняя backend, правила доступа или смысл проверок.

| Требование / слайды | Реализация и доказательство |
| --- | --- |
| Inventory из state, 3–6 | `ansible_inventory` из ресурсов, атомарный UTF-8 без BOM через `scripts/write_inventory.py`, заново сгенерирован, graph содержит два узла |
| MinIO отдельно от стенда, 7–10 | Собственный контейнер и persistent volume; OpenTofu >=1.10, S3 endpoint 127.0.0.1:9000, bucket praktikum-state, key stand/terraform.tfstate, versioning Enabled, use_lockfile=true |
| Миграция, 11 | Реальная прежняя миграция и backups описаны в state-backend.md; повторный plan No changes сохраняет связь с семью ресурсами |
| Блокировка, 12 | `check_lock.py` удерживает реальный apply на подтверждении; второй plan получает state-lock error, ответ no освобождает lock, следующий plan No changes |
| Параметры/секреты, 13–14 | git ls-files .env пуст; актуальные безопасные .env.example и secrets.env.example; SSH key вне Git, env 0600 вне checkout, encrypted Actions Secret; Gitleaks сканирует полную историю |
| Восстановление, 14 | Реальный destroy/up, inventory и Ansible, восстановление SQL/SQLite, сохранение ID MinIO и посторонних контейнеров — stand-recovery.md |
| Диагностика, 15 | Проверки backend, bucket, port и lock описаны в state-backend.md; state к PR не прикладывается |

Исправлен найденный недочёт: две старые резервные state оставались в checkout,
хотя не отслеживались Git. Их побайтово проверенные копии перенесены в защищённый
каталог вне checkout; live S3 state и `.terraform` не удалялись.

Функциональных расхождений в 3.2 не обнаружено. Аудит не объявляет выполненными
настоящий SSH-вход напарника и его независимое развёртывание: это по-прежнему
отдельные условия 3.1/3.2. Все четыре исходных PR уже merged в свои базы;
main содержит лишь 3.1. Push исправлений в закрытую ветку не запускает старый
PR CI и не добавляет изменения в main. Исправления включены в основание
следующей цепочки PR; дубликаты PR и автоматические merge не создаются.
