# AI Workspace Manager

A small Windows desktop launcher for ChatGPT, Codex CLI / desktop entries, Claude Code, and existing Microsoft Edge / Google Chrome profiles.

## Features

- Scans Windows Start Menu registrations and shortcuts for ChatGPT, Codex, and Claude.
- Detects \`codex\` and \`claude\` CLI commands on PATH.
- Lists Chrome and Edge browser profiles so you can open ChatGPT in the profile where you already use your account.
- Lets you choose a project folder for CLI sessions.
- Does not collect credentials, cookies, access tokens, or account data.

## Important account and verification note

The browser profile picker selects a local browser profile, not a provider account by reading credentials. OpenAI and Anthropic sign-in and any requested phone, identity, or security verification stay on their official websites. This app does not bypass verification, alter account country, or change IP addresses.

## Build locally

On Windows 10/11 with Python 3.10+:

\`\`\`powershell
python -m pip install --upgrade pip pyinstaller
pyinstaller --noconfirm --clean --onefile --windowed --name OpenAIAccountManager main.py
\`\`\`

The executable will be at \`dist/OpenAIAccountManager.exe\`.

## GitHub Actions build

A workflow is included at \`.github/workflows/build-openai-account-manager.yml\`. It builds the Windows executable on pushes affecting this folder and can also be started manually from the Actions tab. Download the \`OpenAIAccountManager-windows\` artifact from the completed workflow run.

## Limitations

- Windows packaged apps may expose only an AppUserModelID; Windows launches those through the AppsFolder shell.
- Browser profile names are local profile labels. They are not verified account identities.
- CLI tools must be installed and available on PATH.
