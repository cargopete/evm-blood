# Design

| File | Holds |
|---|---|
| `src/u256.blood` | four u64 limbs, little end first; Knuth D for DIV, MOD, ADDMOD and MULMOD |
| `src/keccak.blood` | Keccak-f[1600] with 0x01 padding |
| `src/store.blood` | storage and transient storage |
| `src/evm.blood` | the interpreter |
| `src/disasm.blood`, `src/hex.blood` | mnemonics and text |
| `src/main.blood` | arguments, output, the only capabilities |

`Machine.step` runs one instruction and `run` loops it. Tracing lives in the CLI, between steps, so the core
never buffers a trace or prints one.

Halts are a `fails` row caught in `step`, which sets the status and takes the remaining gas. REVERT is not a
failure: it keeps its gas and output. Each storage slot keeps its original value, so rollback is a matter of
which of the two `final_storage` reads.

Storage is a crit-bit tree: at most 256 node visits for any choice of keys. `std.Map` is unseeded and the
keyed `std.SecureMap` wants a random key, which the core has no capability to obtain.

Memory is capped at 32 MiB on top of the gas charge.
