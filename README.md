# Global Actions (WL) (`TTIGLA.DLL`)

Unified MajorBBS / Worldgroup source repository (DOS + NT + support utilities).

## Status Summary

| Field | Value |
|---|---|
| **Module / Game** | Global Actions (WL) |
| **DLL / Binary ID(s)** | `TTIGLA.DLL` |
| **Version(s)** | 3.20 |
| **DOS Platform** | Yes (BC++ 3.1 NE16) |
| **NT Platform** | No |
| **DOS Byte-Exact** | Whole-DLL Exact |
| **NT Byte-Exact** | N/A |
| **Humanization** | Full |
| **Source Unification** | Single-platform clean repository |
| **Support Utilities** | None |

## Build & Verification

```bash
python3 build.py                 # build & verify all targets (DOS, NT, utils)
python3 build.py --target dos    # DOS only (or BUILD_TARGET=dos)
python3 build.py --target nt     # NT only  (or BUILD_TARGET=nt)
python3 build.py --target utils  # support utilities only
```

Original per-target handoff and recovery notes are preserved in `dos/`, `nt/`, `utils/`, or `docs/`.

## Known Original Bugs & DOS/NT Divergences (For Future Light-Patch Pass)

> Kept verbatim in this repository to preserve byte-exactness (`cmp -s` exit 0). Planned for cleanup in a future light-patch branch.

- **Documented match-only forms, quirks & divergences (from original handoff/recovery docs):**
  - *Build and check:*
    - The three data files' records are 500, 400 and 100 bytes (`struct action`, `struct glausr`, `struct place`). Their

