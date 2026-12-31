@echo off
setlocal
where dotnet >nul 2>nul
if errorlevel 1 (
  echo .NET 8 SDK not found. Install the .NET 8 SDK first.
  pause
  exit /b 1
)
cd /d "%~dp0"
dotnet publish ".\PluginManager\RobloxClientPluginManager.csproj" -c Release -r win-x64 --self-contained true /p:PublishSingleFile=true
if errorlevel 1 (
  echo Build failed.
  pause
  exit /b 1
)
echo.
echo EXE output:
echo %cd%\PluginManager\bin\Release\net8.0-windows\win-x64\publish\RobloxClientPluginManager.exe
pause
