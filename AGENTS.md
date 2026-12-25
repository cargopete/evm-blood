# Working on evm-blood

Blood 0.0.22 (`~/.blood/bin/blood`). The manifest is `package.blood`; this Blood reads no `blood.toml`.
`blood guide` is the language reference.

## Rules

- Everything in `src/` except `main.blood` holds no capabilities: no `needs`, `provide`, `dbg` or `fn main`.
  Do not write the word followed by a space in a core comment either, the grep cannot tell.
- Bytecode is hostile input. No path from it may trap: check before indexing, subtracting or shifting.
- A change to gas or semantics must pass `scripts/diff_anvil.py`.
- `src/u256_vectors_tests.blood` is generated. Edit `scripts/gen_vectors.py`.
- No em dashes anywhere. No tool attribution in commits.

The gate is in verify.md. Compiler surprises go in docs/BLOOD_ISSUES.md with a minimal repro.
