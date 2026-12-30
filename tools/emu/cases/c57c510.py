"""0x57C510 IcewindCProjectileChainLightning::IcewindCProjectileChainLightning: the
next bolt of a chain, with a copy of the creatures the chain has struck.

Every member is compared, both sets by content; the source set is built by
each side's own insert.  The base constructor and the animation are stand-ins.

Second read (listing 0x57C510-0x57C653 against the source): same.  The order is
the set copy, the vptr, SequenceSet(0), the WORD 16 at +0x1D8, "TRA_09", the
speed doubled as a WORD, the effect call with TRUE, then the two FALSEs.  New
sets: the doubling drops bit 15 (0x8001 -> 2, 0xFFFF -> 0xFFFE, 0x7FFF ->
0xFFFE, 0x4000 -> 0x8000) and the copy of a tree 40 and 40 entries deep, a
rising and a falling chain.  Not reached: 0x57C58E, the first tree of the
program making the shared nil node (the fixture plants it).  Not tested: the
bodies of the base constructor, SequenceSet, 0x586A90 and the CResRef ones.
"""
import sequence

FN = sequence.functions(
    ctor=(0x57C510, '??0IcewindCProjectileChainLightning@@QAE@ABV?$set@HU?$less@H@std@@V?$allocator@H@2@@std@@@Z'),
    base=(0x578110, '??0CProjectileSingleTarget@@QAE@VCResRef@@@Z'),
    SequenceSet=(0x7AE290, '?SequenceSet@CVidCell@@QAEHF@Z'),
    Glow=(0x586A90, '?sub_586A90@IcewindCVisualEffect@@QAEXE@Z'),
    entry=(0x447B60, '??0CDamageReduction@@QAE@HH@Z'),
    insert=(0x447E50, '?AddDamageType@CDamageReduction@@QAEXH@Z'))
C = 'IcewindCProjectileChainLightning'
CASE = {'name': C + '::' + C, 'short': 'ChainLightning', 'exe': 0x57C510, 'ours': ('map', FN['ctor_ours'][1]),
        'convention': 'thiscall', 'this_class': None, 'this_size': 16, 'members': (), 'field_mapped': False,
        'returns': 'void', 'extra': FN}


def build(side, inp, pe, addrs, ctx):
    q = sequence.Seq(side, pe, addrs, ctx, nils=(0x8D13F4, 0x8D48B4), refs=(0x8D13F8, 0x8D48B0))
    obj = q.object(C, leave=((0x2AE, 0x2BE), (0x192, 0x196)))
    cell, entry = q.block(0x100), q.block(0x40)
    q.named.update({obj: 'this', cell: 'm_animation', obj + q.at(0x2A2, C, 'm_visualEffect'): 'm_visualEffect'})

    def base(a):
        q.poke(obj + q.at(0x192, C, 'm_animation'), cell)
        q.m.uc.mem_write(obj + q.at(0x70, C, 'm_speed'), (inp['speed'] & 0xFFFF).to_bytes(2, 'little'))
        return a[0], [q.name(a[0]), q.m.uc.mem_read(q.m.uc.reg_read(sequence.ESP) + 4, 8).decode()]
    q.stub('base', 'thiscall', 2, base)
    q.stub('SequenceSet', 'thiscall', 1, lambda a: (1, [q.name(a[0]), a[1] & 0xFFFF]))
    q.stub('Glow', 'thiscall', 1, lambda a: (0, [q.name(a[0]), a[1] & 0xFF]))
    q.call('entry', entry, 0, 0)                     # a set<LONG> lives in a damage reduction entry too
    for v in inp['struck']:
        q.call('insert', entry, v)
    source = entry + q.at(8, 'CDamageReduction', 'm_damageTypes')
    q.call('ctor', obj, source, ret=q.name)
    q.see('struck', lambda: q.tree(obj + q.at(0x2AE, C, 'm_struckTargets')))
    q.see('source', lambda: q.tree(source))
    return q.done()


SETS = {
    'first bolt': {'struck': (), 'speed': 20},
    'one': {'struck': (0x40012,), 'speed': 0x4001},
    'many': {'struck': (0x30007, 5, 0x7FFF0001, 77, 78, 79, 80, -1, 5, 40, 30, 20), 'speed': -3},
    # the doubling is a WORD shift: bit 15 is dropped, not sign-extended
    'wrap': {'struck': (0x80000001, -2147483648, 0x7FFFFFFF), 'speed': 0x8001},
    'top': {'struck': (3,), 'speed': 0xFFFF},
    # a deep tree, copied round by round: a rising chain and a falling one
    'rising': {'struck': tuple(range(100, 140)), 'speed': 0x7FFF},
    'falling': {'struck': tuple(range(20, -20, -1)), 'speed': 0x4000},
}
