# Выпуски orders

Методичка 8 требует GitHub Release с wheel и SHA256SUMS. Отдельный GitHub
Packages/PyPI registry не требуется. release.yml запускается по v*, сверяет
тег с project.version, проверяет принадлежность коммита main, выполняет
lint/tests, создаёт wheel/SHA256SUMS и новый неизменяемый Release.
/health получает номер из metadata установленного orders.

17.12.2026 после Approve A13xSuX и merge #49–#53 в main опубликованы:

| Release | Коммит main | SHA256 wheel |
| --- | --- | --- |
| [v0.1.0](https://github.com/Dratog/AnisimovParhomenko/releases/tag/v0.1.0) | d028a46dd24073cc361d9a694a3aead3473c071e | `cc64403f5635dc7853845d9358b7aab2174287e25b2e6782f5656c95dfb75edc` |
| [v0.2.0](https://github.com/Dratog/AnisimovParhomenko/releases/tag/v0.2.0) | 3faf3ce57a2ae05e98bffa02a75daaf96cc2418c | `735c7a0ebe3fe2874cd738a6c451ddffa53e66218df6a27026308f65cf745155` |

Оба release workflow успешны. Wheel и SHA256SUMS реально скачаны из каждого
Release; GNU sha256sum подтвердил обе суммы. Это опубликованные артефакты,
а не лабораторные wheel. Теги аннотированные, созданы без force на разных
коммитах; версии pyproject, metadata и тегов совпадают.

## Безопасная публикация после обязательного review

Команды выполняются из корня репозитория в WSL с существующим gh под Dratog.
Функция допускает только действительно слитый PR, коммит из main, нужную версию
TOML и наличие workflow в том же коммите. Существующий тег не переписывается.
Не ставьте обе версии на текущий HEAD, если там уже 0.3.0.

```bash
publish_release() (
  set -euo pipefail
  version=$1
  pr=$2
  tag="v$version"
  test "$(gh api user --jq .login)" = Dratog
  test "$(gh api "repos/Dratog/AnisimovParhomenko/pulls/$pr" --jq .merged)" = true
  commit=$(gh api "repos/Dratog/AnisimovParhomenko/pulls/$pr" --jq .merge_commit_sha)
  [[ "$commit" =~ ^[0-9a-f]{40}$ ]]
  git fetch origin
  git merge-base --is-ancestor "$commit" origin/main
  git cat-file -e "$commit:.github/workflows/release.yml"
  git show "$commit:services/orders/pyproject.toml" | EXPECTED_VERSION="$version" python3.12 -c \
    'import os,sys,tomllib; assert tomllib.loads(sys.stdin.read())["project"]["version"]==os.environ["EXPECTED_VERSION"]'
  if test -n "$(git ls-remote --tags origin "refs/tags/$tag")"; then
    git fetch origin "refs/tags/$tag:refs/tags/$tag"
    test "$(git rev-parse "$tag^{commit}")" = "$commit"
  else
    if git show-ref --verify --quiet "refs/tags/$tag"; then
      test "$(git rev-parse "$tag^{commit}")" = "$commit"
    else
      git tag -a "$tag" "$commit" -m "orders $version"
    fi
    git push origin "refs/tags/$tag"
  fi
  run_id=''
  for attempt in $(seq 1 36); do
    run_id=$(gh api "repos/Dratog/AnisimovParhomenko/actions/runs?event=push&head_sha=$commit&per_page=30" \
      --jq '[.workflow_runs[] | select(.path == ".github/workflows/release.yml")][0].id // empty')
    test -z "$run_id" || break
    sleep 5
  done
  [[ "$run_id" =~ ^[0-9]+$ ]]
  gh run watch "$run_id" --exit-status
  download_dir=$(mktemp -d)
  gh release download "$tag" --dir "$download_dir" \
    --pattern "orders-$version-py3-none-any.whl" --pattern SHA256SUMS
  (cd "$download_dir" && sha256sum -c SHA256SUMS)
  gh release view "$tag"
  printf 'Validated assets: %s\n' "$download_dir"
)

# Выполнено после реальных Approve/merge; повтор только проверит существующие теги:
publish_release 0.1.0 49
publish_release 0.2.0 51
```

Если проверка merged/main/TOML не прошла, остановиться. Не обходить её тегом
на несогласованной ветке. Если тег уже существует с другим коммитом, не делать
force push: разобраться отдельно. При failed release workflow посмотреть журнал
и исправить причину; существующие опубликованные assets не перезаписывать.
В двух версиях TOML 0.1.0 и 0.2.0, поэтому один коммит не может пройти обе проверки.

## Публичное развёртывание

Перед заменой lab-окружений сделать свежие state/SQL/SQLite backups вне Git.
Их существующие release.json относятся к лабораторным wheel. SHA публичной
CI-сборки может отличаться: не отключать immutable-проверку и не подменять маркер.
Для полной пересборки создать чистый **собственный учебный** stand по
stand-recovery.md, сохранив MinIO и необходимые данные; проверить план удаления
только семи ресурсов этого state. После создания восстановить SQL/SQLite
согласованно, не копируя живую SQLite. При проверке 17.12 контейнеры не требовали
пересоздания: на каждом сервере orders остановлен, прежний каталог releases
целиком сохранён в /opt/orders/backups/lab-releases-before-public-20261217,
а новый пустой releases заполнен обычным Ansible из GitHub Releases. Данные и
настройки оставлены на месте; старые release.json не подменялись.

Из доверенных скачанных SHA256SUMS получить сумму нужного wheel. На чистом
стенде выполнить VERSION=v0.1.0 RELEASE_CHECKSUM=sha256:... bash tools/stand.sh up,
затем bash tools/deploy.sh v0.2.0 sha256:... и bash tools/rollback.sh v0.1.0.
Каждый раз проверить оба /health и точную version; повтор установки — changed=0.
Измерение возврата относится к сохранённому окружению, не к первой загрузке.
Результаты выполненного публичного цикла приведены в finalization-2026-12-17.md.
