#!/bin/bash
# Create the audit sandbox: one Multipass VM, audit-sandbox, with a "clean" snapshot that
# every run restores first. Run once, by hand, before starting the supervisor. One sandbox
# serves every audit on this machine.
#
#   bash kit/setup-sandbox.sh
#
# Override the size with environment variables, for example:
#   VM_MEM=8G VM_DISK=60G bash kit/setup-sandbox.sh
set -euo pipefail

NAME=audit-sandbox
IMAGE="${VM_IMAGE:-24.04}"

command -v multipass >/dev/null || { echo "Multipass isn't installed."; exit 1; }
multipass help snapshot >/dev/null 2>&1 || {
  echo "This Multipass has no snapshot command. Update Multipass, then run this again."; exit 1; }

# Size the VM from the host, leaving room for the host and OpenCode.
if [ "$(uname -s)" = "Darwin" ]; then
  host_cpus=$(sysctl -n hw.ncpu)
  host_mem_gb=$(( $(sysctl -n hw.memsize) / 1024 / 1024 / 1024 ))
else
  host_cpus=$(nproc)
  host_mem_gb=$(( $(awk '/MemTotal/ {print $2}' /proc/meminfo) / 1024 / 1024 ))
fi
cpus="${VM_CPUS:-$(( host_cpus > 4 ? host_cpus - 2 : 2 ))}"
mem_gb_default=$(( host_mem_gb > 14 ? host_mem_gb - 6 : 8 ))
mem="${VM_MEM:-${mem_gb_default}G}"
disk="${VM_DISK:-100G}"

echo "Host: ${host_cpus} CPUs, ${host_mem_gb} GB memory, $(uname -m)."
echo "VM:   ${cpus} CPUs, ${mem} memory, ${disk} disk, Ubuntu ${IMAGE}."
echo "Compare these with what the tutorials ask for. Pages that need more get recorded as not runnable."
echo

if multipass info "$NAME" >/dev/null 2>&1; then
  echo "$NAME already exists. Delete it first if you want a fresh one:"
  echo "  multipass delete $NAME && multipass purge"
  exit 1
fi

multipass launch "$IMAGE" --name "$NAME" --cpus "$cpus" --memory "$mem" --disk "$disk"

# Bring the base system up to date, so the snapshot isn't stale on day one.
multipass exec "$NAME" -- sudo apt-get update -q
multipass exec "$NAME" -- sudo DEBIAN_FRONTEND=noninteractive apt-get upgrade -yq

# Snapshots need a stopped instance.
multipass stop "$NAME"
multipass snapshot "$NAME" --name clean
multipass start "$NAME"

echo
echo "Done. Restore before each run with:"
echo "  multipass stop $NAME && multipass restore $NAME.clean --destructive && multipass start $NAME"
multipass list
