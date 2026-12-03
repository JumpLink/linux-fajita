#!/bin/sh
# build-boot.sh OUT DIST: the release files of the kernel built in OUT (a kbuild O= directory, its modules installed
# under OUT/mods), written to DIST: a fastboot-bootable boot image, the kernel and devicetree, the modules, the
# configuration and SHA256SUMS.
#
# The boot image's initramfs is the one of VibeOS 0.1.3's boot image for the OnePlus 6T, checked against its sha256. It
# is downloaded from this repository's `vibeos-0.1.3-base` release, because vibeos.top no longer serves per-device boot
# images. Its modules are replaced by this kernel's: the ones it had, plus storage, USB, power and clocks with their
# dependencies (addmods.py).
set -eu
O=$(cd "$1" && pwd) DIST=$2
H=$(cd "$(dirname "$0")" && pwd)
BASE_URL=https://github.com/JumpLink/linux-fajita/releases/download/vibeos-0.1.3-base/vibeos-device-oneplus-6t-0.1.3-boot.img
BASE_SHA=fc6d307732badf2efbca7c77d3ee6b5cfdc811ce445f66b3b9902e6ed563bc3e
# 0.1.3's own command line starts Plymouth, which this kernel's first boots did not get past; the console and
# systemd's status take its place. fw_devlink.sync_state=timeout lets the regulators and clocks that no driver claims
# go to their sleep state instead of staying on.
CMDLINE="plymouth.enable=0 console=ttyMSM0,115200 console=tty0 systemd.show_status=1 fw_devlink.sync_state=timeout"
CACHE=${CACHE:-$HOME/.cache/fajita-release}

K=$(cat "$O/include/config/kernel.release")
M=$O/mods/lib/modules/$K
[ -f "$M/modules.dep" ] || { echo "no modules for $K in $O/mods" >&2; exit 1; }
mkdir -p "$CACHE" "$DIST"
W=$(mktemp -d)
trap 'rm -rf "$W"' EXIT

B=$CACHE/$(basename "$BASE_URL")
[ -f "$B" ] && echo "$BASE_SHA  $B" | sha256sum -c --status || curl -fsSL -o "$B" "$BASE_URL"
echo "$BASE_SHA  $B" | sha256sum -c --quiet
unpack_bootimg --boot_img "$B" --out "$W/base" >/dev/null
R=$W/rd
mkdir "$R"
zstd -dc "$W/base/ramdisk" > "$W/base.cpio"
# the device nodes fail without root; newc.py takes them from base.cpio
(cd "$R" && cpio -id --quiet --no-absolute-filenames < "$W/base.cpio" 2>&1 | grep -v 'Cannot mknod' >&2 || :)

OLD=$(cd "$R/lib/modules" && ls -d */ | tr -d / | head -1)
mkdir -p "$R/lib/modules/$K"
for f in $(cd "$R/lib/modules/$OLD" && find kernel -name '*.ko' -o -name '*.ko.*'); do
	n=${f%.ko*}.ko
	if [ -f "$M/$n.zst" ]; then g=$n.zst
	elif [ -f "$M/$n" ]; then g=$n
	elif grep -q "/$(basename "$n")\$" "$M/modules.builtin"; then continue
	else echo "not in $K: $n"; continue
	fi
	mkdir -p "$R/lib/modules/$K/$(dirname "$g")"
	cp "$M/$g" "$R/lib/modules/$K/$g"
done
python3 -I "$H/addmods.py" "$M" "$R/lib/modules/$K"
cp "$M"/modules.builtin* "$M/modules.order" "$R/lib/modules/$K/"
rm -rf "${R:?}/lib/modules/$OLD"
sed -i "s/^KVER=.*/KVER=$K/" "$R/etc/vibeos-initramfs.conf"
depmod -b "$R" "$K"
python3 -I "$H/newc.py" "$W/base.cpio" "$R" "$W/ramdisk.cpio"
zstd -q -19 < "$W/ramdisk.cpio" > "$W/ramdisk.zst"

cat "$O/arch/arm64/boot/Image.gz" "$O/arch/arm64/boot/dts/qcom/sdm845-oneplus-fajita.dtb" > "$DIST/Image.gz-dtb-$K"
mkbootimg --header_version 0 --kernel "$DIST/Image.gz-dtb-$K" --ramdisk "$W/ramdisk.zst" \
	--base 0 --kernel_offset 0x8000 --ramdisk_offset 0x1000000 --tags_offset 0x100 --pagesize 4096 \
	--cmdline "$CMDLINE" -o "$DIST/boot-$K.img"
cp "$O/.config" "$DIST/config-$K"
tar -C "$O/mods/lib/modules" --owner=0 --group=0 --numeric-owner --sort=name --exclude="$K/build" --exclude="$K/source" \
	-cf - "$K" | gzip -9n > "$DIST/modules-$K.tar.gz"
(cd "$DIST" && sha256sum -- * | grep -v ' SHA256SUMS$' > SHA256SUMS)
echo "$K"
ls -l "$DIST"
