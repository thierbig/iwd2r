"""The four repeating effects on a sprite's persistent list that carry a
resource name and a set of ids (vtables 0x84C484, 0x84C4B4, 0x84C4C4,
0x84C4D4): built by their constructor, given a second name and ids, copied,
and destroyed (sequence.py).

An object is looked at member by member, its strings and its set by content.
Destroying both must give back everything either took (`left`).
"""
import sequence

NILS, REFS = (0x8D13F4, 0x8D48B4), (0x8D13F8, 0x8D48B0)
P = 'CPersistantEffect84C'
FN = sequence.functions(
    ctor4B4=(0x4C1980, f'??0{P}4B4@@QAE@PBDHHHH@Z'), ctor4C4=(0x4C2070, f'??0{P}4C4@@QAE@PBDHHH@Z'),
    ctor4D4=(0x4C2A20, f'??0{P}4D4@@QAE@HHHH@Z'),
    # the exe has no body for this one: Copy inlines it over the 84C4B4 constructor
    ctor484=(0x4C1980, f'??0{P}484@@QAE@HPBDHHHH@Z'),
    Copy4B4=(0x4C1F10, f'?Copy@{P}4B4@@UAEPAVCPersistantEffect@@XZ'),
    Copy4C4=(0x4C2440, f'?Copy@{P}4C4@@UAEPAVCPersistantEffect@@XZ'),
    Copy4D4=(0x4C3000, f'?Copy@{P}4D4@@UAEPAVCPersistantEffect@@XZ'),
    Copy484=(0x4C3570, f'?Copy@{P}484@@UAEPAVCPersistantEffect@@XZ'),
    dtor4B4=(0x4C1B00, f'??1{P}4B4@@UAE@XZ'), dtor4C4=(0x4C2160, f'??1{P}4C4@@UAE@XZ'),
    dtor4D4=(0x4C2BB0, f'??1{P}4D4@@UAE@XZ'), dtor484=(0x4C3180, f'??1{P}484@@UAE@XZ'),
    chitin=(0x8CF6DC, '?g_pBaldurChitin@@3PAVCBaldurChitin@@A'),
    base=(0x8CF6D8, '?g_pChitin@@3PAVCChitin@@A'),
)
BASE = ((4, 'm_done', 4), (8, 'm_deleted', 4), (0xC, 'm_numDamage', 2), (0xE, 'm_persistantType', 2),
        (0x10, 'm_sourceID', 4), (0x14, 'm_counter', 4), (0x18, 'field_18', 4), (0x1C, 'field_1C', 4),
        (0x20, 'field_20', 4), (0x24, 'field_24', 4), (0x28, 'field_28', 1), (0x29, 'field_29', 10))


SIZES = {0x4C1980: 0x180, 0x4C1B00: 0x100, 0x4C1C00: 0x310, 0x4C1F10: 0x160, 0x4C2070: 0xF0,
         0x4C2160: 0x2E0, 0x4C2440: 0x130, 0x4C2A20: 0x190, 0x4C2BB0: 0x450, 0x4C3000: 0x180,
         0x4C3180: 0x3F0, 0x4C3570: 0x180}


def case(exe, name):
    sym = next(v[1] for k, v in FN.items() if k.endswith('_ours') and FN[k[:-5] + '_orig'] == exe and '484@@QAE' not in v[1])
    return {'name': name, 'short': name.split('::')[-1], 'exe': exe, 'ours': ('map', sym), 'convention': 'thiscall',
            'this_class': None, 'this_size': 16, 'members': (), 'field_mapped': False, 'returns': 'void', 'extra': FN,
            'size': SIZES.get(exe, 0x180), 'object': None}


def build(side, inp, pe, addrs, ctx):
    q = sequence.Seq(side, pe, addrs, ctx, NILS, REFS)
    which = inp['class']
    cls = P + which
    chitin, game = q.block(0x4000), q.block(0x8000)
    q.poke(addrs['chitin_' + side], chitin)
    q.poke(chitin + q.at(0x1C54, 'CBaldurChitin', 'm_pObjectGame'), game)
    q.poke(game + q.at(0x1B78, 'CInfGame', 'm_worldTime') + q.at(0, 'CTimerWorld', 'm_gameTime'), inp.get('now', 0))
    room = q.size(0x80, cls)
    obj = q.block(room)
    name = q.block(64)
    q.m.uc.mem_write(name, inp.get('name', '').encode() + b'\0')
    has_set = which != '4C4'
    sets = q.at(0x58, cls if which != '484' else P + '4B4', 'field_58') if has_set else 0
    own = P + '4B4' if which == '484' else cls
    period, start, last = inp.get('times', (7, 0, 0))
    amount = inp.get('amount', 0)

    if which == '4C4':
        q.call('ctor4C4', obj, name, period, start, last)
    elif which == '4D4':
        q.call('ctor4D4', obj, amount, period, start, last)
    elif which == '484' and side == 'ours':
        q.call('ctor484', obj, inp.get('dice', 0), name, amount, period, start, last)
    else:
        q.call('ctor' + which, obj, name, amount, period, start, last)

    def fill():
        if which == '484' and side == 'orig':
            q.poke(obj, 0x84C484)
            q.poke(obj + 0x68, inp.get('dice', 0))
        q.m.uc.mem_write(obj + q.at(0x29, P + '4A4', 'field_29'), inp.get('spell', 'SPWI101').encode().ljust(10, b'\0'))
        q.poke(obj + q.at(0x10, 'CPersistantEffect', 'm_sourceID'), inp.get('source', 0xFFFFFFFF))
        if has_set:
            q.plant_tree(obj + sets, inp.get('ids', ()))
    q.then(fill)

    def shown(at):
        out = {'class': q.u32(at) == q.u32(obj)}
        for off, member, n in BASE:
            home = 'CPersistantEffect' if off < 0x18 else P + '4A4'
            out[member] = bytes(q.m.uc.mem_read(at + q.at(off, home, member), n)).hex()
        out['name'] = q.string(at + q.at(0x34, own, 'field_34'))
        out['second'] = q.string(at + q.at(0x44, own, 'field_44'))
        if has_set:
            out['amount'] = q.i32(at + q.at(0x54, own, 'field_54'))
            out['ids'] = q.tree(at + sets)
        if which == '484':
            out['dice'] = q.i32(at + q.at(0x68, cls, 'field_68'))
        return out
    seen = {}
    q.then(lambda: seen.update(first=shown(obj)))
    cell = q.call('Copy' + which, obj)
    q.then(lambda: seen.update(copy=shown(q.u32(cell)), after=shown(obj), other=q.u32(cell) != obj))
    q.call('dtor' + which, obj)
    q.then(lambda: seen.update(kept=shown(q.u32(cell)), copied=q.u32(cell)))
    # the copy is destroyed where it lies; its own block stays
    q.pointer('dtor' + which, cell)
    q.see('seen', lambda: {k: v for k, v in seen.items() if k != 'copied'})
    q.see('left', lambda: len(q.live - {seen['copied']}))
    return q.done()


SETS = {
    'plain': {'name': 'SPWI211', 'now': 100, 'times': (7, 10, 60)},
    'at-once': {'name': 'A', 'now': 10, 'times': (7, 10, 60), 'ids': (4,)},
    'one-tick': {'name': '', 'now': 11, 'times': (7, 10, 60), 'ids': (9, 4)},
    'long-name': {'name': 'a resource name past fifteen', 'now': 5000, 'times': (105, 42, 9000), 'ids': (-1, 0, 7), 'amount': 3},
    'before-start': {'name': 'SPPR101', 'now': 0, 'times': (105, 42, 1), 'amount': -5, 'dice': 6, 'source': 0x1234},
    'negative-period': {'name': 'x', 'now': 1000, 'times': (-7, 42, -1), 'ids': (1, 2, 3), 'dice': -1, 'spell': ''},
}


def sets(which):
    return {n: dict(v, **{'class': which}) for n, v in SETS.items()}
