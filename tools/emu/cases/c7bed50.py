"""0x7BED50 CVidMode::AddDisposableTexture(id): remembers a texture for later
deletion, once: an id already in the list, the last entry included, is not
added again (0x7BED9F jumps over the AddTail)."""
import gfx_model as gm

STUBS = dict(gm.LOCK_STUBS, AddTail=(0x7FBE4E, '?AddTail@?$CList@PAXPAX@@QAEPAU__POSITION@@PAX@Z', 'thiscall', 1))
CASE = gm.case(0x7BED50, '?AddDisposableTexture@CVidMode@@QAEXH@Z', 'CVidMode::AddDisposableTexture', 'void', STUBS)
SETS = {f'{len(ids)}-{n}': dict(ids=ids, id=n) for ids in ((), (5,), (5, 9), (5, 9, 7)) for n in (5, 7, 9, 11)}


def build(side, inp, pe, addrs, ctx):
    g = gm.Gfx(side, pe, addrs, ctx, is3d=1, stubs=STUBS)
    head = gm.MODE + g.off('CVidMode', 'm_lDisposableTextureIds')
    nodes = [g.blob(b'', 12) for _ in inp['ids']]
    g.on('AddTail', lambda this, v: (1, [this == head, v]))
    m = g.start([inp['id']], this=gm.MODE)
    for i, (n, v) in enumerate(zip(nodes, inp['ids'])):
        g.write(n, '3I', nodes[i + 1] if i + 1 < len(nodes) else 0, nodes[i - 1] if i else 0, v)
    g.write(head + 4, '3I', nodes[0] if nodes else 0, nodes[-1] if nodes else 0, len(nodes))
    return m
