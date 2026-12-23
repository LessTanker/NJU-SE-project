"""Assemble a minimal Linux/amd64 build context from the backend and uv.lock."""

import argparse
import hashlib
import shutil
import subprocess
import tomllib
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

HERE = Path(__file__).resolve().parent
BACKEND = HERE.parent

PACKAGES = {
    "uvicorn",
    "click",
    "h11",
    "starlette",
    "anyio",
    "idna",
    "typing-extensions",
    "pillow",
    "pwdlib",
    "argon2-cffi",
    "argon2-cffi-bindings",
    "cffi",
    "pycparser",
}


def fetch(package, context):
    (wheel,) = [
        w
        for w in package["wheels"]
        if w["url"].endswith("-none-any.whl")
        or (
            "manylinux" in w["url"]
            and "x86_64" in w["url"]
            and ("-cp312-cp312-" in w["url"] or "-cp310-abi3-" in w["url"])
        )
    ]
    dest = context / "wheels" / wheel["url"].split("/")[-1]
    digest = wheel["hash"].split(":")[1]
    if not dest.exists() or hashlib.sha256(dest.read_bytes()).hexdigest() != digest:
        subprocess.run(
            [
                "curl",
                "-fsSL",
                "--retry",
                "3",
                "--max-time",
                "120",
                "-o",
                str(dest),
                wheel["url"],
            ],
            check=True,
        )
    if hashlib.sha256(dest.read_bytes()).hexdigest() != digest:
        raise ValueError(f"Checksum mismatch: {dest.name}")
    return f"{package['name']}=={package['version']} --hash=sha256:{digest}\n"


def prepare(context):
    (context / "wheels").mkdir(parents=True, exist_ok=True)
    packages = tomllib.loads((BACKEND / "uv.lock").read_text("utf-8"))["package"]
    selected = [p for p in packages if p["name"] in PACKAGES]
    if {p["name"] for p in selected} != PACKAGES:
        raise ValueError("Missing dependency in uv.lock")
    with ThreadPoolExecutor(6) as pool:
        requirements = "".join(
            pool.map(lambda package: fetch(package, context), selected)
        )
    (context / "requirements.txt").write_text(requirements, "utf-8", newline="\n")
    if context == BACKEND:
        return
    for name in ["Dockerfile", ".dockerignore"]:
        shutil.copyfile(BACKEND / name, context / name)
    files = [
        "__init__.py",
        "exceptions/BusinessException.py",
        "main/Item.py",
        "validators/ItemValidator.py",
        "infrastructure/PasswordHasher.py",
    ]
    files += [
        f"{d}/__init__.py"
        for d in ("exceptions", "main", "validators", "infrastructure")
    ]
    for package in ("api", "repositories", "services"):
        files.extend(
            p.relative_to(BACKEND / "app")
            for p in (BACKEND / "app" / package).rglob("*.py")
        )
    for name in files:
        target = context / "app" / name
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(BACKEND / "app" / name, target)
    print(context)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--output",
        type=Path,
        default=BACKEND,
        help="Destination for the offline Docker build context",
    )
    prepare(parser.parse_args().output.resolve())
