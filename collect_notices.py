"""Collect the corresponding source and available license texts for release packages."""
import argparse
import importlib.metadata as md
from pathlib import Path
import re
import shutil
import subprocess
import sys
import zipfile

DOCS = ("LICENSE", "COPYRIGHT.md", "README.md", "ANLEITUNG.md", "PRIVACY.md",
        "SECURITY.md", "THIRD_PARTY_NOTICES.md", "BUILD.md", "CHANGELOG.md")

def is_notice(name):
    name = name.lower()
    return any(name.startswith(x) for x in ("license", "licence", "notice", "copying", "copyright"))

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("platform", choices=("windows", "android"))
    parser.add_argument("output", type=Path)
    parser.add_argument("--zxing", type=Path)
    args = parser.parse_args()
    root = Path(__file__).resolve().parent
    dest = args.output.resolve()
    dest.mkdir(parents=True, exist_ok=True)
    for name in DOCS:
        shutil.copy2(root / name, dest / name)
    shutil.copytree(root / "LICENSES", dest / "LICENSES", dirs_exist_ok=True)
    subprocess.run(["git", "archive", "--format=zip", "--output=" + str(dest / "SOURCE.zip"), "HEAD"],
                   cwd=root, check=True)
    versions = ["Source commit: " + subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=root, text=True).strip()]
    if args.platform == "android":
        if not args.zxing:
            parser.error("--zxing is required for Android")
        target = dest / "third-party" / "ZXing-3.5.3"
        target.mkdir(parents=True, exist_ok=True)
        shutil.copy2(root / "LICENSES" / "Apache-2.0.txt", target / "LICENSE.txt")
        with zipfile.ZipFile(args.zxing) as jar:
            for name in jar.namelist():
                parts = name.split("/")
                if name.startswith("META-INF/") and not name.endswith("/") and is_notice(parts[-1]):
                    (target / ("jar-" + re.sub(r"[^a-zA-Z0-9._-]", "_", parts[-1]))).write_bytes(jar.read(name))
        versions.append("ZXing Core 3.5.3")
    else:
        import ssl
        from cryptography.hazmat.backends.openssl.backend import backend
        versions.extend([sys.version, ssl.OPENSSL_VERSION, backend.openssl_version_text()])
        required = {"mss", "pillow", "qrcode", "cryptography"}
        found = set()
        for dist in md.distributions():
            name = dist.metadata.get("Name") or "unknown"
            safe = re.sub(r"[^a-zA-Z0-9._-]", "_", name)
            versions.append(f"{name} {dist.version}")
            target = dest / "third-party" / safe
            for item in dist.files or []:
                if not (is_notice(item.name) or "licenses" in [part.lower() for part in item.parts]):
                    continue
                path = Path(dist.locate_file(item))
                if not path.is_file():
                    continue
                target.mkdir(parents=True, exist_ok=True)
                filename = re.sub(r"[^a-zA-Z0-9._-]", "_", str(item))
                shutil.copy2(path, target / filename)
                found.add(name.lower())
        if required - found:
            raise RuntimeError("Missing license files for: " + ", ".join(sorted(required - found)))
        runtime = dest / "third-party" / "Python-runtime"
        runtime.mkdir(parents=True, exist_ok=True)
        base = Path(sys.base_prefix)
        for candidate in (base / "LICENSE.txt", base / "LICENSE", base / "LICENSE.Python"):
            if candidate.is_file():
                shutil.copy2(candidate, runtime / candidate.name)
        for folder in (base / "tcl", base / "DLLs"):
            if folder.exists():
                for path in folder.rglob("*"):
                    if path.is_file() and is_notice(path.name):
                        shutil.copy2(path, runtime / re.sub(r"[^a-zA-Z0-9._-]", "_", str(path.relative_to(base))))
        # OpenSSL 3 uses Apache-2.0. Preserve upstream license and notices
        # separately from the cryptography wheel's own license files.
        openssl = dest / "third-party" / "OpenSSL"
        openssl.mkdir(parents=True, exist_ok=True)
        shutil.copy2(root / "LICENSES" / "Apache-2.0.txt", openssl / "Apache-2.0.txt")
        (openssl / "NOTICE.txt").write_text(
            "OpenSSL: copyright OpenSSL Project Authors. See https://www.openssl.org/ and "
            "https://github.com/openssl/openssl for upstream source and license notices.\n",
            encoding="utf-8")
    (dest / "BUILD-VERSIONS.txt").write_text("\n".join(sorted(versions)) + "\n", encoding="utf-8")

if __name__ == "__main__":
    main()
