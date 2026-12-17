#!/usr/bin/env bash
# shellcheck disable=SC2034

iso_name="radj"
iso_label="RADJ_$(date --date="@${SOURCE_DATE_EPOCH:-$(date +%s)}" +%Y%m)"
iso_publisher="Radj Linux <https://github.com/TheToxy1337/radj-linux>"
iso_application="Radj Linux Live/Rescue ISO"
iso_version="$(date --date="@${SOURCE_DATE_EPOCH:-$(date +%s)}" +%Y.%m.%d)"
install_dir="radj"
buildmodes=('iso')
bootmodes=('bios.syslinux'
           'uefi.systemd-boot')
arch="x86_64"
pacman_conf="pacman.conf"
airootfs_image_type="squashfs"
airootfs_image_tool_options=('-comp' 'xz' '-Xbcj' 'x86' '-b' '1M' '-Xdict-size' '1M')
bootstrap_tarball_compression=('zstd' '-c' '-T0' '--auto-threads=logical' '--long' '-19')
file_permissions=(
  ["/etc/shadow"]="0:0:400"
  ["/root"]="0:0:750"
  ["/root/.automated_script.sh"]="0:0:755"
  ["/usr/local/bin/choose-mirror"]="0:0:755"
  ["/usr/local/bin/Installation_guide"]="0:0:755"
  ["/usr/local/bin/livecd-sound"]="0:0:755"
  ["/usr/local/bin/radj-live-user"]="0:0:755"
  ["/usr/local/bin/radj-installer"]="0:0:755"
  ["/usr/local/bin/radj-installer-autostart"]="0:0:755"
  ["/etc/sudoers.d/10-radj"]="0:0:440"
  ["/etc/skel/Desktop/install-radj.desktop"]="0:0:644"
  ["/etc/xdg/autostart/radj-installer.desktop"]="0:0:644"
  ["/usr/share/applications/radj-installer.desktop"]="0:0:644"
)
