# Product

Run a piece of EVM bytecode locally, see what it did, and know that the thing running it could not have
touched the machine.

M1 is done: U256, Keccak-256, a single-frame interpreter, a disassembler and the CLI.

Not in M1: calls and creation, precompiles, account balances, block hashes, blob opcodes, loading state from
a node, ABI encoding.
