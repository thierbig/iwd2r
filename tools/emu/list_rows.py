"""Lists of pointers and small arrays, built by hand on each side (MFC's list
is the same in both) and read back by content (sequence.py): the copies a
sprite's derived stats make of their lists, the spell lists' constructors, and
the two walks over an effect list that take effects out while walking.

A list holds nodes {next, previous, data}.  An effect is a made-up object:
its virtual functions record which effect was asked, in which order.
"""
import sequence

FN = sequence.functions(
    Clear=(0x4E7050, '?ClearValue8Array@@YAXPAUCDerivedStatsValue8@@@Z'),
    CopyArray=(0x4E7070, '?CopyValue8Array@@YAXPAUCDerivedStatsValue8@@PBU1@@Z'),
    CopyRes=(0x4E7680, '?CopyResRefList@@YAXAAVCPtrList@@ABV1@@Z'),
    CopyValue=(0x4E7720, '?CopyValue8List@@YAXAAVCPtrList@@ABV1@@Z'),
    SpellList=(0x443350, '??0CGameSpriteSpellList@@QAE@XZ'),
    Grouped=(0x443320, '??0CGameSpriteGroupedSpellList@@QAE@XZ'),
    RemoveAll=(0x4C0990, '?RemoveAllEffectsIgnoreMoreThenPermanent@CGameEffectList@@QAEXPAU__POSITION@@HHEE@Z'),
    HandleList=(0x4C0FA0, '?HandleList@CGameEffectList@@QAEHPAVCGameSprite@@@Z'),
)
FREE = ('Clear', 'CopyArray', 'CopyRes', 'CopyValue')      # members in the exe, free functions in ours
L, E = 'CGameEffectList', 'CGameEffect'


def case(exe, name):
    sym = next(v[1] for k, v in FN.items() if k.endswith('_ours') and FN[k[:-5] + '_orig'] == exe)
    return {'name': name, 'short': name.split('::')[-1], 'exe': exe, 'ours': ('map', sym), 'convention': 'thiscall',
            'this_class': None, 'this_size': 16, 'members': (), 'field_mapped': False, 'returns': 'void', 'extra': FN}


def run(q, fn, this, *args):
    if fn in FREE and q.side == 'ours':
        q.call(fn, 0, this, *args, conv='cdecl')
    else:
        q.call(fn, this, *args)


def fill_list(q, at, items):
    """The list at `at` holds `items`; its nodes' addresses."""
    nodes = [q.block(12) for _i in items]
    for i, (n, item) in enumerate(zip(nodes, items)):
        q.poke(n, nodes[i + 1] if i + 1 < len(nodes) else 0, nodes[i - 1] if i else 0, item)
    q.poke(at + 4, nodes[0] if nodes else 0, nodes[-1] if nodes else 0, len(nodes), 0, 0, 10)
    return nodes


def read_list(q, at):
    """[data], checked forward, backward and against the count."""
    out, n, last = [], q.u32(at + 4), 0
    while n:
        assert q.u32(n + 4) == last, 'the list is broken'
        out.append(q.u32(n + 8))
        last, n = n, q.u32(n)
    assert q.u32(at + 8) == last and q.u32(at + 0xC) == len(out), 'the list is broken'
    return out


def build_copy(side, inp, pe, addrs, ctx):
    q = sequence.Seq(side, pe, addrs, ctx)
    fn = inp['fn']
    dst, src = q.block(0x60), q.block(0x60)
    if fn in ('Clear', 'CopyArray'):
        q.poke(dst, *[0xCDCDCDCD] * 20)
        q.poke(src, *range(0x101, 0x115))
        run(q, fn, dst, *(() if fn == 'Clear' else (src,)))
        q.see('array', lambda: [q.u32(dst + 4 * i) for i in range(22)])
        return q.done()

    def values(items):
        out = []
        for v in items:
            at = q.block(8)
            q.m.uc.mem_write(at, v.encode('latin-1').ljust(8, b'\0'))
            out.append(at)
        return out
    before, given = values(inp.get('has', ())), values(inp.get('items', ()))
    fill_list(q, dst, before)
    fill_list(q, src, given)
    run(q, fn, dst, src)

    def look():
        now = read_list(q, dst)
        return {'values': [bytes(q.m.uc.mem_read(a, 8)).decode('latin-1') for a in now], 'kept': now[:len(before)] == before,
                'own': not set(now) & set(given), 'source': read_list(q, src) == given}
    q.see('lists', look)
    return q.done()


COPY = {
    'empty': {},
    'one': {'items': ('SPWI211',)},
    'three': {'items': ('A', 'SPPR9999', '')},
    'after-its-own': {'has': ('OLD',), 'items': ('NEW1', 'NEW2')},
    'more-than-a-block': {'items': tuple(f'R{i}' for i in range(23))},
}


def copies(fn):
    return {n: dict(v, fn=fn) for n, v in COPY.items()}


def build_spells(side, inp, pe, addrs, ctx):
    q = sequence.Seq(side, pe, addrs, ctx)
    count = inp['lists']
    obj = q.block(0x200)
    q.m.uc.mem_write(obj, b'\xCD' * 0x200)
    q.call('Grouped' if count == 9 else 'SpellList', obj)

    def look():
        out = []
        for i in range(count):
            at = obj + 0x1C * i
            first = at + q.at(4, 'CGameSpriteSpellList', 'm_List')
            out.append([q.u32(first + 4 * k) for k in range(3)] + [q.u32(at + o) for o in (0x10, 0x14, 0x18)])
        return out, hex(q.u32(obj + 0x1C * count))
    q.see('lists', look)
    return q.done()


def effects(q, count, slots):
    """`count` made-up effects and {address: number}."""
    objs = [q.block(0x200) for _i in range(count)]
    number = {o: i for i, o in enumerate(objs)}
    for o in objs:
        q.vtable(o, slots(number))
    return objs, number


def build_remove(side, inp, pe, addrs, ctx):
    q = sequence.Seq(side, pe, addrs, ctx)
    objs, number = effects(q, len(inp['effects']), lambda number: {0: ('delete', 'thiscall', 1, lambda a: (0, [number[a[0]], a[1]]))})
    for o, (level, flags) in zip(objs, inp['effects']):
        q.m.uc.mem_write(o + q.at(0xC4, E, 'm_casterLevel'), bytes([level]))
        q.poke(o + q.at(0x58, E, 'm_flags'), flags)
    at = q.block(0x40)
    nodes = fill_list(q, at, objs)
    q.poke(at + q.at(0x1C, L, 'm_posNext'), 0x1234)
    keep = nodes[inp['keep']] if 'keep' in inp else 0
    q.call('RemoveAll', at, keep, inp.get('dispellable', 0), inp.get('levels', 0), 0xCDCDCD00 | inp.get('roll', 0),
           0xCDCDCD00 | inp.get('dispel', 0))
    q.see('left', lambda: [number[o] for o in read_list(q, at)])
    q.see('next', lambda: q.u32(at + q.at(0x1C, L, 'm_posNext')))
    return q.done()


def build_handle(side, inp, pe, addrs, ctx):
    q = sequence.Seq(side, pe, addrs, ctx)
    does = inp['effects']                      # (answer, done, pass again, what it does to the walk)
    at = q.block(0x40)
    nxt, cur, again = (at + q.at(o, L, m) for o, m in ((0x1C, 'm_posNext'), (0x20, 'm_posCurrent'), (0x28, 'm_retry')))
    nodes = []

    def resolve(number, a):
        i = number[a[0]]
        ans, done, repass, act = does[i]
        q.poke(a[0] + q.at(0x110, E, 'm_done'), done)
        q.poke(a[0] + q.at(0x114, E, 'm_forceRepass'), repass)
        seen = [i, a[1], nodes.index(q.u32(cur)), q.u32(nxt) and nodes.index(q.u32(nxt))]
        if act == 'gone':                      # it took itself out of the list
            q.poke(cur, 0)
        elif act == 'stop':
            q.poke(nxt, 0)
        return ans, seen
    objs, number = effects(q, len(does), lambda number: {
        0: ('delete', 'thiscall', 1, lambda a: (0, [number[a[0]], a[1]])),
        0xC: ('ResolveEffect', 'thiscall', 1, lambda a: resolve(number, a))})
    nodes += fill_list(q, at, objs)
    q.poke(nxt, 0x1234)
    q.poke(cur, 0x1234)
    q.poke(again, 0x1234)
    q.call('HandleList', at, 0x5000, ret=bool)      # its callers ask yes or no
    q.see('left', lambda: [number[o] for o in read_list(q, at)])
    q.see('walk', lambda: [q.u32(nxt), q.u32(cur), q.u32(again)])
    return q.done()
