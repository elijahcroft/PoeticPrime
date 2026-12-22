"""gwnum64.lib's assembly objects hold local symbols with no section. MSVC's linker ignores them, lld refuses them.
Check that nothing actually uses them, then mark them absolute (section -1)."""
import struct, sys, collections
b = bytearray(open(sys.argv[1], 'rb').read()); p = 8; fixed = used = 0; seen = collections.Counter()
while p < len(b):
    size = int(b[p+48:p+58]); o = p + 60
    mach, ns, _, sp, nsym = struct.unpack_from('<HHIII', b, o)
    if mach == 0x8664 and nsym:
        bad = set(); i = 0; st = o + sp
        while i < nsym:
            e = st + 18 * i; val, sec, typ, cls, aux = struct.unpack_from('<IhHBB', b, e + 8)
            if sec == 0 and cls not in (2, 105) :
                seen[cls] += 1 ; bad.add(i); struct.pack_into('<h', b, e + 12, -1); fixed += 1
            i += 1 + aux
        opt = struct.unpack_from('<H', b, o + 16)[0]
        for s in range(ns):
            h = o + 20 + opt + 40 * s; rp, = struct.unpack_from('<I', b, h + 24); nr, = struct.unpack_from('<H', b, h + 32); fl, = struct.unpack_from('<I', b, h + 36)
            if fl & 0x01000000 and nr == 0xffff: nr, = struct.unpack_from('<I', b, o + rp)
            for r in range(nr):
                if struct.unpack_from('<I', b, o + rp + 10 * r + 4)[0] in bad: used += 1
    p = o + size + (size & 1)
print(seen, 'fixed', fixed, 'relocations using them', used); open(sys.argv[2], 'wb').write(b)
