#!/bin/bash -e
# Bildschema into the image: the same steps as install.sh, in its image mode (no questions, nothing started).
# files/src.tar is this release's source (made by the GitHub workflow).
rm -rf "${ROOTFS_DIR}/tmp/bildschema-src"
mkdir -p "${ROOTFS_DIR}/tmp/bildschema-src"
tar -xf files/src.tar -C "${ROOTFS_DIR}/tmp/bildschema-src"
on_chroot << EOF2
BILDSCHEMA_SOURCE=/tmp/bildschema-src bash /tmp/bildschema-src/standalone/install.sh --image
# No login with a known password: users come from Raspberry Pi Imager's settings (or none are needed at all).
passwd -l "${FIRST_USER_NAME}"
EOF2
rm -rf "${ROOTFS_DIR}/tmp/bildschema-src"
