@echo off
echo Starting Vietlott Predictions Frontend...
echo.
echo Opening browser at http://localhost:8088
echo Press Ctrl+C to stop the server
echo.

start http://localhost:8088
python -m http.server 8088
