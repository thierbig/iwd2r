"""CDamageReduction and its list: entries built by their own constructor and
AddDamageType on each side (sequence.py), then every question asked of them.

An entry is (amount, enchantment, types[, pool]); `pool` is what an absorbing
effect has left.  The two effect lists an empty pool is taken out of are
stand-ins that record which list and which effect.

A spent entry (`spent` names it) is left out of the last look: ours clears it
when its pool runs out and skips the second list if the first had the effect
(DEVIATION in CDamageReduction::Apply), so those sets have the effect in the
second list, where both sides look at both.
"""
import sequence

GENERIC = (0, 0x100000, 0x1000000, 0x2000000, 0x4000000, 0x8000000)
D = 'CDamageReduction'
FN = sequence.functions(
    ctor=(0x447B60, '??0CDamageReduction@@QAE@HH@Z'),
    Apply=(0x447C20, '?Apply@CDamageReduction@@QAEHH@Z'),
    IsGeneric=(0x447CD0, '?IsGeneric@CDamageReduction@@QAEEXZ'),
    GetEffectiveAmount=(0x447E30, '?GetEffectiveAmount@CDamageReduction@@QAEHXZ'),
    AddDamageType=(0x447E50, '?AddDamageType@CDamageReduction@@QAEXH@Z'),
    SetSource=(0x447F10, '?SetSource@CDamageReduction@@QAEXPAHPAVCGameSprite@@PAVCGameEffect@@@Z'),
    GetBestGeneric=(0x448130, '?GetBestGeneric@CDamageReductionList@@QAEPAVCDamageReduction@@H@Z'),
    GetBest=(0x4481A0, '?GetBest@CDamageReductionList@@QAEPAVCDamageReduction@@HI@Z'),
    ListApply=(0x448250, '?Apply@CDamageReductionList@@QAEHHHI@Z'),
    unlink=(0x4C0830, '?sub_4C0830@CGameEffectList@@QAEHPAVCGameEffect@@@Z'),
)


def case(exe, name):
    sym = next(v[1] for k, v in FN.items() if k.endswith('_ours') and FN[k[:-5] + '_orig'] == exe)
    return {'name': name, 'short': name.split('::')[-1], 'exe': exe, 'ours': ('map', sym), 'convention': 'thiscall',
            'this_class': None, 'this_size': 16, 'members': (), 'field_mapped': False, 'returns': 'void', 'extra': FN}


def build(side, inp, pe, addrs, ctx):
    q = sequence.Seq(side, pe, addrs, ctx)
    entries = inp.get('entries', ())
    size = q.size(0x24, D)
    objs = q.block(size * (len(entries) + 1))
    pools = q.block(4 * (len(entries) + 1))
    sprite = q.block(0x8000)
    lists = {sprite + q.at(0x54FA, 'CGameSprite', 'm_equipedEffectList'): 'equiped',
             sprite + q.at(0x5526, 'CGameSprite', 'm_timedEffectList'): 'timed'}
    if side == 'ours' and q.at(0, 'CGameSprite', 'm_equipedEffectList') > q.at(0, 'CGameSprite', 'm_timedEffectList'):
        raise RuntimeError('the two lists changed places')
    q.m.add_stub({'name': 'list', 'kind': 'code', 'addr': addrs['unlink_' + side], 'conv': 'thiscall', 'nargs': 1, 'pop': 4,
                  'action': lambda _m, a: (lists.get(a[0]) == inp.get('in', 'timed'), [lists.get(a[0], hex(a[0])), a[1]])})
    where = {objs + i * size: i for i in range(len(entries))}
    where[0] = None
    for i, e in enumerate(entries):
        obj = objs + i * size
        q.call('ctor', obj, e[0], e[1])
        for t in e[2]:
            q.call('AddDamageType', obj, t)
        if len(e) > 3:
            q.poke(pools + 4 * i, e[3])
            q.call('SetSource', obj, pools + 4 * i, sprite, 0x700 + i)
    vec = q.block(16)
    q.vector(vec, objs, len(entries), size)
    for fn, *args in inp['ask']:
        if fn in ('Apply', 'IsGeneric', 'GetEffectiveAmount'):
            i, *rest = args
            q.call(fn, objs + i * size, *rest, ret=(lambda v: v & 0xFF) if fn == 'IsGeneric' else _signed)
        else:
            q.call(fn, vec, *args, ret=_signed if fn == 'ListApply' else lambda v: where.get(v, hex(v)))
    for i, e in enumerate(entries):
        obj = objs + i * size
        if i == inp.get('spent'):
            q.see(f'pool {i}', lambda i=i: q.i32(pools + 4 * i))
            continue
        q.see(f'entry {i}', lambda obj=obj, i=i: [
            q.i32(obj + q.at(0, D, 'm_nAmount')), q.i32(obj + q.at(4, D, 'm_nEnchantment')),
            q.tree(obj + q.at(8, D, 'm_damageTypes')), q.u32(obj + q.at(0x18, D, 'm_pPool')) == pools + 4 * i,
            q.u32(obj + q.at(0x1C, D, 'm_sourceCreaturePtr')) == sprite, q.u32(obj + q.at(0x20, D, 'm_sourceEffectPtr')),
            q.i32(pools + 4 * i)])
    return q.done()


def _signed(v):
    return v - (1 << 32) if v & 0x80000000 else v
