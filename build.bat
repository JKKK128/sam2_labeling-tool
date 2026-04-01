@echo off
rmdir /s /q build
rmdir /s /q dist
del /q *.spec

pyinstaller ^
  --noconfirm ^
  --windowed ^
  --name Sam2BoxTool ^
  main.py