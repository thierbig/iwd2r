"""0x7BED50 CVidMode::AddDisposableTexture(id): remembers a texture for later
deletion, once: an id already in the list, the last entry included, is not
added again (0x7BED9F jumps over the AddTail).

The exe builds its CSingleLock out of line (ctor 0x7E6CBB, Lock 0x7E6CE2,
Unlock 0x7E6CF7, all inline_ok stubs); ours inlines CSingleLock and dispatches
through the embedded CCriticalSection's vtable, so the ours side plants a fake
vtable whose Lock/Unlock slots are absorbed vstubs (c405e00 pattern).  Neither
side records the lock calls; what is compared is the list walk and the AddTail.
"""
import gfx_model as gm

STUBS = dict(gm.LOCK_STUBS, AddTail=(0x7FBE4E, '?AddTail@CPtrList@@QAEPAU__POSITION@@PAX@Z', 'thiscall', 1))
CASE = gm.case(0x7BED50, '?AddDisposableTexture@CVidMode@@QAEXH@Z', 'CVidMode::AddDisposableTexture', 'void', STUBS)
SETS = {f'{len(ids)}-{n}': dict(ids=ids, id=n) for ids in ((), (5,), (5, 9), (5, 9, 7)) for n in (5, 7, 9, 11)}
SETS['neg-found'] = dict(ids=(-3,), id=-3)
SETS['neg-append'] = dict(ids=(5,), id=-3)


def build(side, inp, pe, addrs, ctx):
    g = gm.Gfx(side, pe, addrs, ctx, is3d=1, stubs=STUBS)
    head = gm.MODE + g.off('CVidMode', 'm_lDisposableTextureIds')
    nodes = [g.blob(b'', 12) for _ in inp['ids']]
    g.on('AddTail', lambda this, v: (1, [this == head, v]))
    m = g.start([inp['id']], this=gm.MODE)
    for i, (n, v) in enumerate(zip(nodes, inp['ids'])):
        g.write(n, '3I', nodes[i + 1] if i + 1 < len(nodes) else 0,
                nodes[i - 1] if i else 0, v & 0xFFFFFFFF)
    g.write(head + 4, '3I', nodes[0] if nodes else 0, nodes[-1] if nodes else 0, len(nodes))
    if side == 'ours':
        from machine import STUB_PAGE
        LOCKV, UNLOCKV = STUB_PAGE + 0x160, STUB_PAGE + 0x180
        critvt = g.alloc(0x10)
        g.write(gm.MODE + g.off('CVidMode', 'm_disposableTexturesCritSect'), 'I', critvt)
        g.write(critvt + 4, '2I', LOCKV, UNLOCKV)
        m.add_stub({'name': 'CCriticalSection::Lock', 'kind': 'code', 'addr': LOCKV,
                    'conv': 'thiscall', 'nargs': 1, 'pop': 4, 'inline_ok': True,
                    'default': {'ret': 1}})
        m.add_stub({'name': 'CCriticalSection::Unlock', 'kind': 'code', 'addr': UNLOCKV,
                    'conv': 'thiscall', 'nargs': 0, 'pop': 0, 'inline_ok': True,
                    'default': {'ret': 1}})
    return m
