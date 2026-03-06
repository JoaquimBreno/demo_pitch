#!/usr/bin/env python3
"""
Instala crepe e crepe-notes quando o build normal falha com
ModuleNotFoundError: No module named 'pkg_resources' no pacote crepe.

Uso: python install_crepe_notes.py

Requer: Cython e madmom já instalados.
  pip install Cython
  pip install --no-build-isolation madmom

O script também instala setuptools para que madmom tenha pkg_resources em tempo de execução.
Em Python 3.12+ use setuptools>=72 (versões antigas quebram com pkgutil.ImpImporter).
"""

import json
import re
import subprocess
import sys
import tarfile
import tempfile
import urllib.request
from pathlib import Path


def main():
    print("Garantindo setuptools (pkg_resources para madmom)...")
    subprocess.run(
        [sys.executable, "-m", "pip", "install", "setuptools>=72"],
        check=True,
        capture_output=True,
    )

    with tempfile.TemporaryDirectory() as tmp:
        tmp = Path(tmp)
        print("Baixando crepe do PyPI...")
        try:
            with urllib.request.urlopen(
                "https://pypi.org/pypi/crepe/0.0.16/json", timeout=30
            ) as r:
                info = json.load(r)
            # URL do sdist (tar.gz)
            urls = info.get("urls", [])
            tarball_url = next(
                (u["url"] for u in urls if u.get("packagetype") == "sdist"), None
            )
            if not tarball_url:
                print("Erro: sdist do crepe 0.0.16 não encontrado no PyPI.", file=sys.stderr)
                sys.exit(1)
            arc = tmp / "crepe-0.0.16.tar.gz"
            urllib.request.urlretrieve(tarball_url, arc)
        except Exception as e:
            print(f"Erro ao baixar crepe: {e}", file=sys.stderr)
            sys.exit(1)
        if not arc.is_file():
            print("Erro: download do crepe falhou.", file=sys.stderr)
            sys.exit(1)
        with tarfile.open(arc, "r:gz") as tf:
            tf.extractall(tmp, filter="data")
        src = next(d for d in tmp.iterdir() if d.is_dir() and d.name.startswith("crepe-"))
        setup_path = src / "setup.py"
        setup_py = setup_path.read_text()

        # Remove apenas a linha "import pkg_resources"
        setup_py = setup_py.replace("import pkg_resources\n", "", 1)
        if "import pkg_resources" in setup_py:
            setup_py = setup_py.replace("import pkg_resources", "", 1)

        # Substitui o bloco install_requires=[...] por versão sem pkg_resources
        new_reqs = (
            "install_requires=[s.strip() for s in "
            "open(os.path.join(os.path.dirname(__file__), 'requirements.txt')).read().splitlines() "
            "if s.strip() and not s.startswith('#')],"
        )
        # Encontra install_requires= e o ] que fecha a lista (com vírgula)
        start = setup_py.find("install_requires=")
        if start == -1:
            print("Aviso: install_requires= não encontrado em setup.py", file=sys.stderr)
        else:
            bracket = setup_py.index("[", start)
            depth = 1
            i = bracket + 1
            while i < len(setup_py) and depth > 0:
                if setup_py[i] == "[":
                    depth += 1
                elif setup_py[i] == "]":
                    depth -= 1
                i += 1
            end = i  # após o ]
            if setup_py[end : end + 1] == ",":
                end += 1
            setup_py = setup_py[:start] + new_reqs + setup_py[end:]
        setup_path.write_text(setup_py)

        print("Instalando crepe...")
        subprocess.run(
            [sys.executable, "-m", "pip", "install", "--no-build-isolation", str(src)],
            check=True,
        )

    print("Instalando crepe-notes...")
    subprocess.run(
        [sys.executable, "-m", "pip", "install", "crepe-notes"],
        check=True,
    )

    # Patch madmom para Python 3.12: MutableSequence está em collections.abc
    try:
        processors_py = None
        for sp in sys.path:
            if not (sp and sp.strip()):
                continue
            p = Path(sp) / "madmom" / "processors.py"
            if p.exists():
                processors_py = p
                break
        if processors_py and processors_py.exists():
            text = processors_py.read_text()
            if "from collections import MutableSequence" in text:
                text = text.replace(
                    "from collections import MutableSequence",
                    "from collections.abc import MutableSequence",
                    1,
                )
                processors_py.write_text(text)
                print("Patch aplicado em madmom (collections.abc).")
    except Exception as e:
        print(f"Aviso: patch madmom não aplicado: {e}", file=sys.stderr)

    print("Concluído. Rode: crepe_notes --help")


if __name__ == "__main__":
    main()
