"""Valida o ZIP do plugin para instalação direta (Decky) e confere a release publicada.

Uso:
  python tests/check_direct_updater.py caminho/Plugin.zip
  python tests/check_direct_updater.py --repo dono/repo --version 1.2.3
"""
import argparse
import hashlib
import io
import json
import os
import sys
import urllib.request
import zipfile

REQUIRED = ("package.json", "plugin.json", "main.py", "dist/index.js")


def fail(msg: str) -> None:
    print(f"::error::{msg}")
    sys.exit(1)


def check_zip(data: bytes, label: str) -> dict:
    try:
        zf = zipfile.ZipFile(io.BytesIO(data))
    except zipfile.BadZipFile:
        fail(f"{label}: ZIP inválido")
    names = [n for n in zf.namelist() if not n.endswith("/")]
    roots = {n.split("/", 1)[0] for n in names}
    if len(roots) != 1 or any("/" not in n for n in names):
        fail(f"{label}: o ZIP precisa ter uma única pasta na raiz (achei: {sorted(roots)})")
    root = roots.pop()
    for req in REQUIRED:
        if f"{root}/{req}" not in names:
            fail(f"{label}: falta {root}/{req}")
    plugin = json.loads(zf.read(f"{root}/plugin.json"))
    pkg = json.loads(zf.read(f"{root}/package.json"))
    if plugin.get("name") != root:
        fail(f"{label}: pasta '{root}' diferente de plugin.json name '{plugin.get('name')}'")
    repo = (pkg.get("repository") or {}).get("url", "")
    if not repo.startswith("https://github.com/"):
        fail(f"{label}: package.json precisa de repository.url apontando para o GitHub")
    if not pkg.get("version"):
        fail(f"{label}: package.json sem version")
    print(f"OK {label}: {root} v{pkg['version']} ({len(names)} arquivos, sha256 {hashlib.sha256(data).hexdigest()})")
    return pkg


def get(url: str) -> bytes:
    req = urllib.request.Request(url, headers={"User-Agent": "check-direct-updater", "Accept": "application/vnd.github+json"})
    token = os.environ.get("GH_TOKEN")
    if token:
        req.add_header("Authorization", f"Bearer {token}")
    with urllib.request.urlopen(req, timeout=60) as r:
        return r.read()


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("zip", nargs="?")
    ap.add_argument("--repo")
    ap.add_argument("--version")
    a = ap.parse_args()
    if a.zip:
        with open(a.zip, "rb") as fh:
            check_zip(fh.read(), os.path.basename(a.zip))
        return
    if not (a.repo and a.version):
        fail("informe o ZIP ou --repo e --version")
    rel = json.loads(get(f"https://api.github.com/repos/{a.repo}/releases/tags/v{a.version}"))
    assets = [x for x in rel.get("assets", []) if x["name"].endswith(".zip")]
    if not assets:
        fail(f"a release v{a.version} não tem ZIP")
    pkg = check_zip(get(assets[0]["browser_download_url"]), assets[0]["name"])
    if pkg["version"] != a.version:
        fail(f"versão do ZIP ({pkg['version']}) diferente da release ({a.version})")
    digest = assets[0].get("digest")
    if digest:
        print(f"digest da release: {digest}")


if __name__ == "__main__":
    main()
