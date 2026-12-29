@echo off
rem PyArrow has no Windows ARM build, so Snapdragon laptops use x64 Python.
if /I "%PROCESSOR_ARCHITECTURE%"=="ARM64" (
  uv sync --python cpython-3.12-windows-x86_64-none
) else (
  uv sync
)
if errorlevel 1 exit /b 1
uv run --no-sync streamlit run streamlit_app.py
