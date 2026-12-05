# Передача этапа 4 на проверку

| Карточка / Issue | Ветка | База PR | PR |
| --- | --- | --- | --- |
| 4.1 / #33 | codex/stage4-1-release | stage3-4-secrets | #38 |
| 4.2 / #34 | codex/stage4-2-deploy | codex/stage4-1-release | #39 |
| 4.3 / #35 | codex/stage4-3-rollback | codex/stage4-2-deploy | #40 |
| 4.4 / #36 | codex/stage4-4-migrations | codex/stage4-3-rollback | #41 |
| 4.5 / #37 | codex/stage4-5-runbook | codex/stage4-4-migrations | PR этой ветки |

Проверять в порядке 4.1 → 4.2 → 4.3 → 4.4 → 4.5. Смотреть diff относительно
базы каждой ветки. CI выполняет unit/API, lint, сборку образов, реальную Compose
интеграцию, поиск секретов во всей истории, доставку Actions Secret, установку
wheel/health и синтаксис Ansible; с 4.4 — также миграции из установленного wheel.

## Сначала завершить продвижение этапа 3

Исходные #25/#26/#27/#32 уже merged напарником в их прежние базы. В main
из этого находится только 3.1. Весь код 3.2–3.4 и исправления аудита собраны
в stage3-4-secrets (1ee20ef). Полная сдача этапа 3 пока не подтверждена:
нужны настоящий ключ/вход напарника, его независимое развёртывание и включение
изменений в main через review. Новые дублирующие PR для закрытых карточек не
созданы. Push исправлений и обновление описаний закрытых PR это не заменяют.

До слияния 4.1 в main напарнику нужно согласовать продвижение проверенного
этапа 3. Нельзя сливать дочерние PR в старые родительские ветки и считать,
что они уже оказались в main. При готовом main последовательно актуализировать
каждый открытый дочерний PR и сменить его base на main перед слиянием.

## Актуализация после squash

Сначала чистое дерево, fetch, резервная ссылка и согласование переписывания
собственной ветки. Ниже только инструкции для будущих действий, force push
и merge при подготовке этапа не выполнялись.

| Обновляемая ветка | Когда | Старая граница родителя |
| --- | --- | --- |
| codex/stage4-1-release | Весь этап 3 уже в main | 1ee20ef |
| codex/stage4-2-deploy | #38 уже в main | 3ea275f |
| codex/stage4-3-rollback | #39 уже в main | 4f25b2d |
| codex/stage4-4-migrations | #40 уже в main | ea70d82 |
| codex/stage4-5-runbook | #41 уже в main | f1e0731 |

Пример для второй карточки, после squash первой:

```bash
git status --short  # продолжать только при чистом дереве
git fetch origin
git switch codex/stage4-2-deploy
git branch backup-stage4-2-before-rebase
git rebase --onto origin/main 3ea275f
git diff origin/main...HEAD --stat
make lint
make test
git push --force-with-lease origin codex/stage4-2-deploy
gh pr edit 39 --base main
```

Для остальных подставьте ветку и границу из таблицы. Старый родитель исключается
явно, чтобы не повторить его коммиты после squash. После review-исправлений
границы нужно сверить заново. При конфликте разберите его, не принимайте целую
сторону автоматически; при сомнениях git rebase --abort сохраняет старую ветку.
Не удаляйте резервные ссылки, пока вся цепочка не проверена и не включена.
Дождитесь зелёного CI после каждого обновления.

## Завершение проверок, зависящих от merge

Финальных тегов и GitHub Releases сейчас нет. После включения workflow/кода
в main публиковать 0.1.0 на коммите с project.version=0.1.0, 0.2.0 — после
карточки 4.3, 0.3.0 — после 4.4. Команды для последовательного слияния —
releases.md. Если все PR уже вошли, отметьте соответствующие merge-коммиты:

```bash
git fetch origin
RELEASE_COMMIT=$(gh api repos/Dratog/AnisimovParhomenko/pulls/38 --jq .merge_commit_sha)
git merge-base --is-ancestor "$RELEASE_COMMIT" origin/main
git show "$RELEASE_COMMIT:services/orders/pyproject.toml" | python3.12 -c \
  'import sys,tomllib; assert tomllib.loads(sys.stdin.read())["project"]["version"]=="0.1.0"'
git tag v0.1.0 "$RELEASE_COMMIT"
git push origin v0.1.0
gh release view v0.1.0
```

Для v0.2.0 используйте #40 и проверку 0.2.0; для v0.3.0 — #41 и 0.3.0.
Если commit не входит в main или версия не совпадает, остановиться. Существующие
метки и assets не переезжают. Проверьте успешный release workflow, wheel,
SHA256SUMS и sha256sum -c. Затем сохраните данные, создайте чистые release-окружения
и повторите установку с **публичным** URL/SHA, обновление и rollback. До этого
результат локального HTTP fixture не объявляется публикацией GitHub Release.

Напарник отдельно выполняет восстановление по одной записи runbook.md и
подтверждает результат review. Стенд в конце подготовки должен отвечать
0.3.0 на обоих health; расширенная схема и данные сохраняются.
