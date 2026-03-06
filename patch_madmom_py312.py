#!/usr/bin/env python3
"""
Aplica patches no madmom instalado para Python 3.12 e NumPy atuais:

1. collections.MutableSequence -> collections.abc.MutableSequence
2. np.float -> np.float64  (alias removido no NumPy 1.24+)
3. np.int -> np.int64     (alias removido no NumPy 1.24+)

Rode uma vez após instalar crepe-notes.
"""

import re
import sys
from pathlib import Path

def find_madmom_root():
    for path in sys.path:
        if not path or not path.strip():
            continue
        p = Path(path) / "madmom" / "processors.py"
        if p.exists():
            return p.parent  # madmom package root
    return None

def main():
    root = find_madmom_root()
    if not root:
        print("madmom não encontrado em sys.path.", file=sys.stderr)
        sys.exit(1)

    patched_any = False

    # 1. processors.py: MutableSequence
    processors_py = root / "processors.py"
    if processors_py.exists():
        text = processors_py.read_text()
        if "from collections import MutableSequence" in text:
            text = text.replace(
                "from collections import MutableSequence",
                "from collections.abc import MutableSequence",
                1,
            )
            processors_py.write_text(text)
            patched_any = True

    # 2. Todos os .py: np.float -> np.float64, np.int -> np.int64 (só np.int isolado)
    for py in root.rglob("*.py"):
        text = py.read_text()
        orig = text
        text = re.sub(r"\bnp\.float\b", "np.float64", text)
        text = re.sub(r"\bnp\.int\b", "np.int64", text)
        if text != orig:
            py.write_text(text)
            patched_any = True

    if patched_any:
        print("Patches aplicados no madmom. Rode: crepe_notes intune_singing_1.wav")
    else:
        print("madmom já estava corrigido ou nada a alterar.")

if __name__ == "__main__":
    main()
