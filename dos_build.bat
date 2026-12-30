@echo off
rem Native DOS build script for global-actions-wl (TTIGLA.DLL)
rem No Python required. Override tool paths via environment variables:
rem   set BC_DIR=C:\BC31
rem   set WG_INC=C:\WGSDEV\INC
rem   set WG_LIB=C:\WGSDEV\LIB
rem   set PHAR_DIR=C:\PHARLAP

if "%BC_DIR%"=="" set BC_DIR=C:\BC31
if "%WG_INC%"=="" set WG_INC=C:\WGSDEV\INC
if "%WG_LIB%"=="" set WG_LIB=C:\WGSDEV\LIB
if "%PHAR_DIR%"=="" set PHAR_DIR=C:\PHARLAP

if not exist obj mkdir obj
if not exist out mkdir out

echo Building DOS target TTIGLA.DLL using %BC_DIR%\BIN\BCC.EXE ...
%BC_DIR%\BIN\BCC.EXE -c -ml -2 -w- -K -k- -N- -d -ISRC -I%WG_INC% -I%BC_DIR%\INCLUDE -I%PHAR_DIR%\INC -nobj SRC\TTIGLA.C
if errorlevel 1 goto fail

%BC_DIR%\BIN\TLINK.EXE /Tw /c /C /m /n obj\TTIGLA.obj, out\TTIGLA.DLL, out\TTIGLA.map, %WG_LIB%\wgserver.lib %WG_LIB%\galgsbl.lib %BC_DIR%\LIB\cl.lib, SRC\TTIGLA.DEF
if errorlevel 1 goto fail
echo SUCCESS: Built out\TTIGLA.DLL
goto end

:fail
echo ERROR: DOS build of TTIGLA.DLL failed.
exit /b 1

:end
