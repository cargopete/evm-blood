# Verify

```sh
scripts/verify.sh   # purity greps, check, lint, test, release build, differential against revm
scripts/bench.sh    # timings; RUNS=n changes the sample count
```

`blood lint` currently prints two `large_copy_struct` advisories (`Env`, `Slot`). Both copies are deliberate.
The differential step needs `anvil` and is skipped, with a message, without it.
