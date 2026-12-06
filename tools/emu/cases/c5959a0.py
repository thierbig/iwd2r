"""0x5959A0 CInfButtonArray::sub_5959A0(nButton) [static, cdecl] — disabled-button probe.

Called from UpdateButtons (0x58E549).  Vanilla: jump/byte tables at
0x595B7C/0x595C00 map nButton to a disabled-button index esi (types
2->12, 3->2, 0xB->0, 0xC->1, 0x46-0x4E->3-11, 0x5A-0x62->0x1F-0x27,
0x6E-0x76->0xD-0x15, other in-table entries hit mov esi,N arms;
nButton > 0x77 unsigned -> `ja` -> return TRUE).  Then
`[g_pBaldurChitin (0x8CF6DC) + 0x1C54]` is the active CInfGame; the
group-count gate reads [game+0x3896] (inlined CAIGroup::GetCount,
dword at group_exe+0x12 where group_exe = game+0x3884); zero count ->
TRUE with no share taken.  Otherwise CAIGroup::GetGroupLeader
(0x4060C0: count [g+0x12], list head [g+0xA], leader [node+8]) and a
CGameObjectArray::GetShare (0x599A50) loop on game+0x372C with the
THREAD_ASYNCH byte [0x851873] and INFINITE, retrying while the return
is SHARED [0x851870] or DENIED [0x851871]; non-SUCCESS [0x85186C]
-> TRUE without releasing.  On SUCCESS the sprite's stats base is
picked by [sprite+0x72A4] (nonzero -> m_derivedStats +0x920, else
m_tempStats +0x1778) and esi = [stats + idx*4 + 0xDAC]
(m_disabledButtons); ReleaseShare (0x599E70) then returns esi == 0.

Our port (src/CInfButtonArray.cpp sub_5959A0) is the same shape but
calls the helpers out of line: GetObjectGame ([chitin+0x17EC]),
GetGroup (+0x3808), GetCount (byte [group+0x14]), GetGroupLeader
(0x46D510: count [g+0x14], head [g+0xC], leader [node+8]),
GetObjectArray (+0x3690), GetActiveStats ([+0x6610] ? +0x954 : +0x152C)
and reads [+0xB2C + idx*4].  Everything except GetShare/ReleaseShare
runs REAL on both sides (leaf reads only), so this differentially
checks all five helper offsets; only the two share calls are stubbed —
they mutate the live game object array internals (c512830 precedent).
Stub `this` pointers are masked (index 0): the same fixture fields sit
at per-side drift offsets (exe group 0x3884 / ours 0x3808, exe array
0x372C / ours 0x3690).  The disabled-button dword is seeded with the
SAME value at all four stats sites (exe derived/temp, ours
derived/temp) — both sides must read the same number, and a side with
a wrong struct offset would read unseeded zero instead.
"""

import struct
from pathlib import Path

EXE_OFF = {'game_in_chitin': 0x1C54, 'group': 0x3884, 'grp_count': 0x12,
           'grp_head': 0xA, 'array': 0x372C, 'flag': 0x72A4,
           'derived': 0x920, 'temp': 0x1778, 'dis_base': 0xDAC,
           'gchitin': 0x8CF6DC}

CASE = {
    'name': 'CInfButtonArray::sub_5959A0',
    'short': 'InfBtn::disabled-idx',
    'exe': 0x5959A0,
    'ours': 'CInfButtonArray::sub_5959A0',
    'convention': 'cdecl',
    'this_class': None,
    'this_size': 0x10,
    'members': (),
    'field_mapped': False,
    'extra': {'gchitin_orig': 0x8CF6DC,
              'gchitin_ours': ('map', '?g_pBaldurChitin@@3PAVCBaldurChitin@@A'),
              'gs_orig': 0x599A50,
              'gs_ours': ('map', '?GetShare@CGameObjectArray@@QAEEHEPAPAVCGameObject@@I@Z'),
              'rs_orig': 0x599E70,
              'rs_ours': ('map', '?ReleaseShare@CGameObjectArray@@QAEEHEI@Z')},
    'returns': 'u32',
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO
    # Per-image seams: the exe side is frozen (listing literals); ours
    # resolves live from the build PDB and the map (task-94c, c594170 /
    # c405f60 precedent) so a main layout move can not rot the fixture.
    # 'array' is unused (GetShare's `this` is masked) and gone from the
    # resolved dict.
    if side == 'orig':
        off = EXE_OFF
        gchitin = addrs['gchitin_orig']
    else:
        import layout
        pdb = Path(pe.path).with_suffix('.pdb')
        grp = layout.our_offsets(pdb, 'CAIGroup')['m_memberList'][0]
        spr = layout.our_offsets(pdb, 'CGameSprite')
        off = {'game_in_chitin': (layout.our_offsets(pdb, 'CBaldurChitin')
                                  ['m_pObjectGame'][0]),
               'group': layout.our_offsets(pdb, 'CInfGame')['m_group'][0],
               # CList seam: m_pNodeHead +4, m_nCount +0xC (c405f60)
               'grp_head': grp + 4, 'grp_count': grp + 0xC,
               'flag': spr['m_bAllowEffectListCall'][0],
               'derived': spr['m_derivedStats'][0],
               'temp': spr['m_tempStats'][0],
               'dis_base': (layout.our_offsets(pdb, 'CDerivedStats')
                            ['m_disabledButtons'][0])}
        gchitin = addrs['gchitin_ours']
    dummy = blk_alloc(0x10)
    nbtn = blk_alloc(4)
    chitin = blk_alloc(0x1C58)
    game = blk_alloc(0x38A0)
    node = blk_alloc(0x10)
    pobj = blk_alloc(0x2600)
    group = game + off['group']
    m = Machine(side, pe, addrs[side], 'cdecl', dummy, 0x10,
                [('nButton', nbtn, 4, 'val')])
    m.set_arg('nButton', 0, struct.pack('<i', inp['nButton']))

    # global g_pBaldurChitin -> chitin; chitin -> active game
    m.uc.mem_write(gchitin, struct.pack('<I', chitin))
    m.uc.mem_write(chitin + off['game_in_chitin'], struct.pack('<I', game))
    # group count: exe inline gate [game+0x3896] == group_exe+0x12; ours
    # GetCount byte / GetGroupLeader dword at group_ours+0x14 — one seed
    # per side covers both uses.
    cnt_off = group + off['grp_count']
    m.uc.mem_write(cnt_off, struct.pack('<i', inp['count']))
    # GetGroupLeader list: head pointer -> node, leader id at node+8
    head_off = group + off['grp_head']
    m.uc.mem_write(head_off, struct.pack('<I', node))
    m.uc.mem_write(node + 8, struct.pack('<i', inp.get('leader', 0x1234)))
    # sprite fixture: allowEffectListCall flag + disabled-button dword,
    # seeded at ALL FOUR stats sites with the same value (see docstring).
    flag = inp.get('flag', 1)
    dis = inp.get('disabled', 0)
    idx = inp.get('disabled_idx', 0)
    m.uc.mem_write(pobj + off['flag'], struct.pack('<i', flag))
    for base in (off['derived'], off['temp']):
        m.uc.mem_write(pobj + base + off['dis_base'] + idx * 4,
                       struct.pack('<i', dis))

    # NB: 'writes' slots index the STACK args only (0-based, this
    # excluded) and an EMPTY 'rets' list exhausts to 0 (SUCCESS!), so
    # the miss path must omit 'rets' entirely and rely on 'default'.
    hit = {'writes': [(2, [pobj])], 'ret': 0}
    gs = {'name': 'CGameObjectArray::GetShare', 'kind': 'code',
          'addr': addrs['gs_' + side], 'conv': 'thiscall',
          'nargs': 4, 'pop': 16,
          # mask this (array sub-object at drifted offsets 0x372C vs
          # 0x3690) and the flag arg at BYTE width: the exe zero-extends
          # the THREAD_ASYNCH byte (xor edx,edx; mov dl,[0x851873] at
          # 0x595aea), ours ORs it into the low byte of the array
          # pointer the compiler kept in eax (mov cl,[0xC548EF] at
          # 0x62ac57) — upper bytes are dead traffic; GetShare's flag
          # parameter is a BYTE, and the consumed low byte is identical.
          'arg_masks': [0, None, 0xFF, None, None],
          'default': hit if inp.get('gs') != 'miss' else {'ret': 2}}
    if inp.get('gs') == 'retry':
        # SHARED, DENIED (loop twice); the third call exhausts the
        # scripted sequence and falls through to the default hit.
        gs['rets'] = [4, 5]
    m.add_stub(gs)
    m.add_stub({'name': 'CGameObjectArray::ReleaseShare', 'kind': 'code',
                'addr': addrs['rs_' + side], 'conv': 'thiscall',
                'nargs': 3, 'pop': 12,
                'arg_masks': [0, None, None, None],
                'default': {'ret': 0}})
    return m


SETS = {
    # --- jump-table families (derived-stats path, nonzero -> FALSE) ---
    # type 2 -> idx 12
    'set2': dict(nButton=2, count=1, flag=1, disabled_idx=12, disabled=7),
    # type 3 -> idx 2, temp-stats path (flag 0), zero -> TRUE
    'set3': dict(nButton=3, count=1, flag=0, disabled_idx=2, disabled=0),
    # type 0xB -> idx 0
    'set11': dict(nButton=0xB, count=1, flag=1, disabled_idx=0, disabled=5),
    # type 0xC -> idx 1
    'set12': dict(nButton=0xC, count=1, flag=1, disabled_idx=1, disabled=0),
    # 0x46..0x4E -> 3..11 endpoints
    'set70': dict(nButton=0x46, count=1, flag=1, disabled_idx=3, disabled=9),
    'set78': dict(nButton=0x4E, count=1, flag=0, disabled_idx=11, disabled=0),
    # 0x5A..0x62 -> 0x1F..0x27 endpoints
    'set90': dict(nButton=0x5A, count=1, flag=1, disabled_idx=0x1F, disabled=1),
    'set98': dict(nButton=0x62, count=1, flag=0, disabled_idx=0x27, disabled=0),
    # 0x6E..0x76 -> 0xD..0x15 endpoints
    'set110': dict(nButton=0x6E, count=1, flag=1, disabled_idx=0xD, disabled=3),
    'set118': dict(nButton=0x76, count=1, flag=0, disabled_idx=0x15, disabled=0),
    # type 0 -> idx 0xB
    'set0': dict(nButton=0, count=1, flag=1, disabled_idx=0xB, disabled=2),
    # largest in-table type: still maps through the byte table
    'set119': dict(nButton=0x77, count=1, flag=1, disabled_idx=0, disabled=1),
    # --- bounds / gates ---
    # 0x78 trips the unsigned `ja` -> TRUE before any call
    'set120-ja': dict(nButton=0x78, count=1, flag=1),
    # negative nButton is huge unsigned -> same `ja` arm
    'set-neg': dict(nButton=-1, count=1, flag=1),
    # zero group count: gate fails -> TRUE, no share taken
    'set-count0': dict(nButton=2, count=0, flag=1),
    # GetShare returns non-SUCCESS/SHARED/DENIED -> TRUE, no ReleaseShare
    'set-miss': dict(nButton=2, count=1, flag=1, gs='miss'),
    # SHARED then DENIED then SUCCESS: two retries, disabled 0 -> TRUE
    'set-retry': dict(nButton=2, count=1, flag=1, gs='retry',
                      disabled_idx=12, disabled=0),
    # negative disabled dword is still nonzero -> FALSE
    'set-dis-neg': dict(nButton=2, count=1, flag=1, disabled_idx=12,
                        disabled=-0x80000000),
}
