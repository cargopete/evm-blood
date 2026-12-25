# Security

## What the compiler guarantees

A function without a `needs` clause cannot call a platform service, and cannot grant itself one with
`provide`. Tried against this tree on Blood 0.0.22, inside `src/keccak.blood`:

| Attempt | Result |
|---|---|
| `std.sys.Stdio.write_out` | refused, `service_wiring` |
| `std.os.print` | refused, `service_wiring` |
| `provide { std.sys.Host }` in a helper | refused, `service_wiring` |
| calling a `main()` that provides the host | refused, `service_wiring` |
| **declaring** a `pub fn main()` that provides the host | **accepted** |
| `dbg(1)` | **accepted** |

The last two are why `scripts/verify.sh` greps the core for `fn main` and `dbg(`. A core `main` cannot be
called from other code, but `blood run evm.keccak.main` would run it. The package has no `ffi` setting.

## What it does not guarantee

- Termination or bounded memory. Gas does that. With a very large `--gas`, a loop runs for as long as asked
  and logs and storage grow with it.
- Freedom from traps or wrong results. Those rest on tests and the differential run.
- Anything about the compiler, the Blood standard library or `main.blood`. Blood is pre-alpha.

This is not an audited execution environment. Do not use its results to secure funds.
