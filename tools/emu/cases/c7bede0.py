"""CVidMode::DeleteDisposableTextures() -- exe 0x7BEDE0.

Under the list's lock (+0x4A), takes the texture ids off the head of the list
(+0x6A) one by one and deletes each texture, checking the result every time.
The exe calls CPtrList::RemoveHead, modelled here; ours has it inline.
"""
from vid3d_fixture import LIST_EXTRA, Fixture, draw_case

NAMES = ('glDeleteTextures', 'CheckResults3d')
CASE = draw_case(0x7BEDE0, 'CVidMode::DeleteDisposableTextures', '?DeleteDisposableTextures@CVidMode@@QAEXXZ',
                 'thiscall', NAMES,
                 extra={k: v for k, v in LIST_EXTRA.items() if not k.startswith('addtail')})

SETS = {
    'empty': {'ids': []},
    'one': {'ids': [781]},
    'three': {'ids': [800, 0, 799]},
    'no_engine': {'ids': [5, 6], 'engine': False},
}


def build(side, inp, pe, addrs, ctx):
    f = Fixture(side, pe, addrs, NAMES, 'thiscall', this=0x100, engine=inp.get('engine', True))
    base = f.obj + f.o('CVidMode', 'm_lDisposableTextureIds')
    f.list_set(base, inp['ids'])
    if side == 'orig':
        def remove_head(_m, a):
            head, tail, count = f.get(a[0] + 4, '<III')
            nxt, _prev, value = f.get(head, '<III')
            f.store(a[0] + 4, '<I', nxt)
            f.store(nxt + 4 if nxt else a[0] + 8, '<I', 0)
            f.store(a[0] + 0xC, '<I', count - 1)
            return value, None
        f.m.add_stub({'name': 'RemoveHead', 'kind': 'code', 'addr': f.cell('removehead'), 'conv': 'thiscall',
                      'nargs': 0, 'pop': 0, 'action': remove_head})
    else:
        f.m.add_stub({'name': 'delete', 'kind': 'code', 'addr': f.cell('delete'), 'conv': 'cdecl',
                      'nargs': 2, 'pop': 0, 'action': lambda _m, a: (0, None)})
    f.model_locks(list=f.obj + f.o('CVidMode', 'm_disposableTexturesCritSect'))
    f.m.at_end.append(lambda: ['list', f.list_get(base)])
    return f.m
