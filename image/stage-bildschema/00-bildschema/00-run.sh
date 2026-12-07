#!/bin/bash -e
# (Not /tmp: pi-gen mounts an empty tmpfs there inside the chroot.)
# Bildschema into the image: the same steps as install.sh, in its image mode (no questions, nothing started).
# files/src.tar is this release's source (made by the GitHub workflow).
rm -rf "${ROOTFS_DIR}/var/tmp/bildschema-src"
mkdir -p "${ROOTFS_DIR}/var/tmp/bildschema-src"
tar -xf files/src.tar -C "${ROOTFS_DIR}/var/tmp/bildschema-src"
on_chroot << EOF2
# Raspberry Pi Connect (remote access through Raspberry Pi's cloud, not open source) is left out: Tailscale is used.
for p in rpi-connect-lite rpi-connect; do dpkg -s "\$p" >/dev/null 2>&1 && apt-get purge -y "\$p"; done; true
apt-get autoremove -y --purge
BILDSCHEMA_SOURCE=/var/tmp/bildschema-src bash /var/tmp/bildschema-src/standalone/install.sh --image
# No login with a known password: users come from Raspberry Pi Imager's settings (or none are needed at all).
passwd -l "${FIRST_USER_NAME}"
EOF2
rm -rf "${ROOTFS_DIR}/var/tmp/bildschema-src"
