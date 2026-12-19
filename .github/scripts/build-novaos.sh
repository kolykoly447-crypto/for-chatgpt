#!/usr/bin/env bash
set -Eeuo pipefail

WORKSPACE="${GITHUB_WORKSPACE:-$(pwd)}"
ROOT_DIR="$WORKSPACE/NovaOS"

if [[ "${EUID}" -ne 0 ]]; then
  exec sudo -E bash "$0" "$@"
fi

export DEBIAN_FRONTEND=noninteractive
mkdir -p "$ROOT_DIR"
cd "$ROOT_DIR"

echo "Installing NovaOS ISO build dependencies..."
apt-get update
apt-get install -y --no-install-recommends \
  live-build debootstrap xorriso squashfs-tools \
  grub-pc-bin grub-efi-amd64-bin dosfstools mtools \
  rsync ca-certificates gnupg file

lb clean --purge || true

lb config \
  --mode debian \
  --distribution trixie \
  --architectures amd64 \
  --binary-image iso-hybrid \
  --bootloaders "grub-pc grub-efi" \
  --archive-areas "main contrib non-free non-free-firmware" \
  --apt-recommends true \
  --firmware-binary true \
  --firmware-chroot true \
  --linux-flavours amd64 \
  --debian-installer false \
  --memtest none \
  --checksums sha256 \
  --image-name novaos-0.1-amd64 \
  --iso-application "NovaOS Live" \
  --iso-publisher "NovaOS Project" \
  --iso-preparer "NovaOS live-build" \
  --iso-volume "NOVAOS_01" \
  --bootappend-live "boot=live components username=nova hostname=novaos quiet splash" \
  --bootappend-live-failsafe "boot=live components username=nova hostname=novaos noapic noapm nodma nomce nolapic nosmp nosplash vga=normal"

mkdir -p \
  config/package-lists \
  config/hooks/live \
  config/includes.chroot/usr/share/backgrounds/novaos \
  config/includes.chroot/usr/share/icons/hicolor/scalable/apps \
  config/includes.chroot/usr/local/bin \
  config/includes.chroot/usr/share/applications \
  config/includes.chroot/etc/skel/Desktop \
  config/includes.chroot/etc/skel/.config/autostart \
  config/includes.chroot/etc/skel/.config/xfce4/xfconf/xfce-perchannel-xml

cat > config/package-lists/novaos.list.chroot <<'PACKAGES'
linux-image-amd64
live-boot
live-config
live-config-systemd
systemd-sysv
task-xfce-desktop
xfce4-goodies
xfce4-whiskermenu-plugin
xfce4-notifyd
xfce4-power-manager
xfce4-screenshooter
xfce4-screensaver
xfce4-pulseaudio-plugin
lightdm
lightdm-gtk-greeter
firefox-esr
thunar-archive-plugin
thunar-volman
gvfs
gvfs-backends
gvfs-fuse
network-manager
network-manager-gnome
blueman
pipewire-audio
wireplumber
pavucontrol
materia-gtk-theme
papirus-icon-theme
fonts-liberation
fonts-noto-core
calamares
calamares-settings-debian
zenity
sudo
polkitd
lxqt-policykit
curl
wget
nano
htop
PACKAGES

cat > config/package-lists/novaos-firmware.list.chroot <<'FIRMWARE'
firmware-linux
firmware-linux-nonfree
firmware-iwlwifi
firmware-realtek
firmware-misc-nonfree
FIRMWARE

cat > config/includes.chroot/usr/share/backgrounds/novaos/novaos-wallpaper.svg <<'WALLPAPER'
<svg xmlns="http://www.w3.org/2000/svg" width="1920" height="1080" viewBox="0 0 1920 1080">
  <defs>
    <linearGradient id="bg" x1="0" y1="0" x2="1" y2="1">
      <stop offset="0" stop-color="#071b3a"/>
      <stop offset=".52" stop-color="#123f72"/>
      <stop offset="1" stop-color="#5a48a6"/>
    </linearGradient>
    <radialGradient id="glow" cx="78%" cy="26%" r="70%">
      <stop offset="0" stop-color="#45d8ff" stop-opacity=".42"/>
      <stop offset="1" stop-color="#45d8ff" stop-opacity="0"/>
    </radialGradient>
    <linearGradient id="ribbon" x1="0" y1="0" x2="1" y2="1">
      <stop offset="0" stop-color="#80f0ff" stop-opacity=".75"/>
      <stop offset="1" stop-color="#a89cff" stop-opacity=".12"/>
    </linearGradient>
  </defs>
  <rect width="1920" height="1080" fill="url(#bg)"/>
  <rect width="1920" height="1080" fill="url(#glow)"/>
  <circle cx="1500" cy="260" r="270" fill="#53d9ff" opacity=".14"/>
  <path d="M900 0 C1240 170 1140 410 1460 535 C1640 605 1810 760 1920 930 L1920 1080 L650 1080 C890 850 1050 710 930 540 C820 385 700 180 900 0Z" fill="url(#ribbon)" opacity=".35"/>
  <path d="M1130 0 C1400 230 1270 410 1540 560 C1730 665 1830 800 1920 980" fill="none" stroke="#b8f5ff" stroke-opacity=".22" stroke-width="3"/>
  <g transform="translate(150 390)">
    <rect width="92" height="92" rx="22" fill="#f4fbff"/>
    <path d="M20 20 H43 V43 H20Z M50 20 H73 V43 H50Z M20 50 H43 V73 H20Z M50 50 H73 V73 H50Z" fill="#14518a"/>
    <text x="122" y="67" fill="#fff" font-family="Inter,Segoe UI,Arial,sans-serif" font-size="84" font-weight="700">NovaOS</text>
    <text x="127" y="121" fill="#d5eaff" font-family="Inter,Segoe UI,Arial,sans-serif" font-size="26" letter-spacing="7">A FRESH DESKTOP EXPERIENCE</text>
  </g>
</svg>
WALLPAPER

cat > config/includes.chroot/usr/share/icons/hicolor/scalable/apps/novaos.svg <<'ICON'
<svg xmlns="http://www.w3.org/2000/svg" width="128" height="128" viewBox="0 0 128 128">
 <rect x="8" y="8" width="112" height="112" rx="27" fill="#123f72"/>
 <path d="M31 31h29v29H31zM68 31h29v29H68zM31 68h29v29H31zM68 68h29v29H68z" fill="#eaf9ff"/>
</svg>
ICON

cat > config/includes.chroot/etc/skel/.config/xfce4/xfconf/xfce-perchannel-xml/xfce4-panel.xml <<'PANEL'
<?xml version="1.0" encoding="UTF-8"?>
<channel name="xfce4-panel" version="1.0">
  <property name="configver" type="int" value="2"/>
  <property name="panels" type="array">
    <value type="int" value="1"/>
    <property name="panel-1" type="empty">
      <property name="position" type="string" value="p=6;x=0;y=0"/>
      <property name="length" type="uint" value="100"/>
      <property name="length-adjust" type="bool" value="false"/>
      <property name="position-locked" type="bool" value="true"/>
      <property name="size" type="uint" value="44"/>
      <property name="icon-size" type="uint" value="24"/>
      <property name="autohide-behavior" type="uint" value="0"/>
      <property name="background-style" type="uint" value="0"/>
      <property name="plugin-ids" type="array">
        <value type="int" value="1"/><value type="int" value="2"/>
        <value type="int" value="3"/><value type="int" value="4"/>
        <value type="int" value="5"/><value type="int" value="6"/>
        <value type="int" value="7"/>
      </property>
    </property>
  </property>
  <property name="plugins" type="empty">
    <property name="plugin-1" type="string" value="whiskermenu">
      <property name="button-title" type="string" value="Nova"/>
      <property name="show-button-title" type="bool" value="true"/>
      <property name="show-menu-icons" type="bool" value="true"/>
    </property>
    <property name="plugin-2" type="string" value="tasklist">
      <property name="flat-buttons" type="bool" value="true"/>
      <property name="show-handle" type="bool" value="false"/>
      <property name="show-labels" type="bool" value="true"/>
      <property name="grouping" type="uint" value="1"/>
    </property>
    <property name="plugin-3" type="string" value="separator">
      <property name="expand" type="bool" value="true"/>
      <property name="style" type="uint" value="0"/>
    </property>
    <property name="plugin-4" type="string" value="systray"/>
    <property name="plugin-5" type="string" value="pulseaudio"/>
    <property name="plugin-6" type="string" value="clock">
      <property name="mode" type="uint" value="2"/>
      <property name="digital-format" type="string" value="%H:%M"/>
      <property name="tooltip-format" type="string" value="%A %d %B %Y"/>
    </property>
    <property name="plugin-7" type="string" value="showdesktop"/>
  </property>
</channel>
PANEL

cat > config/includes.chroot/usr/local/bin/novaos-about <<'ABOUT'
#!/bin/sh
set -eu
zenity --info --title="About NovaOS" --window-icon="novaos" \
  --text="<big><b>NovaOS 0.1 · Starlight</b></big>\n\nA Windows-inspired desktop built on Debian GNU/Linux and XFCE.\n\nArchitecture: x86_64 (amd64)\nBoot: GRUB · BIOS + UEFI\n\nIndependent project; not affiliated with Microsoft." \
  --width=430 || true
ABOUT

cat > config/includes.chroot/usr/local/bin/novaos-first-login <<'WELCOME'
#!/bin/sh
set -eu
sleep 4
set_xfconf() {
  xfconf-query -c "$1" -p "$2" --create -t "$3" -s "$4" >/dev/null 2>&1 || true
}
set_xfconf xsettings /Net/ThemeName string Materia-dark
set_xfconf xsettings /Net/IconThemeName string Papirus
set_xfconf xsettings /Gtk/FontName string "Noto Sans 10"
set_xfconf xfwm4 /general/theme string Materia-dark
set_xfconf xfce4-desktop /backdrop/screen0/monitor0/workspace0/last-image string /usr/share/backgrounds/novaos/novaos-wallpaper.svg
set_xfconf xfce4-desktop /backdrop/screen0/monitor0/workspace0/image-style int 5
xfce4-panel --restart >/dev/null 2>&1 || true
if [ ! -e "$HOME/.config/novaos-welcome-shown" ] && command -v zenity >/dev/null 2>&1; then
  zenity --info --title="Welcome to NovaOS" --text="Welcome to NovaOS 0.1 (Starlight).\n\nExplore the desktop, open Firefox, or use Install NovaOS to install the system." --width=420 || true
  mkdir -p "$HOME/.config"
  touch "$HOME/.config/novaos-welcome-shown"
fi
WELCOME

cat > config/includes.chroot/usr/share/applications/novaos-about.desktop <<'DESKTOP'
[Desktop Entry]
Type=Application
Name=About NovaOS
Comment=NovaOS system information
Exec=novaos-about
Icon=novaos
Terminal=false
Categories=System;
DESKTOP

cat > config/includes.chroot/etc/skel/Desktop/About-NovaOS.desktop <<'DESKTOP'
[Desktop Entry]
Type=Application
Name=About NovaOS
Comment=About this operating system
Exec=novaos-about
Icon=novaos
Terminal=false
Categories=System;
DESKTOP

cat > config/includes.chroot/etc/skel/Desktop/Install-NovaOS.desktop <<'DESKTOP'
[Desktop Entry]
Type=Application
Name=Install NovaOS
Comment=Install NovaOS on this computer
Exec=pkexec calamares
Icon=system-software-install
Terminal=false
Categories=System;
DESKTOP

cat > config/includes.chroot/etc/skel/.config/autostart/novaos-first-login.desktop <<'AUTOSTART'
[Desktop Entry]
Type=Application
Name=NovaOS First Login
Exec=/usr/local/bin/novaos-first-login
OnlyShowIn=XFCE;
X-GNOME-Autostart-enabled=true
AUTOSTART

cat > config/hooks/live/0100-novaos-branding.hook.chroot <<'HOOK'
#!/bin/sh
set -e
cat > /usr/lib/os-release <<'OSRELEASE'
NAME="NovaOS"
PRETTY_NAME="NovaOS 0.1 (Starlight)"
ID=novaos
ID_LIKE=debian
VERSION_ID="0.1"
VERSION="0.1 (Starlight)"
VERSION_CODENAME=starlight
DEBIAN_CODENAME=trixie
OSRELEASE
ln -sf ../usr/lib/os-release /etc/os-release
printf 'NovaOS 0.1 (Starlight)\\n \\l\\n' > /etc/issue
printf '%s\\n' 'Welcome to NovaOS 0.1 (Starlight).' > /etc/motd
printf '%s\\n' 'novaos' > /etc/hostname
chmod 0755 /usr/local/bin/novaos-about /usr/local/bin/novaos-first-login
chmod 0755 /etc/skel/Desktop/*.desktop
HOOK

chmod 0755 config/hooks/live/0100-novaos-branding.hook.chroot
chmod 0755 config/includes.chroot/usr/local/bin/novaos-about
chmod 0755 config/includes.chroot/usr/local/bin/novaos-first-login
chmod 0755 config/includes.chroot/etc/skel/Desktop/*.desktop

echo "Building NovaOS live image..."
lb build

ISO=""
for candidate in live-image-amd64.hybrid.iso live-image-amd64.iso; do
  if [[ -f "$candidate" ]]; then ISO="$candidate"; break; fi
done
if [[ -z "$ISO" ]]; then
  ISO="$(find "$ROOT_DIR" -maxdepth 2 -type f -name '*.iso' -printf '%p\\n' | sort | head -n 1 || true)"
fi
if [[ -z "$ISO" || ! -f "$ISO" ]]; then
  echo "Build finished but no ISO was found." >&2
  exit 2
fi

mkdir -p "$ROOT_DIR/dist"
cp -f "$ISO" "$ROOT_DIR/dist/NovaOS-0.1-amd64.iso"
sha256sum "$ROOT_DIR/dist/NovaOS-0.1-amd64.iso" > "$ROOT_DIR/dist/NovaOS-0.1-amd64.iso.sha256"
file "$ROOT_DIR/dist/NovaOS-0.1-amd64.iso"
xorriso -indev "$ROOT_DIR/dist/NovaOS-0.1-amd64.iso" -report_el_torito as_mkisofs

echo "NovaOS ISO created at $ROOT_DIR/dist/NovaOS-0.1-amd64.iso"
echo "SHA-256: $(awk '{print $1}' "$ROOT_DIR/dist/NovaOS-0.1-amd64.iso.sha256")"
