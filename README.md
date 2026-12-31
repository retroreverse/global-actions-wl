# Global Actions (WL) (`TTIGLA.DLL`)

Unified MajorBBS / Worldgroup source repository (DOS + NT + support utilities).

## Status Summary

| Field | Value |
|---|---|
| **Module / Game** | Global Actions (WL) |
| **DLL / Binary ID(s)** | `TTIGLA.DLL` |
| **Version(s)** | 3.20 |
| **DOS Platform** | Yes (BC++ 3.1 NE16) |
| **NT Platform** | Yes (BC++ 5.0 PE32 NT Port) |
| **DOS Byte-Exact** | Whole-DLL Exact |
| **NT Byte-Exact** | N/A (NT port of DOS-only 3.20) |
| **Humanization** | Full |
| **Source Unification** | Unified DOS + NT source tree (`#ifdef GCWINNT`) |
| **Support Utilities** | None |

## Build & Verification

```bash
python3 build.py                 # build & verify all targets (DOS, NT, utils)
python3 build.py --target dos    # DOS only (or BUILD_TARGET=dos)
python3 build.py --target nt     # NT only  (or BUILD_TARGET=nt)
python3 build.py --target utils  # support utilities only
```

Original per-target handoff and recovery notes are preserved in `HANDOFF.md`, `RELEASE_NOTES.md`, and `nt/`.

- **DOS 3.20 (`TTIGLA.DLL`, 30,357 B):** Whole-DLL byte-exact (`cmp -s` exit 0) via Borland C++ 3.1 + Phar Lap 286.
- **Worldgroup 3.x NT Port (`nt/TTIGLA.DLL`, 28,672 B):** Clean Win32 PE32 port via Borland C++ 5.0 (`nt/build.py` or native Windows `nt/BUILD.BAT`), using `usroff()`/`uacoff()` for 256-line safety, packed 16-bit on-disk Btrieve record structs matching the shipped `.DAT` files, and `nt/wg3_compat.c` for Btrieve-to-DFA compatibility. See `RELEASE_NOTES.md` for details.

## Known Original Bugs & DOS/NT Notes

> Preserved verbatim to maintain byte-exactness (`cmp -s` exit 0) against the original binary.

- **Documented match-only forms, quirks & divergences (from original handoff/recovery docs):**
  - *Build and check:*
    - The three data files' records are 500, 400 and 100 bytes (`struct action`, `struct glausr`, `struct place`). Their

## Preservation & Rights Disclaimer

I claim **no ownership, copyright, or rights of any kind** over this software or this reconstructed source code. All rights remain with the original author(s) and rights holder(s).

This full decompilation is shared solely for historical preservation, education, bug fixing, and keeping decades-old software running on modern systems where the original source code is no longer publicly available. With modern LLMs, anyone can already decompile legacy binaries like this on their own—by sharing the finished reconstruction, I hope to save others from repeating the exact same compute-heavy experiments, wasting time, money, and electricity, and driving up power and GPU prices for everyone else.

- **If you are the original rights holder and lost your source code:** You are completely free to take this reconstruction and make it your own.
- **If you are the original rights holder and do not want this code hosted here:** Please contact me and I will gladly remove the reconstructed source code right away. If removed, I will replace it with a deterministic decompiler and script pipeline so that anyone who already owns an original binary can regenerate the code locally without needing an LLM—avoiding the wasted power, money, time, and hardware/energy cost of repeating the work.
