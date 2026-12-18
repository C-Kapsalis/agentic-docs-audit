# Set up the sandbox

The agent runs the commands a page gives a reader inside a Multipass VM called `audit-sandbox`. Before each new path, it restores the VM's `clean` snapshot, so every run starts from a fresh Ubuntu. One sandbox serves every audit on the machine.

## Create it

```bash
bash kit/setup-sandbox.sh
```

The script sizes the VM from your machine, leaving room for the host and OpenCode: all CPUs but two, all memory but 6 GB, and a 100 GB disk. It prints the sizes before it launches anything. To choose them yourself:

```bash
VM_CPUS=4 VM_MEM=8G VM_DISK=60G bash kit/setup-sandbox.sh
```

Size the VM for what the docs ask a reader's machine to have. A page that needs more than the VM has is audited by reading, and the agent records the page's stated requirement next to what the VM had.

To use another Ubuntu release, set `VM_IMAGE`, for example `VM_IMAGE=22.04`.

The script updates the VM, stops it, saves the `clean` snapshot and starts it again. Check that commands reach it:

```bash
multipass exec audit-sandbox -- uname -m
```

## Leave room for tutorials that launch their own VM

Some tutorials tell the reader to create a VM themselves. The agent runs that command as written, only renamed to start with `audit-`, and stops `audit-sandbox` first: only one `audit-` VM runs at a time. Your machine needs room for the larger of the two VMs, not both.

The agent deletes and purges a tutorial's VM once the run is recorded.

## Reset it by hand

To put the sandbox back to its clean state, for example after you've used it yourself:

```bash
multipass stop audit-sandbox
multipass restore audit-sandbox.clean --destructive
multipass start audit-sandbox
```

## Replace it

To change the VM's size or Ubuntu release, delete it and create it again. Stop the supervisor first.

```bash
multipass delete audit-sandbox
multipass purge
VM_MEM=12G bash kit/setup-sandbox.sh
```

The agent can't do this itself: its permissions deny deleting `audit-sandbox`, so the clean baseline stays yours to change.

## Related

- {ref}`troubleshoot-no-route`
- {doc}`../explanation/containment`
