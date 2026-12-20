# Roblox Region Diagnostics

A small, read-only Windows C++ utility that reports selected Windows configuration:
- Windows geographic region code
- Windows user locale
- Windows time zone
- Current-user Internet proxy configuration
- WinHTTP system proxy configuration

The program does **not** change location settings, spoof an IP address, modify Roblox, or bypass Roblox account/region restrictions. Windows settings are not the same as Roblox account location or public-IP geolocation.

## Download the Windows executable

1. Open the **Actions** tab of this repository.
2. Select **Build Roblox Region Diagnostics (Windows)**.
3. Open the latest successful run.
4. Under **Artifacts**, download **RobloxRegionDiagnostics-Windows-x64**.
5. Extract the downloaded ZIP and run `RobloxRegionDiagnostics.exe`.

The workflow runs automatically when the C++ source or workflow changes on `main`. You can also start a build manually with **Run workflow**.

## Build locally

Open an x64 Native Tools Command Prompt for Visual Studio and run:

```bat
cl /nologo /EHsc /std:c++17 /W4 /D_WIN32_WINNT=0x0601 /DWINVER=0x0601 RobloxRegionDiagnostics.cpp /Fe:RobloxRegionDiagnostics.exe /link winhttp.lib
```

The executable is built for Windows x64. GitHub Actions stores each artifact for 30 days.
