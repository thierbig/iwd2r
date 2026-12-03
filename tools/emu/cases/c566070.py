"""0x566070 IcewindCGameEffectTurnUndead::OnRemove(effect, pSprite) --
unset the TURNED spell state on the sprite.

Evidence + exe disasm: `mov eax,[esp+4]; and dword ptr [eax+0xa14],
0xfffffff7; ret 4` -- one AND clearing bit 3 of the sprite's
CDerivedStats::m_spellStates dword (derived base at sprite+0x920,
bitset byte 0xF4 bit 3; SPLSTATE_TURNED 67, CDerivedStats.h:240).
No calls: the exe inlined CGameSprite::GetDerivedStats.  Ours
(src/IcewindCGameEffects.cpp) goes through the real getter (our
disasm: call ILT 0x41e9bb -> lea eax,[ecx+0x954]), so the case stubs
it with 'inline_ok' -- a one-sided stand-in pinned to the exe's
derived base (sprite+0x920) that the calls compare ignores, isolating
OnRemove's own logic.  Our MSVC bitset codegen also rewrites the
adjacent dword (+0xF8) with its unchanged value; the exe lacks that
store, so the write sequences differ by one no-op write and the
verdict rides on equal final state.  `this` is the effect -- untouched
by both sides.  Sets drive the state dword at 0, all-ones (neighbour
bits preserved), and the bit-alone pattern.
"""

import struct

CASE = {
    'name': 'IcewindCGameEffectTurnUndead::OnRemove',
    'short': 'IcewindCGameEffectTurnUndead::OnRemove',
    'exe': 0x566070,
    'ours': 'IcewindCGameEffectTurnUndead::OnRemove',
    'convention': 'thiscall',
    'this_class': 'IcewindCGameEffectTurnUndead',
    'this_size': 0x1A0,         # CGameEffect max annotation 0x190 (+4); unused here
    'members': (),
    'field_mapped': False,
    'extra': {'getds_ours': ('map', 'CGameSprite::GetDerivedStats')},
    'returns': 'void',
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO
    this = blk_alloc(CASE['this_size'])
    sprite = blk_alloc(0xA20)
    m = Machine(side, pe, addrs[side], 'thiscall', this, CASE['this_size'],
                [('pSprite', sprite, 0xA20, 'ref')])
    if side == 'ours':
        # exe inlines GetDerivedStats (derived base sprite+0x920); give our
        # side the same stand-in and let run_case ignore the one-sided call.
        m.add_stub({'name': 'CGameSprite::GetDerivedStats', 'kind': 'code',
                    'addr': addrs['getds_ours'], 'conv': 'thiscall',
                    'nargs': 0, 'pop': 0,
                    'default': {'ret': sprite + 0x920},
                    'inline_ok': True})
    m.set_arg('pSprite', 0xA14, struct.pack('<I', inp['spellStates']))
    return m


SETS = {
    'set1-zero':       dict(spellStates=0x00000000),
    'set2-all-ones':   dict(spellStates=0xFFFFFFFF),
    'set3-bit-alone':  dict(spellStates=0x00000008),
}
