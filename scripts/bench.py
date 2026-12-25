"""Wall-clock medians. Only tools found on this machine are measured; absent ones are listed as such."""
import os
import platform
import shutil
import socket
import statistics
import subprocess
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from asm import PROGRAMS
from diff_anvil import BIN, TARGET, rpc

RUNS = int(os.environ.get("RUNS", "30"))
N = 10_000


def median_ms(fn, runs=RUNS):
    fn()
    times = []
    for _ in range(runs):
        start = time.perf_counter()
        fn()
        times.append((time.perf_counter() - start) * 1000)
    return statistics.median(times)


def output(argv):
    return subprocess.run(argv, check=True, capture_output=True, text=True).stdout


def row(what, tool, ms):
    print("| %s | %s | %.2f |" % (what, tool, ms))


def main():
    print("%s %s, %d runs per row, median wall-clock" % (platform.system(), platform.machine(), RUNS))
    print("\n| Workload | Tool | ms |\n|---|---|---|")
    cold = [
        ("evm-blood keccak abc", [BIN, "keccak", "abc"]),
        ("evm-blood run (1 ADD)", [BIN, "run", "--code", "0x600160020100"]),
    ]
    if shutil.which("cast"):
        cold.append(("cast keccak abc", ["cast", "keccak", "abc"]))
    if shutil.which("python3"):
        cold.append(("python3 -c pass (runtime start only)", ["python3", "-c", "pass"]))
    if shutil.which("node"):
        cold.append(("node -e 0 (runtime start only)", ["node", "-e", "0"]))
    for tool, argv in cold:
        row("cold start", tool, median_ms(lambda: output(argv)))

    loops = [("keccak_loop", "%d KECCAK256" % N), ("arith_loop", "%d x MUL+MOD" % N), ("fib", "fib loop, %d turns" % N)]
    data = "0x%064x" % N
    results = {}
    for name, label in loops:
        argv = [BIN, "run", "--code", PROGRAMS[name], "--calldata", data, "--json"]
        results[name] = output(argv).split('"output":"')[1].split('"')[0]
        row(label, "evm-blood (new process)", median_ms(lambda: output(argv)))

    if not shutil.which("anvil"):
        print("\nanvil not found: no revm baseline")
        return
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        port = s.getsockname()[1]
    anvil = subprocess.Popen(["anvil", "--port", str(port), "--silent"], stdout=subprocess.DEVNULL)
    url = "http://127.0.0.1:%d" % port
    try:
        for _ in range(100):
            try:
                rpc(url, "eth_chainId", [])
                break
            except OSError:
                time.sleep(0.1)
        row("empty request", "anvil HTTP overhead", median_ms(lambda: rpc(url, "eth_chainId", [])))
        for name, label in loops:
            rpc(url, "anvil_setCode", [TARGET, PROGRAMS[name]])
            call = [{"to": TARGET, "data": data}, "latest"]
            theirs = rpc(url, "eth_call", call)
            if theirs != results[name]:
                raise SystemExit("%s: outputs disagree: %s %s" % (name, results[name], theirs))
            row(label, "revm in a warm anvil (eth_call)", median_ms(lambda: rpc(url, "eth_call", call)))
    finally:
        anvil.terminate()
        anvil.wait()


if __name__ == "__main__":
    main()
