#!/bin/bash -e
# The source of everything in the image (GPL): Raspberry Pi's own packages are downloaded and kept with the release,
# Debian's are listed with their permanent address at snapshot.debian.org. Written to the deploy folder.
install -m 0755 files/collect-sources.py "${ROOTFS_DIR}/var/tmp/collect-sources.py"
on_chroot << EOF2
python3 /var/tmp/collect-sources.py /var/tmp/bildschema-sources
EOF2
mkdir -p "${DEPLOY_DIR}"
tar -C "${ROOTFS_DIR}/var/tmp" -cf "${DEPLOY_DIR}/${IMG_NAME}-sources.tar" bildschema-sources
rm -rf "${ROOTFS_DIR}/var/tmp/bildschema-sources" "${ROOTFS_DIR}/var/tmp/collect-sources.py"
