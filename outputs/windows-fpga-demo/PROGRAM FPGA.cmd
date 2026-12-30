@echo off
setlocal
title Program EDGE Artix-7
if not defined FPGA_DEMO_VIVADO set "FPGA_DEMO_VIVADO=C:\AMDDesignTools\2025.2\Vivado\bin\vivado.bat"
pushd "%~dp0FPGA"
call "%FPGA_DEMO_VIVADO%" -mode batch -source program.tcl -nolog -nojournal
popd
pause
