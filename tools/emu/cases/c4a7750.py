"""0x4A7750 CGameEffectDamage::sub_4A7750(this, CGameSprite*).

A blow wakes a sleeping creature and ends a stun that ends on damage.  For the
icons of sleep and stun the original visits the timed list before the equipped
one (the lists are independent), so the removals are compared in sorted order.

Surroundings and callee records: effect_table.py.
"""
import effect_table as t

CASE = t.case(0x4A7750, 'CGameEffectDamage', name='sub_4A7750', sig='QAEXPAVCGameSprite@@@Z', returns='void')


def tune(m, inp, addrs):
    """Collect the removals and compare them sorted at the end."""
    seen = []
    for spec in m.stubs.values():
        if spec['name'] == 'ListRemoveAllOfType':
            act = spec['action']
            spec['action'] = lambda mc, raw, act=act: (act(mc, raw)[0], seen.append(act(mc, raw)[1]))
            spec['inline_ok'] = True
    m.at_end.append(lambda: ['removals', sorted(map(str, seen))])


build = t.builder(CASE, tune)

SETS = {
    f'base{b:x}-now{d:x}-states{s:x}': {'eff': {}, 'spr': {('base', 0x18, 4): b, ('derived', 0, 4): d,
                                                          **{('derived', 0xEC + 4 * i, 4): s for i in range(8)}}}
    for b in (0, 1, 0x800, 0x801, 0xFFFFF7FF) for d in (0, 1, 8, 9, 0x29, 0xFFFFFFFF) for s in (0, 0xFFFFFFFF)
}
