@echo off
setlocal
if not defined FPGA_DEMO_PORT set "FPGA_DEMO_PORT=COM6"
pushd "%~dp0..\.."
py -3 -B -u "%~dp0app\synced-demo-uart.py" "%FPGA_DEMO_PORT%" "%~dp0fpga-demo-uart.txt" --manual --launch-web --catalog "%~dp0data\catalog.json"
popd
pause
