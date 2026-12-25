# evm-blood

A small EVM bytecode executor and `cast`-style CLI written in [Blood](https://github.com/anomalyco/blood) 0.0.22.

Untrusted bytecode runs inside code that holds no capabilities. Blood requires a function to declare every
outside service it uses in a `needs` clause, and only the command line file declares any.

## The proof

```console
$ grep -rn "needs " src/
src/main.blood:...:priv fn run_command(o: Options) -> u8 needs { std.sys.Stdio } fails { std.sys.IoError } {
src/main.blood:...:priv fn dispatch(args: Vec<str>) -> u8 needs { std.sys.Stdio } fails { std.sys.IoError, Usage } {
src/main.blood:...:pub fn main() -> u8 needs { std.sys.Env, std.sys.Stdio } {
```

`Env` is there to read the arguments. There is no `Fs` or `Clock`, because nothing uses them.

The grep is the short form. A `main()` may grant itself the host with `provide` and no clause, and `dbg()`
writes to stderr with none, so `scripts/verify.sh` also refuses `provide`, `fn main` and `dbg(` in the core.
[docs/SECURITY.md](docs/SECURITY.md) has the limits of the claim.

## Quickstart

Needs Blood 0.0.22 and Clang 16 or later.

```console
$ blood build evm.main --release -o build/evm-blood

$ build/evm-blood run --code 0x5f54600101805f555f5260205ff3 --storage 0x0=0x29 --json
{"status":"return","success":true,"gasUsed":5026,"gasRefund":0,"output":"0x000000000000000000000000000000000000000000000000000000000000002a","logs":[],"storage":{"0x0":"0x2a"}}

$ build/evm-blood disasm --code 0x60015b00
0000: PUSH1 0x01
0002: JUMPDEST
0003: STOP

$ build/evm-blood keccak 'transfer(address,uint256)'
0xa9059cbb2ab09eb219583f4a59a5d0623ade346d962bcd4e46b11da047c9049b
```

`run` also takes `--calldata <hex>`, `--gas <n>` (default 30000000) and `--trace` (one line per step, on
stderr). `keccak` hashes hex if the argument starts with `0x`, and the text itself otherwise.
Exit status: 0 on STOP or RETURN, 1 on revert or halt, 2 on bad usage.

## Scope

One call frame, Cancun gas schedule. No `CALL` or `CREATE` family, precompiles, `BALANCE`, block hash or
blob opcodes, and no intrinsic transaction gas. Those opcodes halt as `invalid-opcode`. From the command line
the environment is fixed: zero addresses and values, chain id 1. The library takes any `Env`.

## Benchmarks

From `scripts/bench.sh` on one Apple Silicon Mac (Darwin arm64), 30 runs per row, median wall-clock, 2026-12-25.

| Workload | Tool | ms |
|---|---|---|
| cold start | evm-blood keccak abc | 2.14 |
| cold start | evm-blood run (1 ADD) | 2.04 |
| cold start | cast keccak abc | 7.91 |
| cold start | python3 -c pass (runtime start only) | 16.10 |
| cold start | node -e 0 (runtime start only) | 37.29 |
| 10000 KECCAK256 | evm-blood (new process) | 6.65 |
| 10000 x MUL+MOD | evm-blood (new process) | 5.59 |
| fib loop, 10000 turns | evm-blood (new process) | 3.86 |
| empty request | anvil HTTP overhead | 0.27 |
| 10000 KECCAK256 | revm in a warm anvil (eth_call) | 2.04 |
| 10000 x MUL+MOD | revm in a warm anvil (eth_call) | 0.91 |
| fib loop, 10000 turns | revm in a warm anvil (eth_call) | 0.70 |

**revm is several times faster.** The two sets of loop rows are not like for like (ours include process
start, theirs include an HTTP round trip), but subtracting the overheads above does not close the gap.
The cold start rows compare different programs doing very little, and say nothing about execution speed.

## Testing

`scripts/verify.sh` is the gate: purity greps, `blood check`, `lint`, `test`, a release build, and a
differential run that compares every step (pc, gas, stack depth, top of stack) and the result against revm
on the sample programs and 500 generated ones. U256 vectors come from Python integers
(`scripts/gen_vectors.py`); long Keccak vectors come from `cast`.
