#!/usr/bin/env python3
"""
Extrai notas MIDI dos arquivos de áudio usando crepe_notes (CREPE Notes).

Instalação (se pip install crepe-notes falhar com pkg_resources ou madmom):
  1. pip install Cython
  2. pip install --no-build-isolation madmom
  3. python install_crepe_notes.py   # script nesta pasta que corrige o build do crepe

Uso: python extract_notes.py [pasta_com_wavs]

Saída: para cada .wav é gerado [nome].transcription.mid na mesma pasta.
"""

import argparse
import subprocess
import sys
from pathlib import Path


def main():
    parser = argparse.ArgumentParser(
        description="Extrai notas (MIDI) dos WAVs com crepe_notes (CREPE Notes)."
    )
    parser.add_argument(
        "dir",
        nargs="?",
        default=Path(__file__).resolve().parent,
        type=Path,
        help="Pasta com os arquivos .wav (default: pasta do script)",
    )
    parser.add_argument(
        "--min-duration",
        type=float,
        default=0.05,
        metavar="SEC",
        help="Duração mínima da nota em segundos (default: 0.05 para voz)",
    )
    parser.add_argument(
        "--min-velocity",
        type=int,
        default=6,
        metavar="0-127",
        help="Velocidade MIDI mínima (default: 6)",
    )
    parser.add_argument(
        "--sensitivity",
        type=float,
        default=0.001,
        metavar="FLOAT",
        help="Sensibilidade do peak picking (default: 0.001)",
    )
    parser.add_argument(
        "--save-analysis",
        action="store_true",
        help="Salvar arquivos de análise (f0, onsets, amp) para reuso",
    )
    args = parser.parse_args()

    dir_path = args.dir.resolve()
    if not dir_path.is_dir():
        print(f"Erro: não é uma pasta: {dir_path}", file=sys.stderr)
        sys.exit(1)

    wavs = sorted(dir_path.glob("*.wav"))
    if not wavs:
        print(f"Nenhum .wav encontrado em {dir_path}", file=sys.stderr)
        sys.exit(1)
    print("crepe_notes encontrado.")
    try:
        subprocess.run(
            ["crepe_notes", "--help"],
            capture_output=True,
            check=True,
        )
    except (subprocess.CalledProcessError, FileNotFoundError):
        print(
            "crepe_notes não encontrado. Instale com:\n"
            "  pip install tensorflow crepe-notes\n"
            "Para Python 3.10+: pip install -e git+https://github.com/CPJKU/madmom#egg=madmom",
            file=sys.stderr,
        )
        sys.exit(1)

    extra = []
    if args.save_analysis:
        extra.append("--save-analysis-files")

    for wav in wavs:
        # Saída: [stem].transcription.mid na mesma pasta
        mid = wav.with_name(f"{wav.stem}.transcription.mid")
        if mid.exists():
            print(f"Já existe: {mid.name} (pule: {wav.name})")
            continue
        print(f"Processando: {wav.name} ...")
        cmd = [
            "crepe_notes",
            str(wav),
            "--min-duration", str(args.min_duration),
            "--min-velocity", str(args.min_velocity),
            "--sensitivity", str(args.sensitivity),
            *extra,
        ]
        out = subprocess.run(cmd, cwd=str(dir_path), capture_output=True, text=True)
        if out.returncode != 0:
            print(f"Erro em {wav.name}: {out.stderr or out.stdout}", file=sys.stderr)
            continue
        print(f"  -> {mid.name}")

    print("Concluído.")


if __name__ == "__main__":
    main()
