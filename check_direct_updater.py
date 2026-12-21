"""Valida o pacote do plugin para o Direct Updater e a release publicada.

Uso:
  python tests/check_direct_updater.py caminho/Deck-Dub.zip [--version 0.8.10]
  python tests/check_direct_updater.py --manifests package.json plugin.json
  python tests/check_direct_updater.py --repo dono/repo --version 0.8.10

Regras conferidas (comportamento esperado pelo updater):
- versão SemVer com exatamente três partes numéricas, igual nos manifestos,
  no ZIP e na tag `v<versão>`;
- ZIP com uma única pasta raiz, igual ao `name` do plugin.json;
- obrigatórios package.json, plugin.json, main.py e dist/index.js;
- `repository.url` apontando para um repositório público do GitHub;
- release com um único asset ZIP compatível e digest SHA-256 conferindo
  com o arquivo baixado.
"""
import argparse
import hashlib
import io
import json
import os
import re
import sys
import urllib.request
import zipfile

REQUIRED = ("package.json", "plugin.json", "main.py", "dist/index.js")
SEMVER_RE = re.compile(
    r"^(0|[1-9]\d*)\.(0|[1-9]\d*)\.(0|[1-9]\d*)"
    r"(?:-((?:0|[1-9]\d*|\d*[A-Za-z-][0-9A-Za-z-]*)"
    r"(?:\.(?:0|[1-9]\d*|\d*[A-Za-z-][0-9A-Za-z-]*))*))?"
    r"(?:\+([0-9A-Za-z-]+(?:\.[0-9A-Za-z-]+)*))?$"
)
GITHUB_REPO_RE = re.compile(
    r"^(?:git\+)?https://github\.com/([A-Za-z0-9_.-]+)/([A-Za-z0-9_.-]+?)(?:\.git)?/?$"
)


class CheckError(ValueError):
    pass


def fail(msg: str) -> None:
    print(f"::error::{msg}")
    sys.exit(1)


def check_semver(version: str, label: str = "versão") -> str:
    version = str(version or "").strip()
    if not SEMVER_RE.fullmatch(version):
        raise CheckError(
            f"{label} '{version}' não é SemVer de três partes "
            "(ex.: 0.8.10); o Direct Updater não compara versões de quatro partes"
        )
    return version


def check_repository(pkg: dict, label: str) -> str:
    repo = pkg.get("repository")
    url = repo.get("url", "") if isinstance(repo, dict) else str(repo or "")
    match = GITHUB_REPO_RE.fullmatch(str(url).strip())
    if not match:
        raise CheckError(f"{label}: package.json precisa de repository.url do GitHub (achei: {url!r})")
    return f"{match.group(1)}/{match.group(2)}"


def check_manifests(pkg: dict, plugin: dict, label: str = "manifestos",
                    expected_version: str = "") -> dict:
    if not isinstance(pkg, dict) or not isinstance(plugin, dict):
        raise CheckError(f"{label}: package.json/plugin.json precisam ser objetos JSON")
    name = str(plugin.get("name") or "").strip()
    if not name or "/" in name or "\\" in name or name.startswith("."):
        raise CheckError(f"{label}: plugin.json sem name válido para pasta raiz")
    version = check_semver(pkg.get("version", ""), f"{label}: package.json version")
    plugin_version = check_semver(plugin.get("version", ""), f"{label}: plugin.json version")
    if plugin_version != version:
        raise CheckError(
            f"{label}: versões dessincronizadas (package.json {version}, plugin.json {plugin_version})"
        )
    if expected_version:
        expected = check_semver(expected_version, "versão esperada")
        if version != expected:
            raise CheckError(f"{label}: versão {version} diferente da esperada/tag {expected}")
    repo = check_repository(pkg, label)
    return {"name": name, "version": version, "repository": repo,
            "package_name": str(pkg.get("name") or "")}


def _identity(value: str) -> str:
    return re.sub(r"[^a-z0-9]+", "", str(value).casefold())


def check_zip(data: bytes, label: str, expected_version: str = "") -> dict:
    try:
        zf = zipfile.ZipFile(io.BytesIO(data))
    except zipfile.BadZipFile as exc:
        raise CheckError(f"{label}: ZIP inválido") from exc
    infos = zf.infolist()
    names = [info.filename for info in infos if not info.is_dir()]
    if not names:
        raise CheckError(f"{label}: ZIP vazio")
    if len(names) != len(set(names)):
        raise CheckError(f"{label}: ZIP com entradas duplicadas")
    for name in names:
        parts = name.split("/")
        if (name.startswith("/") or "\\" in name or "\x00" in name or
                any(part in ("", ".", "..") for part in parts)):
            raise CheckError(f"{label}: caminho inválido no ZIP: {name!r}")
    roots = {name.split("/", 1)[0] for name in names}
    if len(roots) != 1 or any("/" not in name for name in names):
        raise CheckError(f"{label}: o ZIP precisa ter uma única pasta na raiz (achei: {sorted(roots)})")
    root = roots.pop()
    if root.startswith("."):
        raise CheckError(f"{label}: pasta raiz inválida: {root!r}")
    for req in REQUIRED:
        if f"{root}/{req}" not in names:
            raise CheckError(f"{label}: falta {root}/{req}")
        if zf.getinfo(f"{root}/{req}").file_size <= 0:
            raise CheckError(f"{label}: {root}/{req} está vazio")
    nested = [name for name in names
              if name.endswith("/plugin.json") and name != f"{root}/plugin.json"]
    if nested:
        raise CheckError(f"{label}: plugin.json aninhado não é aceito: {nested}")
    try:
        plugin = json.loads(zf.read(f"{root}/plugin.json"))
        pkg = json.loads(zf.read(f"{root}/package.json"))
    except (KeyError, UnicodeDecodeError, json.JSONDecodeError) as exc:
        raise CheckError(f"{label}: manifesto ilegível no ZIP") from exc
    info = check_manifests(pkg, plugin, label, expected_version)
    if info["name"] != root:
        raise CheckError(f"{label}: pasta '{root}' diferente de plugin.json name '{info['name']}'")
    if info["package_name"] and _identity(info["package_name"]) != _identity(root):
        raise CheckError(
            f"{label}: package.json name '{info['package_name']}' incompatível com '{root}'"
        )
    bad = zf.testzip()
    if bad is not None:
        raise CheckError(f"{label}: entrada corrompida no ZIP: {bad}")
    digest = hashlib.sha256(data).hexdigest()
    print(f"OK {label}: {root} v{info['version']} ({len(names)} arquivos, sha256 {digest})")
    return {**info, "root": root, "sha256": digest, "files": len(names)}


def compatible_assets(release: dict, plugin_name: str = "Deck-Dub") -> list:
    assets = [asset for asset in release.get("assets", [])
              if str(asset.get("name", "")).casefold().endswith(".zip")]
    wanted = {_identity(plugin_name)}
    compatible = []
    for asset in assets:
        stem = re.sub(r"(?:[-_]?v)?\d+\.\d+\.\d+(?:[-+_ ].*)?$", "",
                      str(asset.get("name", ""))[:-4], flags=re.I)
        if _identity(stem) in wanted:
            compatible.append(asset)
    return compatible


def check_release(release: dict, expected_version: str, plugin_name: str = "Deck-Dub") -> dict:
    version = check_semver(expected_version, "versão esperada")
    tag = str(release.get("tag_name") or "")
    if tag != f"v{version}":
        raise CheckError(f"tag da release '{tag}' diferente de 'v{version}'")
    if release.get("draft"):
        raise CheckError(f"release v{version} ainda é rascunho")
    assets = compatible_assets(release, plugin_name)
    if len(assets) != 1:
        names = [str(a.get("name", "")) for a in release.get("assets", [])]
        raise CheckError(
            f"release v{version} precisa de um único ZIP compatível "
            f"({plugin_name}.zip); achei {len(assets)} compatíveis entre {names}"
        )
    asset = assets[0]
    digest = str(asset.get("digest") or "")
    if not re.fullmatch(r"sha256:[0-9a-fA-F]{64}", digest):
        raise CheckError(f"asset {asset.get('name')} sem digest SHA-256 na release")
    if not asset.get("browser_download_url"):
        raise CheckError(f"asset {asset.get('name')} sem URL de download")
    return asset


def get(url: str) -> bytes:
    req = urllib.request.Request(
        url,
        headers={"User-Agent": "check-direct-updater", "Accept": "application/vnd.github+json"},
    )
    token = os.environ.get("GH_TOKEN") or os.environ.get("GITHUB_TOKEN")
    if token:
        req.add_header("Authorization", f"Bearer {token}")
    with urllib.request.urlopen(req, timeout=60) as response:
        return response.read()


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("zip", nargs="?")
    parser.add_argument("--repo")
    parser.add_argument("--version")
    parser.add_argument("--manifests", nargs=2, metavar=("PACKAGE_JSON", "PLUGIN_JSON"))
    args = parser.parse_args()
    try:
        if args.manifests:
            with open(args.manifests[0], encoding="utf-8") as fh:
                pkg = json.load(fh)
            with open(args.manifests[1], encoding="utf-8") as fh:
                plugin = json.load(fh)
            info = check_manifests(pkg, plugin, "manifestos", args.version or "")
            print(f"OK manifestos: {info['name']} v{info['version']} ({info['repository']})")
            return
        if args.zip:
            with open(args.zip, "rb") as fh:
                check_zip(fh.read(), os.path.basename(args.zip), args.version or "")
            return
        if not (args.repo and args.version):
            raise CheckError("informe o ZIP, --manifests ou --repo e --version")
        version = check_semver(args.version, "versão esperada")
        release = json.loads(get(f"https://api.github.com/repos/{args.repo}/releases/tags/v{version}"))
        asset = check_release(release, version)
        data = get(asset["browser_download_url"])
        info = check_zip(data, asset["name"], version)
        expected_digest = str(asset["digest"]).split(":", 1)[1].casefold()
        if info["sha256"] != expected_digest:
            raise CheckError(
                f"SHA-256 do download ({info['sha256']}) diferente do digest da release ({expected_digest})"
            )
        print(f"OK download v{version}: SHA-256 confere ({info['sha256']})")
    except CheckError as exc:
        fail(str(exc))
    except (OSError, ValueError, KeyError) as exc:
        fail(str(exc))


if __name__ == "__main__":
    main()
