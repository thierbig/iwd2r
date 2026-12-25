"""0x78C4F0 CResCache::CopyFile(nIndex, sName, sSrc, sDst): copies an archive
into the disk cache, unpacking a BIFC chunk by chunk.  A file larger than the
cache is refused (0x78C5C7); when flushing does not make room the cache grows
by the shortfall (0x78C616); a short read ends the copy without moving the
progress (0x78C926) and removes the file."""
import struct
import zlib

import res_model as rm

CASE = rm.case(0x78C4F0, '?CopyFile@CResCache@@QAEHIABVCString@@00@Z', 'CResCache::CopyFile', 'u32', 'CopyFile')
STUBS = CASE.pop('stubs_')


def packed(*sizes, tail=b'', claim=None):
    out = b''
    for i, n in enumerate(sizes):
        raw = bytes((j * (i + 3) + j // 7) & 0xFF for j in range(n))
        z = zlib.compress(raw)
        out += struct.pack('<II', n, len(z)) + z
    return b'BIFCV1.0' + struct.pack('<I', claim if claim is not None else sum(sizes)) + out + tail


RAW = bytes((i * 11 + i // 256) & 0xFF for i in range(2500))
_B = dict(src=b'D:\\a.bif', files={'D:\\a.bif': RAW}, size=100000, free=5000, unused=[1 << 20], step=30)
Z = dict(files={'D:\\a.bif': packed(900, 3000, 200)})
SETS = {
    'raw': {}, 'raw-1024': dict(files={'D:\\a.bif': RAW[:1024]}), 'raw-12': dict(files={'D:\\a.bif': RAW[:12]}),
    'raw-11': dict(files={'D:\\a.bif': RAW[:11]}), 'missing': dict(files={}), 'cannot-write': dict(deny=('c:\\a.bif',)),
    'exact-size': dict(size=2500), 'too-large': dict(size=2499), 'flush-helps': dict(unused=[100, 2500]),
    'grows': dict(unused=[100, 700, 700, 2500]), 'grows-not-enough': dict(unused=[100, 700, 700, 2499]),
    'packed': Z, 'packed-empty': dict(files={'D:\\a.bif': packed()}), 'packed-big-claim': dict(files={
        'D:\\a.bif': packed(10, claim=100001)}), 'packed-negative-claim': dict(files={'D:\\a.bif': packed(10, claim=0xFFFFFFF0)}),
    'packed-short-chunk': dict(files={'D:\\a.bif': packed(900, 3000)[:-20]}),
    'packed-short-head': dict(files={'D:\\a.bif': packed(900, tail=b'abcd')}),
    'slow': dict(step=150, files={'D:\\a.bif': RAW * 6}), 'slow-packed': dict(Z, step=1000),
}
SETS = {k: dict(_B, **v) for k, v in SETS.items()}


def build(side, inp, pe, addrs, ctx):
    w = rm.World(side, pe, addrs, ctx, dict(inp, cache=dict(
        m_nCacheSize=inp['size'], m_nAvailableCacheSize=inp['free'], field_118=9)), STUBS)
    g = w.g
    bar = rm.gm.CHITIN + g.off('CChitin', 'cProgressBar') + g.off('CProgressBar', 'm_nActionProgress')
    g.poke(bar, 'I', 70000)
    m = w.start([3, g.string(b'a.bif'), g.string(inp['src']), g.string(b'C:\\a.bif')], this=w.cache)
    w.show('cache', w.cache, 'CResCache', ('m_nCacheSize', 'm_nAvailableCacheSize', 'field_114', 'field_118'))
    m.at_end.append(lambda: ['progress', g.read(bar, 'I')[0], g.read(
        rm.gm.CHITIN + g.off('CChitin', 'm_bDisplayStale'), 'I')[0]])
    m.at_end.append(lambda: ['files', {k: zlib.crc32(v) for k, v in w.lib.files.items()}])
    return m
