# Roblox Client Plugin Manager (External)

A Windows desktop manager for organizing plugin packages outside the Roblox client.

## Compatibility note

The normal Roblox desktop client does not provide a public, supported API for loading arbitrary third-party plugins. This application does not inject DLLs, patch the client, bypass Roblox security, or run code inside the Roblox process. Its enable/disable control records package state in the manifest; it does not activate modules inside Roblox.

## Build locally

Requirements: Windows 10/11 and the .NET 8 SDK.

Run `build.bat`, or from this directory run:

```powershell
dotnet publish .\PluginManager\RobloxClientPluginManager.csproj -c Release -r win-x64 --self-contained true /p:PublishSingleFile=true
```

## Plugin package format

Create a ZIP containing `manifest.json` at its root:

```json
{
  "name": "Example Security Checks",
  "version": "1.0.0",
  "description": "A package containing documentation and external security rules.",
  "entryPoint": "",
  "enabled": false
}
```

The manager catalogs files only. It never executes plugin contents. Inspect packages before installing them; do not run unknown EXEs or scripts.
