#!/usr/bin/env bash
# Creates a SCSI disk and an NVMe drive with the kernel's own emulators, so that
# the tests query them with the real tools. Prints them as KEY=value lines.
set -euo pipefail

modprobe -q scsi_debug nvme-loop 2>/dev/null || true
if ! modinfo scsi_debug nvme-loop >/dev/null 2>&1; then
  { apt-get update && apt-get install -y "linux-modules-extra-$(uname -r)"; } >&2
fi

modprobe scsi_debug dev_size_mb=8
udevadm settle
for block in /sys/bus/pseudo/drivers/scsi_debug/adapter*/host*/target*/*/block/*; do
  echo "SMART_DISK=/dev/${block##*/}"
done

readonly NQN=app-test
modprobe nvme-loop
target=/sys/kernel/config/nvmet
truncate -s 16M /var/tmp/nvme.img
mkdir -p "${target}/subsystems/${NQN}/namespaces/1" "${target}/ports/1"
echo 1 >"${target}/subsystems/${NQN}/attr_allow_any_host"
echo /var/tmp/nvme.img >"${target}/subsystems/${NQN}/namespaces/1/device_path"
echo 1 >"${target}/subsystems/${NQN}/namespaces/1/enable"
echo loop >"${target}/ports/1/addr_trtype"
ln -s "${target}/subsystems/${NQN}" "${target}/ports/1/subsystems/${NQN}"
echo "transport=loop,nqn=${NQN}" >/dev/nvme-fabrics
udevadm settle
for controller in /sys/class/nvme/nvme*; do
  if [[ "$(<"${controller}/subsysnqn")" == "${NQN}" ]]; then
    echo "NVME_DRIVE=/dev/${controller##*/}"
  fi
done
