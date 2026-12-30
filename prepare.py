"""Stage the inputs of the TTIGLA.DLL (Global Actions 3.20, for The Major BBS 6.2 DOS) build in obj/ and ref/.

The sources come from SRC/.  Every other input is a genuine vendor file: the compiler, extender and developer's kit that DOS
reads from K: (see dos.py), and the release's own message file.
"""
import subprocess, tempfile, zipfile
from hashlib import sha256
from pathlib import Path

HERE = Path(__file__).resolve().parent
SRC, OBJ, REF = HERE / 'SRC', HERE / 'obj', HERE / 'ref'
SHELF = Path.home().joinpath('Claude/ibw/bbs/software/MAJORBBS-WORLDGROUP/2 Modules/Chat & Teleconference/Global Actions (WL)')
ARCHIVE = SHELF / 'Global Actions (WL) 3.20 DOS.zip'
ARCHIVE_SHA = 'aafb3f00458cd2bfa0a2ad0d5aeaec9006e4b126485714b6672bb2d7be797c3f'
DLL, MSGFILE = 'TTIGLA.DLL', 'TTIGLA.MSG'
SHA = '7a630b05957e7ea8ba8d05d21d85df6ab99406625e5d9b0b4c5c589f8d3aba06'
OBJECTS = ['TTIGLA']
START = r'K:\RUN286\BC3\LIB\C0PHDLL'
LIBS = [r'K:\RUN286\BC3\LIB\PHAPI', r'K:\BBSV6\DLIB\GALIMP', r'K:\BBSV6\DLIB\GSBLIMP']
# the developer's kit's MAKDLL.CFG, with this build's directories
CFG = ['-2 -P-c -d -mh! -h -Tt', '-O -DTSC_C -DPHARLAP -K -c', '-O -Ob -Oe -Os -k- -Ol -Op',
       '-weas -wpin -wamb -wamp -wdef -wnod -w-pro', '-wstv -wuse -wcln -wsig -wucp -g255',
       r'-I.;K:\BBSV6\SRC;K:\BC31\INCLUDE;K:\RUN286\INC']


def member(name):
    """One file straight from TTIGLA.ZIP in the release archive, which is only read.

    Its members are imploded, which Python's zipfile cannot unpack, so Info-ZIP does it.
    """
    with zipfile.ZipFile(ARCHIVE) as z, tempfile.TemporaryDirectory() as d:
        inner = Path(d) / 'TTIGLA.ZIP'
        inner.write_bytes(z.read('TTIGLA.ZIP'))
        return subprocess.run(['unzip', '-p', str(inner), name], check=True, stdout=subprocess.PIPE).stdout


def put(where, name, lines):
    (where / name).write_bytes(('\r\n'.join(lines) + '\r\n').encode('ascii'))


def stage(where):
    """Sources with DOS line ends, the release's message file, the compiler configuration."""
    where.mkdir(parents=True, exist_ok=True)
    (where / MSGFILE).write_bytes(member(MSGFILE))
    for f in SRC.iterdir(): (where / f.name).write_bytes(f.read_bytes().replace(b'\n', b'\r\n'))
    put(where, 'CC.CFG', CFG)


def main():
    """Fill ref/ and obj/ and write the batch file of the whole build."""
    REF.mkdir(exist_ok=True)
    assert sha256(ARCHIVE.read_bytes()).hexdigest() == ARCHIVE_SHA, 'not the expected archive'
    original = member(DLL)
    assert sha256(original).hexdigest() == SHA, 'not the expected DLL'
    (REF / DLL).write_bytes(original)
    stage(OBJ)
    put(OBJ, 'BUILD.LNK', [START + ' +'] + [' +\r\n'.join(OBJECTS), DLL, 'TTIGLA.MAP', ' '.join(LIBS) + ' /m /Twd /s /n', 'TTIGLA.DEF'])
    put(OBJ, 'RUN.BAT', ['@echo off', r'path k:\bc31\bin', r'k:\bbsv6\bbsmsx TTIGLA > MSX.LOG'] +
        [f'bcc +CC.CFG {o}.C > {o}.LOG' for o in OBJECTS] +
        ['tlink @BUILD.LNK > LINK.LOG', 'if errorlevel 1 goto done', 'echo ok > LINK.OK', ':done', 'exit'])
