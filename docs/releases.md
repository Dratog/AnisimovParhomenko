# Выпуски orders

`release.yml` запускается только по `v*`. Метка должна точно совпасть с версией
пакета и указывать на код, включённый в main. Сборка выполняет lint/tests,
создаёт wheel и SHA256SUMS, публикует новый GitHub Release без перезаписи
существующего. `/health` получает версию через `importlib.metadata`.

Финальные метки до слияния не создаются. После включения PR 4.1 в main:

```bash
git switch main
git pull --ff-only
test -z "$(git status --porcelain)"
python3.12 scripts/check_release_version.py v0.1.0
git tag v0.1.0
git push origin v0.1.0
gh run list --workflow release.yml
gh release view v0.1.0
gh release download v0.1.0 --pattern 'orders-*.whl' --pattern SHA256SUMS --dir /tmp/orders-v0.1.0
(cd /tmp/orders-v0.1.0 && sha256sum -c SHA256SUMS)
```

Повторять для 0.2.0 после слияния карточки 4.3, для 0.3.0 после 4.4.
Перед каждой меткой проверять текущий pyproject и чистоту дерева. Не переезжать
существующие метки: исправление публикуется новым номером.

До merge публичный путь Release проверить невозможно без запрещённой публикации
финальных меток. Реальные установки проверяются на локальном HTTP-стенде с wheel,
собранными из зафиксированных Git-коммитов, и явно обозначаются как лабораторные.
Это не считается проверкой публикации GitHub Release.

Лабораторные окружения с тем же номером нельзя незаметно заменить публичными:
SHA256 реальной сборки может отличаться. Перед окончательной проверкой Release
сохраните SQL/SQLite и создайте чистый учебный stand по stand-recovery.md,
сохранив MinIO. Затем установите публичный wheel с его собственной SHA256.
Не обходите immutable release.json и не переименовывайте готовый wheel.
