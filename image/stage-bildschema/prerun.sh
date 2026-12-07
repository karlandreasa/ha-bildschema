#!/bin/bash -e
# Bildschema OS: builds on pi-gen's stage2 (Raspberry Pi OS Lite).
if [ ! -d "${ROOTFS_DIR}" ]; then
	copy_previous
fi
