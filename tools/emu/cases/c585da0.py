"""0x585DA0 IcewindMisc::sub_585DA0(CGameSprite*) -> BOOLEAN [static].

Stealth-eligibility gate (end 0x585DF8); conjunctive chain, first
failing link exits FALSE via the shared 0x585DF4 tail:
  1. `push 9; call 0x762760` (0x585DA5..A9) GetClassLevel(C_ROGUE);
     `cmp eax,2; jge` (0x585DAE) >= 2 passes the class gate.
  2. else `push 6; call 0x762830` (0x585DB3..B7) HasClassLevel(C_MONK);
     `test eax,eax; je 0x585DF4` (0x585DBC) zero fails.
  3. `test dword [esi+0x920], 0x829` (0x585DC0) -- GetDerivedStats()
     INLINED (m_derivedStats.m_generalState, offset 0); mask 0x829 =
     STATE_DEAD 0x800 | HELPLESS 0x20 | STUNNED 0x8 | SLEEPING 0x1
     (src/CDerivedStats.h:20-31, same constants ours).  Any bit -> FALSE.
  4. `cmp word [esi+0x5348], 5` (0x585DCC) m_nSequence == 5 -> FALSE.
  5. `push 2; call 0x724690` (0x585DD6) then `push 3; call 0x724690`
     (0x585DE3) -- nonzero either -> FALSE.  Same callee address both
     calls, so the stub scripts per-call returns ('rets': [s2, s3]).

Fixture: fake CGameSprite blob (0x5400: spans the 0x920 generalState
and 0x5348 sequence lanes), no vtable (no vcalls in this body).  Exe
literals +0x920 / +0x5348; ours via layout (CGameSprite.m_derivedStats
-- m_generalState is CDerivedStats+0 -- and CGameSprite.m_nSequence).
GetClassLevel / HasClassLevel / sub_724690 stubbed at their real
addresses both sides (exe literal call targets / ours ('map', ...));
sub_724690 returns per-call from 'rets'.  Return BOOLEAN al.
"""

import struct

CASE = {
    'name': 'IcewindMisc::sub_585DA0',
    'short': 'sub_585DA0',
    'exe': 0x585DA0,
    'ours': ('map', '?sub_585DA0@IcewindMisc@@SAEPAVCGameSprite@@@Z'),
    'convention': 'cdecl',
    'this_class': None,
    'this_size': 0x5400,        # fake CGameSprite: spans 0x920 / 0x5348
    'members': (),
    'field_mapped': False,
    'returns': 'u8',
    'vptr_norm': False,
    'extra': {
        'gc_orig': 0x762760,    # CGameSprite::GetClassLevel (thiscall ret 4)
        'gc_ours': ('map', '?GetClassLevel@CGameSprite@@QAEHH@Z'),
        'hc_orig': 0x762830,    # CGameSprite::HasClassLevel (thiscall ret 4)
        'hc_ours': ('map', '?HasClassLevel@CGameSprite@@QAEHH@Z'),
        'sv_orig': 0x724690,    # CGameSprite::sub_724690 (thiscall ret 4)
        'sv_ours': ('map', '?sub_724690@CGameSprite@@QAEHF@Z'),
    },
}

# exe literals: m_derivedStats.m_generalState (0x585DC0, CDerivedStats+0)
# and m_nSequence (0x585DCC).
_EXE_OFFS = {'generalState': 0x920, 'sequence': 0x5348}
ST_SEQ = 5       # the m_nSequence == 5 sentinel


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO
    pack = struct.pack

    spr = blk_alloc(0x5400)     # fake CGameSprite (arg1 + state anchor)
    cells = blk_alloc(4)        # the 1 scalar arg cell

    if side == 'ours':
        import layout
        from pathlib import Path
        pdb = Path(pe.path).with_suffix('.pdb')
        offs = layout.our_offsets(pdb, 'CGameSprite')
        gs_off = offs['m_derivedStats'][0]          # m_generalState @ +0
        seq_off = offs['m_nSequence'][0]
    else:
        gs_off = _EXE_OFFS['generalState']
        seq_off = _EXE_OFFS['sequence']

    m = Machine(side, pe, addrs[side], 'cdecl', spr, 0x5400,
                [('pSprite', cells, 4, 'val')])
    m.uc.mem_write(cells, pack('<I', spr))

    # state lanes: generalState dword + m_nSequence word; rest zero.
    m.uc.mem_write(spr + gs_off, pack('<I', inp['gs']))
    m.uc.mem_write(spr + seq_off, pack('<H', inp['seq']))

    m.add_stub({'name': 'CGameSprite::GetClassLevel', 'kind': 'code',
                'addr': addrs['gc_' + side], 'conv': 'thiscall',
                'nargs': 1, 'pop': 4, 'default': {'ret': inp['rogueLvl']}})
    m.add_stub({'name': 'CGameSprite::HasClassLevel', 'kind': 'code',
                'addr': addrs['hc_' + side], 'conv': 'thiscall',
                'nargs': 1, 'pop': 4, 'default': {'ret': inp['hasMonk']}})
    # same callee twice (args 2 then 3): per-call scripted returns.
    m.add_stub({'name': 'CGameSprite::sub_724690', 'kind': 'code',
                'addr': addrs['sv_' + side], 'conv': 'thiscall',
                'nargs': 1, 'pop': 4, 'rets': [inp['sv2'], inp['sv3']]})
    return m


_BASE = dict(rogueLvl=2, hasMonk=0, gs=0, seq=0, sv2=0, sv3=0)

SETS = {k: dict(_BASE, **v) for k, v in {
    # all gates pass via GetClassLevel >= 2 -> TRUE.
    's1-rogue2':       dict(rogueLvl=2),
    # rogue 1 but HasClassLevel(C_MONK) -> TRUE via arm 2.
    's2-monk':         dict(rogueLvl=1, hasMonk=1),
    # rogue 1, no monk -> FALSE at 0x585DBC.
    's3-noclass':      dict(rogueLvl=1, hasMonk=0),
    # full state mask 0x829 -> FALSE at 0x585DCA.
    's4-state-all':    dict(gs=0x829),
    # single-bit boundaries of the mask -> FALSE.
    's5-state-dead':   dict(gs=0x800),
    's6-state-helpless': dict(gs=0x20),
    's7-state-stunned': dict(gs=0x8),
    's8-state-sleeping': dict(gs=0x1),
    # bit outside the mask -> gate passes -> TRUE.
    's9-state-outside': dict(gs=0x2),
    # m_nSequence == 5 sentinel -> FALSE; 6 passes.
    's10-seq5':        dict(seq=5),
    's11-seq6':        dict(seq=6),
    # sub_724690(2) nonzero -> FALSE at 0x585DE1.
    's12-sv2':         dict(sv2=1),
    # only the second call nonzero -> FALSE at 0x585DEE.
    's13-sv3':         dict(sv3=1),
    # both nonzero -> FALSE at the first call.
    's14-sv2and3':     dict(sv2=1, sv3=1),
}.items()}
