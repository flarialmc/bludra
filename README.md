# Bludra

A decompiler in [Blood](https://github.com/anomalyco/blood). It began as a translation of the decompiler of [Ghidra](https://github.com/NationalSecurityAgency/ghidra) 12.2, and has an engine of its own for Windows programs on x86-64.

| Program | What |
|---|---|
| `gb` | Decompiles whole programs from the command line: PE and ELF, x86-64 and ARM64. `gb --help` says how |
| `gbd` | Serves decompiled programs, with shared names, types and comments |
| `gbmatch` | Finds the same functions in two versions of a program |
| `apps/desk` | Desktop app for a `gbd` server |

## Build

Blood 0.0.19 and Clang 18 on Linux x86-64:

```sh
blood build gb.main --release -o gb
python3 tools/carry.py gb
```

The processor files come from Ghidra 12.2: set `GB_GHIDRA` to its folder. The app in `apps/desk` has a build script of its own, `apps/desk/build.sh`.

## Contributions

This repository is published as it is. We don't take pull requests or issues from outside. You are welcome to fork it.

## Licence

Apache License 2.0, see [LICENSE](LICENSE) and [NOTICE](NOTICE). The licences of the packed type libraries are in [tools/winapi/LICENSES.md](tools/winapi/LICENSES.md) and [tools/oracle/flirt/licences.txt](tools/oracle/flirt/licences.txt).
