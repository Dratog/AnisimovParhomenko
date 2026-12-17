# Имена веток

Рабочие ветки карточек именуются `stageЭТАП-КАРТОЧКА-краткое-имя`.
Основная ветка — `main`. Имена приведены к одному формату без изменения
исходных коммитов и без merge. Авторизация и защита main сохранены.

| Этап | Ветки |
| --- | --- |
| 1 | stage1-1-contract, stage1-2-create-order, stage1-3-get-order, stage1-4-list-orders, stage1-5-check-account, stage1-6-ci |
| 2 | stage2-1-docker, stage2-2-compose, stage2-3-integration, stage2-4-failure-recovery, stage2-5-opentofu |
| 3 | stage3-1-ansible, stage3-2-inventory, stage3-3-state, stage3-4-secrets |
| 4, финализация | stage4-1-release-main, stage4-2-deploy-main, stage4-3-rollback-main, stage4-4-migrations-main, stage4-5-runbook-main |

В локальном клоне дополнительно сохранены `stage1-7-ruleset-demo` и
`backup-main-push-20261028`: это архивные доказательства проверки защиты,
а не ветки текущей разработки. Их коммиты не удалены и заново не публикуются.

Если у напарника остались прежние локальные имена, обновлять их нужно
вручную: Git не перенаправляет pull со старого имени.

```bash
git status --short  # сначала сохранить свои незакоммиченные изменения
git fetch origin --prune
git branch -m OLD_NAME NEW_NAME
git branch --set-upstream-to=origin/NEW_NAME NEW_NAME
```

Подставляйте существующее старое имя и соответствующее имя из таблицы.
Не применяйте reset --hard и не удаляйте локальную ветку с отдельными коммитами.
#49–#53 после Approve A13xSuX включены в main 17.12.2026. Старые ветки
stage4-1-release … stage4-5-runbook сохранены как история прежних PR,
слитых в родительские ветки. Итоговый отчёт о публичных проверках ведётся
в stage4-5-final-check; это продолжение карточки 4.5 после merge #53.
История review и продвижения —
stage4-review.md; сводный аудит — finalization-2026-12-17.md.
