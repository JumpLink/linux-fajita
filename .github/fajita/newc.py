#!/usr/bin/python3 -I
# newc.py BASE DIR OUT: a cpio (newc) archive OUT of the tree DIR, with the device nodes of the archive BASE that DIR
# lacks (an unprivileged extraction cannot make them). Owner root, mtime 0, entries sorted: the same input gives the
# same bytes.
import os, stat, sys

base, top, out = sys.argv[1:4]


def entries(path):
    """(name, mode, rdevmajor, rdevminor, data) of each entry in a newc archive"""
    d = open(path, 'rb').read()
    i = 0
    while True:
        h = d[i:i + 110]
        if h[:6] != b'070701':
            raise SystemExit('%s: not a newc archive at %d' % (path, i))
        f = [int(h[6 + 8 * k:14 + 8 * k], 16) for k in range(13)]
        mode, size, rmaj, rmin, nlen = f[1], f[6], f[9], f[10], f[11]
        name = d[i + 110:i + 110 + nlen - 1].decode()
        i = (i + 110 + nlen + 3) & ~3
        data = d[i:i + size]
        i = (i + size + 3) & ~3
        if name == 'TRAILER!!!':
            return
        yield name, mode, rmaj, rmin, data


def header(ino, mode, nlink, size, rmaj, rmin, name):
    n = name.encode() + b'\0'
    h = b'070701' + b''.join(b'%08X' % v for v in (ino, mode, 0, 0, nlink, 0, size, 0, 0, rmaj, rmin, len(n), 0))
    return h + n + b'\0' * (-(110 + len(n)) % 4)


items = {}
for root, dirs, files in os.walk(top):
    for n in dirs + files:
        p = os.path.join(root, n)
        st = os.lstat(p)
        rel = os.path.relpath(p, top)
        if stat.S_ISREG(st.st_mode):
            items[rel] = (st.st_mode, 0, 0, open(p, 'rb').read())
        elif stat.S_ISLNK(st.st_mode):
            items[rel] = (st.st_mode, 0, 0, os.readlink(p).encode())
        elif stat.S_ISDIR(st.st_mode):
            items[rel] = (st.st_mode, 0, 0, b'')
for name, mode, rmaj, rmin, data in entries(base):
    name = os.path.normpath(name)
    if (stat.S_ISCHR(mode) or stat.S_ISBLK(mode)) and name not in items:
        items[name] = (mode, rmaj, rmin, b'')

with open(out, 'wb') as o:
    for ino, name in enumerate(sorted(items), 1):
        mode, rmaj, rmin, data = items[name]
        o.write(header(ino, mode, 2 if stat.S_ISDIR(mode) else 1, len(data), rmaj, rmin, name))
        o.write(data + b'\0' * (-len(data) % 4))
    o.write(header(0, 0, 1, 0, 0, 0, 'TRAILER!!!'))
    o.write(b'\0' * (-o.tell() % 512))
print('%d entries' % len(items))
