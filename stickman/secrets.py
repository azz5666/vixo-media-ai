"""Запись секрета репозитория через `gh secret set` (нужен GH_SECRETS_TOKEN с правом Secrets: Read and write).

Значение передаётся через stdin и нигде не печатается.
"""
from __future__ import annotations

import os
import subprocess


def can_write(env=None) -> bool:
    env = os.environ if env is None else env
    return bool((env.get("GH_SECRETS_TOKEN") or "").strip() and env.get("GITHUB_REPOSITORY"))


def set_secret(name: str, value: str, env=None) -> bool:
    env = dict(os.environ if env is None else env)
    if not can_write(env) or not value:
        return False
    proc = subprocess.run(["gh", "secret", "set", name, "--repo", env["GITHUB_REPOSITORY"]],
                          input=value.encode(), env=dict(env, GH_TOKEN=env["GH_SECRETS_TOKEN"].strip()),
                          stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    return proc.returncode == 0


def delete_secret(name: str, env=None) -> bool:
    env = dict(os.environ if env is None else env)
    if not can_write(env):
        return False
    proc = subprocess.run(["gh", "secret", "delete", name, "--repo", env["GITHUB_REPOSITORY"]],
                          env=dict(env, GH_TOKEN=env["GH_SECRETS_TOKEN"].strip()),
                          stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    return proc.returncode == 0
