"""Продление токена Instagram (живёт 60 дней) — запускается ежедневной сводкой.

Новый токен записывается в секрет INSTAGRAM_ACCESS_TOKEN через `gh secret set`; для этого нужен
секрет GH_SECRETS_TOKEN (fine-grained токен GitHub с правом Secrets: Read and write на этот репозиторий,
см. docs/INSTAGRAM_SETUP.md). Токены не печатаются.
"""
from __future__ import annotations

import os
import subprocess
import sys

from vixo import instagram


def main() -> int:
    token = (os.environ.get("INSTAGRAM_ACCESS_TOKEN") or "").strip()
    gh = (os.environ.get("GH_SECRETS_TOKEN") or "").strip()
    repo = os.environ.get("GITHUB_REPOSITORY", "")
    if not token:
        print("Instagram не подключён - продлевать нечего")
        return 0
    if not gh:
        print("Нет секрета GH_SECRETS_TOKEN: токен Instagram не продлевается сам (живёт 60 дней)")
        return 0
    try:
        new, expires = instagram.refresh(token)
    except instagram.InstagramError as exc:
        print("Продлить токен Instagram не удалось: %s" % exc)
        return 0
    proc = subprocess.run(["gh", "secret", "set", "INSTAGRAM_ACCESS_TOKEN", "--repo", repo],
                          input=new.encode(), env=dict(os.environ, GH_TOKEN=gh),
                          stdout=subprocess.DEVNULL, stderr=subprocess.PIPE)
    if proc.returncode != 0:
        print("GitHub не дал обновить секрет (проверьте права GH_SECRETS_TOKEN: Secrets - Read and write)")
        return 0
    print("Токен Instagram продлён ещё на %d дней" % (expires // 86400))
    return 0


if __name__ == "__main__":
    sys.exit(main())
