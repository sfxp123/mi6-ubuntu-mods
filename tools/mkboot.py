import struct, hashlib

SRC = "/dev/disk/by-partlabel/boot"
INITRD = "/boot/initrd.img-6.0.0-mi6-suspend1"
OUT = "/root/boot-dbg.img"
EXTRA = b"log_buf_len=8M"

f = open(SRC, "rb")
hdr = bytearray(f.read(4096))
assert hdr[:8] == b"ANDROID!"
ks, kaddr, rs, raddr, ss, saddr, tags, ps, hv, osv = struct.unpack_from("<10I", hdr, 8)
assert ps == 4096 and hv == 0 and ss == 0, (ps, hv, ss)
f.seek(ps)
kernel = f.read(ks)
assert len(kernel) == ks, (len(kernel), ks)

ram = open(INITRD, "rb").read()
assert ram[:2] == b"\x1f\x8b", ram[:4]

struct.pack_into("<I", hdr, 16, len(ram))
ec = bytearray(1024)
ec[:len(EXTRA)] = EXTRA
hdr[608:608 + 1024] = ec

h = hashlib.sha1()
h.update(kernel)
h.update(ram)
hdr[576:608] = h.digest() + b"\0" * 12


def pad(b):
    r = len(b) % ps
    return b if r == 0 else b + b"\0" * (ps - r)


out = bytes(hdr) + pad(kernel) + pad(ram)
open(OUT, "wb").write(out)

d = open(OUT, "rb").read()
cks, ckaddr, crs, craddr, css, csaddr, ctags, cps, chv, cosv = struct.unpack_from("<10I", d, 8)
roff = cps + ((cks + cps - 1) // cps) * cps
print("boot img: ksize", cks, "rsize", crs, "pagesize", cps)
print("extra", d[608:608 + 1024].split(b"\0")[0])
print("ramdisk head", d[roff:roff + 4].hex(), "total", len(d))
