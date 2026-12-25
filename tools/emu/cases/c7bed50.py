"""CVidMode::AddDisposableTexture(INT) -- exe 0x7BED50.

Under the list's lock (+0x4A), appends the texture id to the list (+0x6A)
unless a node already holds it.  The list is compared by content at the end.
"""
import struct

from vid3d_fixture import LIST_EXTRA, Fixture, draw_case

CASE = draw_case(0x7BED50, 'CVidMode::AddDisposableTexture', '?AddDisposableTexture@CVidMode@@QAEXH@Z',
                 'thiscall', (), extra={k: v for k, v in LIST_EXTRA.items() if k.startswith('addtail')})

SETS = {
    'empty': {'ids': [], 'id': 9},
    'new': {'ids': [3, 5, 8], 'id': 9},
    'first': {'ids': [9, 5, 8], 'id': 9},
    'middle': {'ids': [3, 9, 8], 'id': 9},
    'last': {'ids': [3, 5, 9], 'id': 9},
    'only': {'ids': [9], 'id': 9},
    'zero': {'ids': [3], 'id': 0},
}


def build(side, inp, pe, addrs, ctx):
    f = Fixture(side, pe, addrs, (), 'thiscall', this=0x100, args=[('nTextureId', struct.pack('<i', inp['id']), 'val')])
    base = f.obj + f.o('CVidMode', 'm_lDisposableTextureIds')
    f.list_set(base, inp['ids'])

    def add_tail(_m, a):
        head, tail, count = f.get(a[0] + 4, '<III')
        node = f.list_nodes[-1]
        f.put(node, '<III', 0, tail, a[1])
        if tail:
            f.put(tail, '<I', node)
        f.put(a[0] + 4, '<III', head or node, node, count + 1)
        return node, [f.who(a[0]), a[1]]
    f.m.add_stub({'name': 'AddTail', 'kind': 'code', 'addr': f.cell('addtail'), 'conv': 'thiscall', 'nargs': 1,
                  'pop': 4, 'action': add_tail})
    f.model_locks(list=f.obj + f.o('CVidMode', 'm_disposableTexturesCritSect'))
    f.m.at_end.append(lambda: ['list', f.list_get(base)])
    return f.m
