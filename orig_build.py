"""Clean build of TTIGLA.DLL (Global Actions 3.20 for The Major BBS 6.2, DOS), then the comparison.

    python3 build.py      exit 0 only when the DLL is byte-identical to the release's

Deletes obj/, out/ and ref/, stages everything again (prepare.py), then runs BBSMSX, BCC and TLINK in headless DOSBox
Staging.  TLINK's output is the DLL: nothing is changed after the link.  The original DLL is read for the comparison only.
"""
import re, shutil, subprocess, sys
from hashlib import sha256
from pathlib import Path
sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
import dos, prepare

HERE, SRC, OBJ, OUT = prepare.HERE, prepare.SRC, prepare.OBJ, prepare.HERE / 'out'
TOOLS = {'BC31/BIN/BCC.EXE': '87c6dfbad817', 'BC31/BIN/TLINK.EXE': 'ab8b8b96c1bd', 'BBSV6/BBSMSX.EXE': 'dec916da1c16',
         'RUN286/BC3/LIB/C0PHDLL.OBJ': '6a22aed8ab93', 'RUN286/BC3/LIB/PHAPI.LIB': '9a3858381611',
         'BBSV6/DLIB/GSBLIMP.LIB': 'b2d1d7eba42b', 'BBSV6/DLIB/GALIMP.LIB': 'f2dbdf67b221'}


def check_sources():
    """No assembler, no register names, no raw bytes, no placeholder names."""
    for path in sorted(SRC.iterdir()):
        text = path.read_text('ascii')
        assert not re.search(r'\b(_*asm|__emit__|geninterrupt|_[A-D][XLH]|_[SD]I|_[ES]S)\b', text), f'{path.name}: assembler'
        assert not re.search(r'\\x[0-9a-fA-F]', text), f'{path.name}: raw bytes in a string'
        assert not re.search(r'(\b0x[0-9a-f]+[ul]*\s*,\s*){2}0x', text, re.I), f'{path.name}: raw bytes in a table'
        assert not re.search(r'\b(unk|bss|loc|sub|fun|dat|pad|byte|word|dword|var|field)_\w*', text, re.I), \
            f'{path.name}: placeholder name'


def main():
    check_sources()
    for d in (OBJ, OUT, prepare.REF): shutil.rmtree(d, ignore_errors=True)
    OBJ.mkdir(); OUT.mkdir()
    for tool, sha in TOOLS.items():
        assert sha256((dos.KIT / tool).read_bytes()).hexdigest().startswith(sha), f'{tool} is not the expected file'
    prepare.main()
    bad = dos.run(OBJ, 'RUN.BAT') != 0
    for d in OBJ.glob('xdg-*'): shutil.rmtree(d)
    for o in prepare.OBJECTS:
        lines = (OBJ / f'{o}.LOG').read_text('latin1').splitlines()
        errors = [l for l in lines if l.startswith(('Error', 'Fatal'))]
        warnings = [l for l in lines if l.startswith('Warning')]
        made = (OBJ / f'{o}.OBJ').exists()
        bad |= bool(errors) or not made
        print(f'{o}: {len(errors)} errors, {len(warnings)} warnings, object {"made" if made else "MISSING"}')
        for l in errors + warnings: print('   ', l)
    link = (OBJ / 'LINK.LOG').read_text('latin1') if (OBJ / 'LINK.LOG').exists() else 'Error: not run'
    for l in link.splitlines():
        if 'rror' in l or 'arning' in l: print('TLINK:', l)
    if bad or not (OBJ / 'LINK.OK').exists(): print('build failed'); return 1
    shutil.copyfile(OBJ / prepare.DLL, OUT / prepare.DLL)
    return subprocess.run([sys.executable, '-B', str(HERE / 'compare.py')]).returncode


if __name__ == '__main__':
    sys.exit(main())
