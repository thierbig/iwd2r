"""0x59ADD0 CGameRemoteObjectArray::~CGameRemoteObjectArray(): frees every
bucket's chain from the last bucket down, then the control changes under the
lock, then the table."""
import struct

import gfx_model as gm

STUBS = dict(gm.LOCK_STUBS, SyncDtor=(0x7E6C89, None, 'thiscall', 0),
             CritDtor=(None, '??1CCriticalSection@@UAE@XZ', 'thiscall', 0))
CASE = gm.case(0x59ADD0, '??1CGameRemoteObjectArray@@QAE@XZ',
               'CGameRemoteObjectArray::~CGameRemoteObjectArray', 'void', STUBS)
SETS = {'empty': dict(buckets=(), changes=0), 'no-table': dict(buckets=None, changes=2),
        'three': dict(buckets=(2, 0, 3), changes=0), 'all': dict(buckets=(1, 1, 4, 0), changes=3),
        'one-change': dict(buckets=(0,), changes=1)}


def build(side, inp, pe, addrs, ctx):
    g = gm.Gfx(side, pe, addrs, ctx, stubs=STUBS)
    names = {}

    def chain(n, link, label):
        blocks = [g.blob(b'n' * 0x18) for _ in range(n)]
        for i, b in enumerate(blocks):
            names[b] = f'{label}.{i}'
            g.poke(b + link, 'I', blocks[i + 1] if i + 1 < n else 0)
        return blocks
    this = g.blob(b'z' * 0x60, 0xA0)
    b = inp['buckets']
    heads = [(chain(n, 0xC, 'bucket%d' % i) or [0])[0] for i, n in enumerate(b or ())]
    table = g.blob(struct.pack('<%dI' % len(heads), *heads)) if b is not None else 0
    names[table] = 'table'
    ch = chain(inp['changes'], 0x10, 'change')
    g.poke(this, 'IHHIIH', table, len(heads), len(ch), ch[0] if ch else 0, ch[-1] if ch else 0, 4)
    g.freed(names)
    g.on('SyncDtor', lambda this_: (0, None))
    g.on('CritDtor', lambda this_: (0, None))
    m = g.start([], this=this)
    lo = this + 0x66 - gm.HEAP               # the lock's own vtable
    m.heap_map = lambda off: gm.SCRATCH - gm.HEAP if lo <= off < lo + 0x20 else off
    return m
