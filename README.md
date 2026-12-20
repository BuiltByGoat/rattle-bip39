# rattle-bip39

A formally verified BIP-39 entropy-to-mnemonic word packer, checksum verifier, and CLI written in [Rattle](https://github.com/anthropics/rattle) and proved in AnTT with **zero axioms**.

Given 16, 20, 24, 28, or 32 bytes of hex entropy, `rattle-bip39` computes the SHA-256 checksum byte, packs `ENT || CS` into 11-bit word indices (`0..2048`), maps each index into the BIP-39 English wordlist, and verifies mnemonics against entropy.

## What is formally proved (0 axioms)

Every target builds with a full Rattle verdict (`bazel build //:rattle_bip39`) and zero axioms:

- **Bit-exact BIP-39 packing (`src/bip39.rt`, `specs/Lib.antt`, `proofs/Lib.antt`, `proofs/Invariants.antt`):**
  - `bip39::bit` is `#[total]` and matches `specs.bit entropy checksum at` across both entropy and checksum bit positions.
  - `bip39::word_index` is `#[total]`, proves `result < 2048` (no out-of-bounds wordlist lookup), and matches `specs.word_index entropy checksum i` (11-bit big-endian bit accumulation).
  - `bip39::word_indices_with_checksum` is `#[total]` and proves `length result ≡ specs.words_of (length entropy)`, `specs.all_below 2048 result`, and `specs.AreWordIndices entropy checksum result`.
  - `bip39::check_with_checksum` is `#[total]` and proves `(result ≡ true) ↔ specs.AreWordIndices entropy checksum indices`.
- **Total, bounds-checked SHA-256 (`src/sha256.rt`):**
  - `sha256::sha256` is proved `#[total]` for all inputs up to 32 bytes: every array index, shift, cast, and loop termination measure across all 6 loops is statically verified (no panics, no overflows, no out-of-bounds reads/writes).
  - Functional equivalence to FIPS 180-4 and end-to-end BIP-39 checksum outputs are verified by native `#[test]` cases and all 24 official Trezor English test vectors.
- **Safe CLI & wordlist indexing (`src/main.rt`):**
  - `hex_value`, `decode_hex`, and `is_entropy_length` are `#[total]` (with `hex_value` proved `< 16` on `Some` and `is_entropy_length` proved `↔ specs.IsEntropyLength`).
  - `print_words` requires `specs.all_below 2048 indices.now`, so `WORDS[index as usize]` is proved in-bounds at compile time.

## Prerequisites

- A bootstrapped `rattle` checkout (with `build/rattle` built) at `../rattle-toolchain/rattle` (or adjust `local_path_override` in `MODULE.bazel`).
- Bazel `9.3.1` (pinned in `.bazelversion`).

## Build, prove, and test

```sh
# Build and formally verify the executable (theorem + verdict, 0 axioms)
bazel build //:rattle_bip39

# Verify and run native Rattle #[test] unit tests (8 tests)
bazel test //:rattle_bip39_test --test_output=all

# Run all 24 official Trezor BIP-39 English vectors (encode, --check, tampered checksum, bad CLI args)
python3 scripts/verify_vectors.py
```

## CLI usage

```sh
$ ./bazel-bin/rattle_bip39 00000000000000000000000000000000
indices: 0 0 0 0 0 0 0 0 0 0 0 3
mnemonic: abandon abandon abandon abandon abandon abandon abandon abandon abandon abandon abandon about

$ ./bazel-bin/rattle_bip39 --check 00000000000000000000000000000000 abandon abandon abandon abandon abandon abandon abandon abandon abandon abandon abandon about
valid

$ ./bazel-bin/rattle_bip39 --check 00000000000000000000000000000000 abandon abandon abandon abandon abandon abandon abandon abandon abandon abandon abandon ability
invalid: words do not match this entropy and its checksum
```

## Repository layout

- `src/bip39.rt` — BIP-39 bit extraction, 11-bit word packer, checker, and `#[test]` vectors
- `src/sha256.rt` — single-block FIPS 180-4 SHA-256 (proved `#[total]` for `len ≤ 32`) + `#[test]` vectors
- `src/wordlist.rt` — BIP-39 English 2048-word list
- `src/main.rt` — CLI (`<entropy hex>` and `--check <entropy hex> <word>...`)
- `specs/Lib.antt` — AnTT specification of BIP-39 word lengths, bit layout, and `AreWordIndices`
- `proofs/Invariants.antt` — loop invariants and termination measures
- `proofs/Lib.antt` — AnTT proofs discharging the remaining verification goals
- `vectors/` — official Trezor BIP-39 English test vectors (`english.tsv`, `trezor-vectors.json`, `english.txt`)
- `scripts/verify_vectors.py` — end-to-end CLI verification against all 24 Trezor vectors

## License

MIT
