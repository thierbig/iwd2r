"""0x59ADD0 CGameRemoteObjectArray::~CGameRemoteObjectArray(): frees every
bucket's chain from the last bucket down, then the control changes under the
lock, then the table."""
import struct

import gfx_model as gm

STUBS = dict(gm.LOCK_STUBS, SyncDtor=(0x7E6C89, None, 'thiscall', 0),
             CritDtor=(None, '??1CCriticalSection@@UAE@XZ', 'thiscall', 0))
CASE = gm.case(0x59ADD0, '??1CGameRemoteObjectArray@@QAE@XZ',
               'CGameRemoteObjectArray::~CGameRemoteObjectArray', 'void', STUBS)
# Both images destroy the embedded CCriticalSection (+0x66) by storing their
# OWN class vtable pointer into it: exe 0x59AEC6 `mov dword ptr [ebp],
# 0x848218` (ebp = this+0x66; 0x848218 is the exe's ??_7CCriticalSection@@6B@),
# ours 0x5A5594 `mov dword ptr [esi + 0x66], 0xc6c6d4` (iwd2r.map lists
# ??_7CCriticalSection@@6B@ at 0xc6c6d4).  Same store, image-specific value —
# normalized like every other vptr write.
CASE['vptr_norm'] = True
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
    # No-table set: table stays NULL.  Both dtors then skip the delete[] of the
    # bucket array (exe 0x59AEA9 `mov eax,[esi]` / 0x59AEAD `je`, ours
    # 0x5A557A `mov eax,[esi]` / 0x5A557E `je` — same guard), and ours' compat
    # CCriticalSection dtor additionally runs delete(NULL) on the unplanted
    # m_pvMutex (0x5A5591 `push dword ptr [esi + 0x6a]` → ??3 at 0x5A559B);
    # free(NULL) is a no-op, so it must stay unnamed (g.freed drops pointers
    # absent from `names`) rather than being labelled 'table'.
    if b is not None:
        names[table] = 'table'
    ch = chain(inp['changes'], 0x10, 'change')
    g.poke(this, 'IHHIIH', table, len(heads), len(ch), ch[0] if ch else 0, ch[-1] if ch else 0, 4)
    g.freed(names)
    g.on('SyncDtor', lambda this_: (0, None))
    g.on('CritDtor', lambda this_: (0, None))
    # Ours' inlined CSingleLock::Lock dispatches through the embedded
    # CCriticalSection's vptr (mov eax,[esi+0x66]; call dword ptr [eax+4] at
    # ours 0x5a6401).  Plant a fake vtable with slots at BOTH layouts'
    # positions (exe MFC +0x0C/+0x14, ours compat +0x04/+0x08) so the planted
    # bytes match on both sides; rec=False stubs, no recorded trace.
    vt = g.blob(b'', 0x20)
    g.poke(this + 0x66, 'I', vt)
    m = g.start([], this=this)
    lock_at = g._model('CCriticalSection::Lock', 'thiscall', 1, lambda *_: 1, rec=False)
    unlock_at = g._model('CCriticalSection::Unlock', 'thiscall', 0, lambda *_: 1, rec=False)
    m.uc.mem_write(vt, struct.pack('<8I', 0, lock_at, unlock_at, 0, lock_at, unlock_at, 0, 0))
    lo = this + 0x66 - gm.HEAP               # the crit's own vtable slot
    m.heap_map = lambda off: gm.SCRATCH - gm.HEAP if lo < off < lo + 0x20 else off
    return m
