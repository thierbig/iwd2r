"""0x78C4F0 CResCache::CopyFile copies a plain archive or unpacks a BIFC.

Cover the cache limit, flushing and growth, progress updates and a short
chunk header, which removes the partial file. Omit packed-short-chunk:
the exe leaks pBuffer at 0x78C7C9 and we deliberately free it.
"""
import struct
import zlib

import res_model as rm

CASE = rm.case(0x78C4F0, '?CopyFile@CResCache@@QAEHIABVCString@@00@Z', 'CResCache::CopyFile', 'u32', 'CopyFile')
# In CDimm the cache spans +0xF0 up to the key table at +0x24C.
CASE.update(this_class='CResCache', this_size=0x15C,
            members=('m_nCacheSize', 'm_nAvailableCacheSize', 'field_114', 'field_118'))
STUBS = CASE.pop('stubs_')
CASE['extra']['f_writeok_ours'] = ('map', '?WriteOk@CFile@@QAEHXZ')
# MSVC and MinGW import these from different CRT DLLs. Resolve each
# by its unique import name on this build.
for name in ('memset', 'memcpy', 'memmove'):
    CASE['extra'][f'imp_{name}_ours'] = ('import', name)


def packed(*sizes, tail=b'', claim=None):
    chunks = bytearray()
    for i, n in enumerate(sizes):
        raw = bytes((j * (i + 3) + j // 7) & 0xFF for j in range(n))
        compressed = zlib.compress(raw)
        chunks += struct.pack('<II', n, len(compressed)) + compressed
    size = sum(sizes) if claim is None else claim
    return b'BIFCV1.0' + struct.pack('<I', size) + chunks + tail


SRC = r'D:\a.bif'
DST = r'C:\a.bif'
RAW = bytes((i * 11 + i // 256) & 0xFF for i in range(2500))
PACKED = packed(900, 3000, 200)
_BASE = dict(files={SRC: RAW}, size=100000, free=5000, unused=[1 << 20], step=30)
SETS = {
    'raw': {},
    'raw-1024': dict(files={SRC: RAW[:1024]}),
    'raw-12': dict(files={SRC: RAW[:12]}),
    'raw-11': dict(files={SRC: RAW[:11]}),
    'missing': dict(files={}),
    'cannot-write': dict(deny=(DST.lower(),)),
    'exact-size': dict(size=len(RAW), free=len(RAW)),
    'too-large': dict(size=len(RAW) - 1, free=len(RAW) - 1),
    'flush-helps': dict(unused=[100, 2500]),
    'grows': dict(unused=[100, 700, 700, 2500]),
    'grows-not-enough': dict(unused=[100, 700, 700, 2499]),
    'packed': dict(files={SRC: PACKED}),
    'packed-empty': dict(files={SRC: packed()}),
    'packed-big-claim': dict(files={SRC: packed(10, claim=100001)}),
    'packed-negative-claim': dict(files={SRC: packed(10, claim=0xFFFFFFF0)}),
    'packed-short-head': dict(files={SRC: packed(900, tail=b'abcd')}),
    'slow': dict(step=150, files={SRC: RAW * 6}),
    'slow-packed': dict(step=1000, files={SRC: PACKED}),
}
SETS = {k: dict(_BASE, **v) for k, v in SETS.items()}


def build(side, inp, pe, addrs, ctx):
    w = rm.World(side, pe, addrs, ctx, dict(inp, cache=dict(
        m_nCacheSize=inp['size'], m_nAvailableCacheSize=inp['free'], field_118=9)), STUBS)
    g = w.g
    bar = rm.gm.CHITIN + g.off('CChitin', 'cProgressBar') + g.off('CProgressBar', 'm_nActionProgress')
    g.poke(bar, 'I', 70000)
    m = w.start([3, g.string(b'a.bif'), g.string(SRC.encode()), g.string(DST.encode())], this=w.cache)
    if side == 'ours':
        # The file model writes to memory. WriteOk cannot inspect a real FILE here.
        g._model('CFile::WriteOk', 'thiscall', 0,
                 lambda this: (int(this in w.lib.open_files), None),
                 at=g.a('f_writeok'), rec=False)
    w.show('cache', w.cache, CASE['this_class'], CASE['members'])
    m.at_end.append(lambda: ['progress', g.read(bar, 'I')[0], g.read(
        rm.gm.CHITIN + g.off('CChitin', 'm_bDisplayStale'), 'I')[0]])
    m.at_end.append(lambda: ['files', {k: zlib.crc32(v) for k, v in w.lib.files.items()}])
    return m
