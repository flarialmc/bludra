"""Exercise gbd add/check on a synthetic PE. Pass the directory with gb and gbd.
Requires GB_GHIDRA, clang and lld-link. No server is started.
"""
import os
from pathlib import Path
import struct
import subprocess
import sys
from tempfile import TemporaryDirectory


def run(*command, status=0, reason="", **kwargs):
    result = subprocess.run(command, timeout=90, capture_output=True, text=True, **kwargs)
    output = result.stdout + result.stderr
    if result.returncode != status or reason not in output:
        raise RuntimeError(f"{command}: {result.returncode}, expected {status} {reason}\n{output[-1200:]}")


def check(root, tools):
    folder, data = root / "fixture", root / "data"
    folder.mkdir()
    data.mkdir()
    exe, obj = folder / "program.exe", root / "fixture.obj"
    gb, gbd = tools / "gb", tools / "gbd"
    run("clang", "--target=x86_64-pc-windows-msvc", "-ffreestanding", "-funwind-tables",
        "-O1", "-x", "c", "-", "-c", "-o", obj,
        input="__declspec(noinline) int twice(int x){return 2*x;} int entry(void){return twice(7)+1;}")
    run("lld-link", "/machine:x64", "/subsystem:console", "/entry:entry", "/nodefaultlib",
        "/timestamp:0", f"/out:{exe}", obj)
    env = dict(os.environ, GB_DIR=str(folder))
    run(gb, "index", "-p", exe, "--options", "whole_types", env=env)
    run(gb, "all", "-p", exe, "--known", "-", env=env)
    run(gbd, "prepare", folder)
    (data / "access").write_text("tester@example.com read\n")
    run(gbd, "token", "add", data, "tester@example.com")
    run(gbd, "add", data, "1.0", folder)
    run(gbd, "check", data)
    run(gbd, "tryout", folder, "types")
    active = data / "programs/1.0"
    previous = active.resolve(strict=True)
    snapshot = set((data / "store").iterdir())
    index = folder / "index"
    original = index.read_bytes()
    at, words = struct.unpack_from("<QQ", original, 128 + 16 * 27)
    count = struct.unpack_from("<I", original, at + 24)[0]
    if original[at:at+6] != b"bpiece" or count < 2 or 64 + 8 * count >= 4 * words:
        raise ValueError("expected embedded type pieces")
    for offset, reason in ((0, "of version"), (28, "damaged types"), (64 + 8 * count, "damaged types")):
        changed = bytearray(original)
        changed[at + offset] ^= 1
        index.write_bytes(changed)
        if offset:
            run(gbd, "tryout", folder, "types", status=4, reason=reason)
        run(gbd, "add", data, "1.0", folder, status=3, reason=reason)
        if (active.resolve(strict=True) != previous or (active / "index").read_bytes() != original
                or set((data / "store").iterdir()) != snapshot):
            raise ValueError("rejected replacement changed the store")
        second = data / "programs/2.0"
        second.symlink_to(folder)
        run(gbd, "check", data, status=3, reason=reason)
        second.unlink()
        run(gbd, "check", data)
    index.write_bytes(original)
    run(gbd, "add", data, "1.0", folder)
    run(gbd, "check", data)
    if (active / "index").read_bytes() != original:
        raise ValueError("compatible replacement changed its index")
    print("Rejected all three incompatible replacements and all three mixed directories")


if __name__ == "__main__":
    with TemporaryDirectory() as scratch:
        check(Path(scratch), Path(sys.argv[1]).resolve())
