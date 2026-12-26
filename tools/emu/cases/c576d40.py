# Emulation differential: exe 0x576D40 CalculateTurnUndeadFinalSourceRoll_Type1
# vs ours ?CalculateTurnUndeadFinalSourceRoll@@YAHPAVCGameSprite@@@Z
# (static INT, CProjectileArea.cpp; ours' IcewindCGameEffects.cpp carries the
# identical copy and parse_map's first-wins picks the CProjectileArea.obj one --
# same static text either way).
#
# Semantics asserted (exe decompile):
#   mod  = CRuleTables::GetAbilityScoreModifier(sprite->CHR (short @+0x97E))
#   roll = CUtil::UtilRandInt(20, sprite->Luck (short @+0x95C))
#   total= mod + 1 + roll;  lvl = CGameSprite::GetTurnUndeadLevel()
#   d = total - 10;  return (d >= 0 ? d/3 : (d+1)/3 - 1) + lvl
# i.e. floor division on the negative branch. Both compilers use idirr/trunc
# idiv; the negative branch compensates with (d+1)/3-1, which is exact floor
# for every negative d INCLUDING the -1 edge (0/3-1 = -1 = floor(-1/3)).
# Sets drive the branch boundary (d = +1/0/-1), trunc-vs-floor divergence and
# shorts' extremes; stubs script mod/roll/lvl per set so both sides walk the
# same division cases.
#
# Callee conventions pinned by disassembly of vanilla iwd2.exe:
#   exe 0x542510 GetAbilityScoreModifier: mov eax,[esp+4]; fild/compare chain;
#     ret 4 (callee pops the one stack arg). The exe CALLER (0x576D40+0x19)
#     loads ecx=[g_pBaldurChitin]->+0x1C54->[game] then calls -- ecx holds the
#     game pointer but the callee never reads it (no this). The listing's
#     GetRuleTables() call is speculative dead code before 0x576D40's first
#     call. Mask `this` on BOTH sides; compare only the score arg + ret.
#   exe 0x780C80 UtilRandInt: reads [esp+4],[esp+8]; bare ret -- cdecl, caller
#     cleans (`add esp,8`). Ours is a static member (SAH...) = cdecl too.
#   exe 0x71B8D0 GetTurnUndeadLevel: lea esi,[ecx+0x920]... bare ret --
#     thiscall, no stack args; derived-stats base is +0x920 (pinned by
#     static_assert in ours' CGameSprite.h).
#
# The chitin seam is planted on both sides even though the exe discards the
# value it loads: exe must map [0x8CF6DC]->[+0x1C54]; ours must map
# g_pBaldurChitin->GetObjectGame() for GetRuleTables(). Unmapped fetch would
# abort the case, so equal planted geometry both sides is asserted by EQUAL.

import struct
from pathlib import Path

CASE = {
    'name': 'CalculateTurnUndeadFinalSourceRoll_Type1',
    'short': 'CalculateTurnUndeadFinalSourceRoll',
    'doc': __doc__,
    'exe': 0x576D40,
    'ours': ('map', '?CalculateTurnUndeadFinalSourceRoll@@YAHPAVCGameSprite@@@Z'),
    'convention': 'cdecl',
    'this_class': None,
    'this_size': 0,
    'members': (),
    'field_mapped': False,
    'returns': 'u32',
    'extra': {
        'gasm_orig': 0x542510,
        'gasm_ours': ('map', '?GetAbilityScoreModifier@CRuleTables@@QBEHH@Z'),
        'rand_orig': 0x780C80,
        'rand_ours': ('map', '?UtilRandInt@CUtil@@SAHHH@Z'),
        'level_orig': 0x71B8D0,
        'level_ours': ('map', '?GetTurnUndeadLevel@CGameSprite@@QAEFXZ'),
        'chitin_orig': 0x8CF6DC,
        'chitin_ours': ('map', '?g_pBaldurChitin@@3PAVCBaldurChitin@@A'),
    },
}

# exe-side frozen offsets (vanilla iwd2.exe geometry; ours are read LIVE from
# the build PDB in build()).
EXE_OFF = {
    'game_in_chitin': 0x1C54,
    'dstats': 0x920,
    'chr': 0x5E,
    'luck': 0x3C,
}


def _plan(inp):
    return inp


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc

    BLK_PTR[0] = BLK_LO

    if side == 'ours':
        import layout
        pdb = Path(pe.path).with_suffix('.pdb')
        off = {
            'game_in_chitin':
                layout.our_offsets(pdb, 'CBaldurChitin')['m_pObjectGame'][0],
            'dstats': layout.our_offsets(pdb, 'CGameSprite')['m_derivedStats'][0],
            'chr': layout.our_offsets(pdb, 'CDerivedStats')['m_nCHR'][0],
            'luck': layout.our_offsets(pdb, 'CDerivedStats')['m_nLuck'][0],
        }
    else:
        off = EXE_OFF

    # Sprite shell (0xA20 covers exe po+0xA10-style derived stats; only the
    # two read shorts are planted -- 'ref' compares the whole span at end,
    # identical bytes both sides since nothing writes it).
    po = blk_alloc(0xA20)
    game = blk_alloc(0x3740)

    m = Machine(side, pe, addrs[side], 'cdecl', 0, 0,
                [('sprite', po, 0xA20, 'ref')])

    # chitin seam: [chitin] -> game; [game + game_in_chitin] -> game
    m.uc.mem_write(addrs['chitin_' + side], struct.pack('<I', game))
    m.uc.mem_write(game + off['game_in_chitin'], struct.pack('<I', game))

    # the two read shorts, at per-side live/exe offsets (& 0xFFFF so the
    # negative-edge sets pack the same 16-bit pattern both sides)
    m.uc.mem_write(po + off['dstats'] + off['chr'],
                   struct.pack('<H', inp['chr'] & 0xFFFF))
    m.uc.mem_write(po + off['dstats'] + off['luck'],
                   struct.pack('<H', inp['luck'] & 0xFFFF))

    m.add_stub({
        'name': 'CRuleTables::GetAbilityScoreModifier',
        'kind': 'code', 'addr': addrs['gasm_' + side],
        'conv': 'thiscall', 'nargs': 1, 'pop': 4,
        # exe callee never reads ecx (garbage game ptr); ours' this is the
        # embedded rule-tables sub-object -- different by construction, mask it.
        'arg_masks': [0, None],
        'rets': [inp['mod']],
        'default': {'ret': 0},
    })
    m.add_stub({
        'name': 'CUtil::UtilRandInt',
        'kind': 'code', 'addr': addrs['rand_' + side],
        'conv': 'cdecl', 'nargs': 2, 'pop': 0,
        'rets': [inp['roll']],
        'default': {'ret': 0},
    })
    m.add_stub({
        'name': 'CGameSprite::GetTurnUndeadLevel',
        'kind': 'code', 'addr': addrs['level_' + side],
        'conv': 'thiscall', 'nargs': 0, 'pop': 0,
        # no arg_masks: `this` (po) compares equal for same-geometry blocks.
        'rets': [inp['level']],
        'default': {'ret': 0},
    })
    return m


SETS = {
    'set1-positive-branch':
        dict(chr=4, luck=0, mod=2, roll=10, level=7),
    'set2-negative-trunc':   # total-10 = -14: (-13)/3=-4 trunc, -1 -> -5
        dict(chr=10, luck=-5, mod=-5, roll=0, level=0),
    'set3-zero-edge':        # total-10 = 0: 0/3 + lvl
        dict(chr=18, luck=3, mod=5, roll=4, level=3),
    'set4-negative-one-edge':  # total-10 = -1: floor(-1/3) = -1
        dict(chr=14, luck=0, mod=5, roll=3, level=2),
    'set5-negative-branch':  # total-10 = -7: (-6)/3=-2, -1 -> -3+lvl
        dict(chr=8, luck=-5, mod=0, roll=2, level=1),
    'set6-extremes':         # total-10 = -32309, big-magnitude floor
        dict(chr=255, luck=-2000, mod=-300, roll=-32000, level=-2),
}
