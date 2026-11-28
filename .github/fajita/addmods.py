#!/usr/bin/python3 -I
# addmods.py SRC DST: copy the modules for boot (storage, USB, power, clocks, ext4, input) from SRC (a full
# lib/modules/KVER) into DST, with their dependency closure from SRC's modules.dep
import os, shutil, sys
src, dst = sys.argv[1:3]
want_dirs = ('kernel/drivers/ufs', 'kernel/drivers/scsi', 'kernel/drivers/usb', 'kernel/drivers/phy',
             'kernel/drivers/regulator', 'kernel/drivers/soc', 'kernel/drivers/clk', 'kernel/drivers/interconnect',
             'kernel/drivers/pinctrl', 'kernel/drivers/mfd', 'kernel/drivers/extcon', 'kernel/drivers/i2c',
             'kernel/drivers/spmi', 'kernel/drivers/nvmem', 'kernel/drivers/input', 'kernel/drivers/reset',
             'kernel/drivers/mailbox', 'kernel/drivers/firmware', 'kernel/drivers/power/reset',
             'kernel/drivers/rpmsg', 'kernel/drivers/pmdomain', 'kernel/drivers/thermal',
             'kernel/fs/ext4', 'kernel/fs/jbd2', 'kernel/fs/mbcache', 'kernel/fs/nls', 'kernel/lib', 'kernel/crypto')
skip = ('kernel/drivers/usb/serial', 'kernel/drivers/input/joystick', 'kernel/drivers/input/tablet',
        'kernel/drivers/scsi/fcoe', 'kernel/drivers/usb/gadget/legacy')
dep = {}
for line in open(os.path.join(src, 'modules.dep')):
    m, _, d = line.partition(':')
    dep[m] = d.split()
todo = [m for m in dep if m.startswith(want_dirs) and not m.startswith(skip)]
seen = set()
while todo:
    m = todo.pop()
    if m in seen:
        continue
    seen.add(m)
    todo += dep.get(m, [])
size = 0
for m in sorted(seen):
    os.makedirs(os.path.dirname(os.path.join(dst, m)), exist_ok=True)
    shutil.copy2(os.path.join(src, m), os.path.join(dst, m))
    size += os.path.getsize(os.path.join(src, m))
print('%d modules, %.1f MiB' % (len(seen), size / 1048576))
