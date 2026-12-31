# Release Notes — Global Actions (WL) 3.20 — Worldgroup 3.x NT Port (`TTIGLA.DLL`)

## What's Fixed / New in This Release

- **New Worldgroup 3.x NT Port:** Added a native 32-bit Worldgroup 3.x NT build of `TTIGLA.DLL` (28,672 bytes, exporting `_init__iniaction`, `_glawdb`, and `_glaactlst`) using Borland C++ 5.0 (`BCC32` + `TLINK32`) along with `nt/build.py`, `nt/BUILD.BAT`, `nt/TTIGLA.DEF`, `nt/TTIGLA.H`, and `nt/wg3_compat.c`.
- **Freshly Compiled Message Catalog:** Built `TTIGLA.MCV` (11,831 bytes) from the original `TTIGLA.MSG` using `WGSMSX.EXE`.
- **Unified Single-Source Tree:** Minimal `#ifdef GCWINNT` guards in `SRC/TTIGLA.C` keep the original MajorBBS 6.2 DOS `TTIGLA.DLL` (30,357 bytes) 100% byte-identical (`cmp -s` exit 0).

## DOS vs NT Behavioral & Compatibility Choices

- **256-Line Safety:** Uses `usroff()` / `uacoff()` and `struct user.usrcls` on Worldgroup 3.x NT instead of direct `user[]` array indexing.
- **Btrieve / DFA Compatibility:** `nt/wg3_compat.c` maps legacy DOS Btrieve calls (`opnbtv`, `setbtv`, `qeqbtv`, `gcrbtv`, `acqbtv`, `geqbtv`, `gabbtv`, `qlobtv`, `qnxbtv`, `qgtbtv`, `absbtv`, `insbtv`, `updbtv`, `delbtv`, `clsbtv`) to Worldgroup 3.x DFA APIs (`dfaOpen`, `dfaSetBlk`, `dfaQueryEQ`, `dfaAbsRec`, etc.).
- **Exact On-Disk Record Layouts:** `struct glausr` (400 bytes) and `struct place` (100 bytes) use `#pragma pack(push, 1)` with 16-bit `BTVINT` fields on NT (alongside the all-`char` 500-byte `struct action`) so the original `TTIGLAW.DAT`, `TTIGLAU.DAT`, and `TTIGLAM.DAT` databases open without conversion.
- **Message Handle Type:** Uses `HMCVFILE` for `glamb` on Worldgroup 3.x NT.
- **Activation Check Preserved:** `glareg()` is preserved verbatim from the original 3.20 release.

## Built-vs-Copied Asset Manifest (`global-actions-wl-nt-port-nt.zip`)

### Built from Source
| File | Size (bytes) | Origin |
|---|---:|---|
| `TTIGLA.DLL` | 28,672 | Freshly compiled from `SRC/TTIGLA.C` + `nt/wg3_compat.c` (Borland C++ 5.0 `BCC32` + `TLINK32`) |
| `TTIGLA.MCV` | 11,831 | Freshly compiled from `TTIGLA.MSG` via `WGSMSX.EXE` |

### Copied Unaltered from Original `Global Actions (WL) 3.20 DOS.zip` (`TTIGLA.ZIP`)
| File | Size (bytes) | Purpose |
|---|---:|---|
| `TTIGLA.MDF` | 334 | Worldgroup / MajorBBS module definition file |
| `TTIGLA.MSG` | 18,435 | Message & configuration catalog source |
| `TTIGLA.USR` | 458 | User-facing help/overview text |
| `TTIGLA.DOC` | 14,336 | Original sysop documentation |
| `TTIGLAU.DAT` | 1,536 | User settings Btrieve database (400-byte records) |
| `TTIGLAM.DAT` | 1,536 | Module/substate Btrieve database (100-byte records) |
| `TTIGLAW.DAT` | 135,168 | Action words Btrieve database (500-byte records) |

### Documentation
| File | Purpose |
|---|---|
| `RELEASE_NOTES.md` | This changelog, compatibility notes, manifest, and install guide |

## Sysop Installation

1. Back up any existing `TTIGLA.*` files in your Worldgroup server directory.
2. Unzip `global-actions-wl-nt-port-nt.zip` into your Worldgroup 3.x NT server directory (do not overwrite existing `.DAT` files if upgrading an active installation).
3. Run Worldgroup Configuration (`WGSETUP` / `CNF`) to verify module options and activation settings, then restart the BBS.
4. To reproduce the original unmodified DOS 3.20 shipping binary, check out the frozen `byte-exact-3.20` tag in this Git repository.
