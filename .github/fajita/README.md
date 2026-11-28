# OnePlus 6T release build

`.github/workflows/fajita-release.yml` builds the release files of a `fajita-*` tag and drafts a pre-release with
them; a push to `op6t-release` (or a run by hand) only uploads them as an artifact.

| File | What it is |
| --- | --- |
| `defconfig` | the kernel configuration (`make savedefconfig`); `olddefconfig` makes the full one from it |
| `build-boot.sh OUT DIST` | the release files of a kernel built in `OUT`: boot image, `Image.gz-dtb`, modules, config, `SHA256SUMS` |
| `addmods.py` | the modules the initramfs gets beyond its own list: storage, USB, power, clocks, with their dependencies |
| `newc.py` | the initramfs archive, without root: it takes the device nodes from VibeOS's own initramfs |

The workflow also writes `SOURCE` (repository, commit, run), which `nura-to-vibeos --kernel` carries into the device zip.

The boot image's initramfs is the one of VibeOS 0.1.3's boot image for the 6T, downloaded from vibeos.top and checked
against its sha256, with its modules replaced by this kernel's. The modules are signed with a key the build makes and
throws away, so modules of one build do not load into another's kernel: install both from the same release.

Locally, in any Debian trixie with the packages the workflow installs:

```sh
mkdir -p out && cp .github/fajita/defconfig out/.config
make O=out ARCH=arm64 CROSS_COMPILE=aarch64-linux-gnu- olddefconfig
make O=out ARCH=arm64 CROSS_COMPILE=aarch64-linux-gnu- -j"$(nproc)" Image.gz dtbs modules
make O=out ARCH=arm64 CROSS_COMPILE=aarch64-linux-gnu- INSTALL_MOD_PATH=out/mods INSTALL_MOD_STRIP=1 modules_install
sh .github/fajita/build-boot.sh out dist
```
