# Agents working on this repository

iOS 16 on the Xiaomi Redmi Note 11 Pro 5G (`veux`, SM6375): the XNU patches (`xnu/patches/`), the boot shim
(`shim/`), the tools (`tools/`) and the kernel build workflow (`.github/workflows/xnu.yml`). Only what was used to
boot the phone lives here.

## Rules

- `README.md` is the guide: what works, then the steps to replicate the build. Keep it exactly what ran on the phone.
  `notes.md` is the dated diary of what worked on the phone. Driver-development detail goes in commit messages.
- Only sources in git: nothing compiled, no vendor files (firmware, IPSWs, DMGs, kernelcaches, device trees from
  Android or Apple, or anything built from them), no personal data (serial numbers, IMEI, accounts).
- Never wipe or flash anything without asking the user first, except test boot images to `boot_b` and slot
  switches, which the user allowed.
- Only claim what a log, capture or pushed doc shows. "Builds", "host-tested" and "seen on the phone" are three
  different statements.
- Three build workflows run on each patch push (`xnu.yml`, `xnu-intel-cache.yml`, `xnu-arm.yml`). A new push
  cancels the `xnu` and `xnu-arm` runs still going; `xnu-intel-cache` is never cancelled (it fills its compiler
  cache), a new run of it waits. So do not push patch changes while a kernel you are waiting for is still building:
  keep them, and push them together once it is built. Use the first kernel that builds, then cancel the other runs
  of that commit except `xnu-intel-cache` (`ci-wait.sh` does it). A commit that changes only a workflow file says
  `[skip ci]`.
