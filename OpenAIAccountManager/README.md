# AI Workspace Manager

A Windows launcher for ChatGPT, Codex CLI / desktop entries, Claude Code, and existing Microsoft Edge / Google Chrome browser profiles.

## Browser profile selection

- Detects local Chrome and Edge profile names from each browser's local profile metadata.
- Lets you choose the profile you normally use for ChatGPT.
- Opens https://chatgpt.com/ inside that selected profile. If you are already signed in there, the browser can use its existing session.
- The app does not extract account credentials, passwords, cookies, access tokens, or session data. It does not claim to identify or verify the account; check the account shown on the ChatGPT page.

## Other features

- Scans Windows Start Menu registrations and shortcuts for ChatGPT, Codex, and Claude.
- Detects `codex` and `claude` CLI commands on PATH.
- Lets you choose a project folder for CLI sessions.
- Does not change IP address, account country, or regional eligibility.

## Build locally

On Windows 10/11 with Python 3.10+:

```powershell
python -m pip install --upgrade pip pyinstaller
pyinstaller --noconfirm --clean --onefile --windowed --name OpenAIAccountManager main.py
```

The executable will be at `dist/OpenAIAccountManager.exe`.

## GitHub Actions build

The workflow at `.github/workflows/build-openai-account-manager.yml` builds the Windows executable on pushes affecting this folder and can also be started manually from the Actions tab. Download the `OpenAIAccountManager-windows` artifact from the completed workflow run.

## Limitations

- Profile names are local browser labels, not verified account identities.
- A browser may reuse an already-running process for that profile.
- Windows packaged apps may expose only an AppUserModelID; Windows launches those through the AppsFolder shell.
- CLI tools must be installed and available on PATH.
- Any phone, identity, or security verification remains with the provider.
