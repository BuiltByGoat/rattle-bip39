#!/usr/bin/env python3
"""Verify bazel-bin/rattle_bip39 against all 24 official Trezor BIP-39 English test vectors."""

from pathlib import Path
import subprocess
import sys

ROOT = Path(__file__).resolve().parent.parent
BIN = ROOT / "bazel-bin" / "rattle_bip39"
VECTORS = ROOT / "vectors" / "english.tsv"


def main() -> int:
    if not BIN.exists():
        print(f"error: {BIN} not found; run `bazel build //:rattle_bip39` first", file=sys.stderr)
        return 2

    passed = 0
    for line in VECTORS.read_text().splitlines():
        line = line.strip()
        if not line or line.startswith("#"):
            continue
        ent_hex, want_idx, want_mnem = line.split("\t")

        r = subprocess.run([str(BIN), ent_hex], capture_output=True, text=True)
        assert r.returncode == 0, f"encode failed for {ent_hex}: {r.stderr}"
        lines = [l.strip() for l in r.stdout.strip().splitlines()]
        assert lines[0] == f"indices: {want_idx}", f"index mismatch for {ent_hex}: {lines[0]!r}"
        assert lines[1] == f"mnemonic: {want_mnem}", f"mnemonic mismatch for {ent_hex}: {lines[1]!r}"

        words = want_mnem.split()
        r_ok = subprocess.run([str(BIN), "--check", ent_hex, *words], capture_output=True, text=True)
        assert r_ok.returncode == 0 and r_ok.stdout.strip() == "valid", f"--check failed for {ent_hex}"

        bad_words = words[:-1] + ["abandon" if words[-1] != "abandon" else "ability"]
        r_bad = subprocess.run([str(BIN), "--check", ent_hex, *bad_words], capture_output=True, text=True)
        assert r_bad.returncode == 1 and "invalid" in r_bad.stdout, f"tampered checksum accepted for {ent_hex}"

        passed += 1

    assert subprocess.run([str(BIN), "zzzz"], capture_output=True).returncode == 2
    assert subprocess.run([str(BIN), "00112233"], capture_output=True).returncode == 2
    assert subprocess.run(
        [str(BIN), "--check", "00000000000000000000000000000000", "notaword"],
        capture_output=True,
    ).returncode == 1

    print(f"ok: {passed}/24 Trezor BIP-39 vectors passed (encode, --check valid, --check tampered) + 3 negative CLI checks")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
