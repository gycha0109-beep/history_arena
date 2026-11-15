@echo off
setlocal
cd /d "%~dp0"
set "BLENDER=%LOCALAPPDATA%\LegendaryBattleTools\blender-5.2.3-windows-x64\blender.exe"
if not exist "%BLENDER%" set "BLENDER=C:\Users\hun\Documents\BlenderPortable\blender-5.2.3-windows-x64\blender.exe"
if not exist "%BLENDER%" (echo Blender executable unavailable & pause & exit /b 1)
"%BLENDER%" --background --threads 6 --python "%~dp0tools\musashi_face_hair_rebuild_v1.py"
if errorlevel 1 (echo Rebuild failed & pause & exit /b 1)
start "" "%~dp0assets\characters\musashi\face_hair_rebuild_v1\review.html"
