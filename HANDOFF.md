# Global Actions (WL) 3.20 for The Major BBS (DOS): handoff (2026-12-23)

**Status: byte-identical.** `out/TTIGLA.DLL` equals the released DLL (`cmp -s` exit 0). It is TLINK's output; nothing
changes it after the link. The source has no assembler, no register names, no raw bytes and no placeholder names.

| | bytes | SHA-256 |
|---|---:|---|
| original, `TTIGLA.DLL` of 1995-08-28 10:46 | 30,357 | `7a630b05957e7ea8ba8d05d21d85df6ab99406625e5d9b0b4c5c589f8d3aba06` |
| built, `out/TTIGLA.DLL` | 30,357 | `7a630b05957e7ea8ba8d05d21d85df6ab99406625e5d9b0b4c5c589f8d3aba06` |

## Build and check

    python3 build.py      # deletes obj/, out/ and ref/, builds, compares; exit 0 only if identical
    python3 compare.py    # out/TTIGLA.DLL against a fresh extraction from the release archive

Result of the clean rebuild:

| segment | size | bytes that differ | relocation records | records that differ |
|---|---:|---:|---:|---:|
| header and NE tables | 512 | 0 | | |
| 1 code, Phar Lap start-up | 424 | 0 | 12 | 0 |
| 2 code, `TTIGLA.C` | 14,635 | 0 | 1,335 | 0 |
| 3 data, `TTIGLA.C` | 2,201 | 0 | 6 | 0 |
| 4 data, start-up | 149 | 0 | 0 | 0 |
| 5 data, 128 bytes, not in the file | 0 | 0 | 0 | 0 |

0 errors, 3 warnings (`atol()` put in an `int`, three times). A separate extraction with `unzip` gave `cmp -s` exit 0 too.

## The release

- Archive: `Global Actions (WL) 3.20 DOS.zip`. The DLL is in `TTIGLA.ZIP` inside it. Only read.
- Vendor: Tessier Technologies, Inc., by the MDF file and the editor's screen. No Elwynor text was found in the DLL, the
  installer, the message file or the manual.
- 3.20 is the newer of the two archives in the folder. The other, `... unknown (1995-02-07) DOS.zip`, has a DLL of
  1995-02-07 11:27, 29,845 bytes, `2952732a...`, with 61 bytes less code. It has
  no version number in its text. It was not rebuilt.
- "(WL)" is part of the product name. The DLL does not import WorldLink: its imports are `MAJORBBS`, `GALGSBL`, `PHAPI` and
  `DOSCALLS` only.

## Toolchain

`build.py` checks the hashes of all of these except the headers. They run in headless DOSBox Staging from a read-only mount.

- Borland C++ 3.1 `BCC`, `TLINK` 5.1
- The Major BBS 6.2 developer's kit: headers, `BBSMSX`, `GALIMP.LIB`, `GSBLIMP.LIB`
- Phar Lap 286: the vendor's own `BC3\LIB\C0PHDLL.OBJ` and `PHAPI.LIB`; nothing had to be reconstructed

```
bcc    -2 -P-c -d -mh! -h -Tt  -O -DTSC_C -DPHARLAP -K -c  -O -Ob -Oe -Os -k- -Ol -Op  (and the kit's warning options)
tlink  /m /Twd /s /n   C0PHDLL TTIGLA ; PHAPI GALIMP GSBLIMP ; TTIGLA.DEF
```

These are the options of the kit's `MAKDLL.CFG`. `BBSMSX` makes `TTIGLA.H` from the release's own `TTIGLA.MSG`.

## Files

| file | what it is |
|---|---|
| `SRC/TTIGLA.C` | the module, all of it |
| `SRC/TTIGLA.DEF` | link definition |
| `build.py`, `prepare.py`, `dos.py`, `compare.py`, `ne.py` | the build and the comparison |
| `tools/` | analysis scripts, not used by the build: listing, pseudo code, comparison by instruction |

## Points to know

- **Activation check.** `glareg()` in `SRC/TTIGLA.C` is rebuilt as published, with its constants. Nothing is bypassed.
  Do not print those constants or publish the file as it is. `tools/mc.py` hides them; `nelist.py` and `dec.py` do not.
- Names come from the exports, the message file and the SDK where they exist there. The others are ours, and so are the
  comments. Identical bytes do not prove identical source.
- Forms the match depends on: uninitialised globals are declared in the reverse of their order in memory;
  `init__iniaction` is exported by `_export` only and is not in the DEF file; in `glasts()` the word is printed in both
  branches of the color test.
- The three data files' records are 500, 400 and 100 bytes (`struct action`, `struct glausr`, `struct place`). Their
  `spare` fields are space that the code never touches.

## Found in the original, and kept

- A word whose key the user lacks gives the text for generic actions (`SORKEYO`), not the one for that action (`SORKEY`).
- `genact()` does not call `clrprf()` when the other user has no key for generic actions; its other exits do.
- Nothing in the DLL sets the substate `LISTME`, which starts the paged word list, so that list looks like left-over code.
- `bldlst()` does not check that the list files could be opened.

## Not done

- The DLL was not run on a BBS.
- Nothing was committed. Nothing outside this folder was changed.
- `obj/`, `out/` and `ref/` hold vendor files, and this folder must stay out of the clean-room repositories.
