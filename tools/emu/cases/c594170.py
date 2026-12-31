"""0x594170 CInfButtonArray::sub_594170(nButtonType) — action-bar click dispatch.

Gate: only in customize mode (`[this+0x1982] == 0x72`, state 114) at
0x594181.  Then the active game ([g_pBaldurChitin 0x8CF6DC]+0x1C54),
CAIGroup::GetGroupLeader (0x4060C0, real both sides) on the inlined
group game+0x3884, and a CGameObjectArray::GetDeny (0x599C70) loop on
game+0x372C with the THREAD_ASYNCH byte [0x851873] and INFINITE,
retrying while SHARED [0x851870] (DENIED does NOT retry here — unlike
sub_5959A0 — it falls to the FALSE return at 0x5941ce).  On SUCCESS
[0x85186C] a switch on nButtonType: `lea eax,[ecx-3]; cmp 0x4f; ja
tail` over byte table 0x594228 / jump table 0x594220 — the table is
zero exactly for types 3,5,10,14,80,81,82, which dispatch
CInfButtonArray::sub_594280 (0x594280, thiscall, (int, CGameSprite*))
with the sprite handed back through the GetDeny out-param; every other
in-range type falls to the 0x5941ff tail.  ReleaseDeny (0x59A010) then
always runs and the function returns TRUE; non-SUCCESS deny returns
FALSE without dispatch or release.

Our port (src/CInfButtonArray.cpp sub_594170 at 0x629bd0) is the same
shape with per-side layout drift (m_nState cmpl at 0x629bd9; helpers
out of line through incremental link thunks
0x40ca22/0x402c1b/0x416f86/0x40932c).  The fixture seeds ours' seams
(state, game, group list) LIVE from the build PDB and resolves
g_pBaldurChitin through the map -- frozen ours-side literals rotted
when main moved CList/CCriticalSection/CArray (task 94c).  Everything except
GetDeny/ReleaseDeny/sub_594280 runs REAL on both sides.  REREAD:
both sides compile the switch as exe-style byte table + jump table.
At the current build (function 0x65fed0) ours' byte table is 0x65ff90
and the jump table 0x65ff88 (entry[0] = dispatch arm 0x65ff48, entry[1]
= tail 0x65ff53, bound cmp eax,0x4f / ja at 0x65ff35); the two 80-byte
tables compare BYTE-IDENTICAL — zeros exactly {3,5,10,14,80,81,82},
every other entry 1 — so dispatch-vs-tail is pinned for all 80 in-range
types, not just the ten the sets drive.

Stub waivers (arg_masks):
- stub `this` (index 0) masked on GetDeny/ReleaseDeny: the array
  sub-object sits at drifted offsets (exe game+0x372c, ours game+0x3690).
- GetDeny's flag arg masked at BYTE width: the exe zero-extends
  (xor edx,edx; mov dl,[0x851873] at 0x5941a8) while ours ORs the byte
  into the low byte of whatever ecx held (mov cl,[0xC548EF] at
  0x629c0a) — the parameter is an unsigned char, consumed low byte
  identical (c512830/c5959a0 precedent).  ReleaseDeny needs no flag
  mask: both sides zero-extend cleanly (exe 0x5941ff, ours movzbl at
  0x629c5a).
- GetDeny's &ppObj arg masked: the out-param slot address is compiler
  frame traffic (exe lea ecx,[esp+0x10] -> the saved-ECX slot E-4 at
  0x5941b0; ours lea -0x4(%ebp) -> E-8 at 0x629c10).  The pointer's
  only consumer is the stub's out-write; the sprite pointer read back
  out of that slot and pushed to sub_594280 IS compared (same fixture
  block both sides).
m_nState is seeded at the per-side offsets with the same value — a
side with the wrong state offset would fail the gate and return FALSE.
"""

import struct
from pathlib import Path

EXE_OFF = {'game_in_chitin': 0x1C54, 'group': 0x3884, 'grp_count': 0x12,
           'grp_head': 0xA, 'array': 0x372C, 'state': 0x1982,
           'gchitin': 0x8CF6DC}

CASE = {
    'name': 'CInfButtonArray::sub_594170',
    'short': 'InfBtn::click-dispatch',
    'exe': 0x594170,
    'ours': 'CInfButtonArray::sub_594170',
    'convention': 'thiscall',
    'this_class': None,
    'this_size': 0x2000,
    'members': (),
    'field_mapped': False,
    'extra': {'gchitin_orig': 0x8CF6DC,
              'gchitin_ours': ('map', '?g_pBaldurChitin@@3PAVCBaldurChitin@@A'),
              'gd_orig': 0x599C70,
              'gd_ours': ('map', '?GetDeny@CGameObjectArray@@QAEEHEPAPAVCGameObject@@I@Z'),
              'rd_orig': 0x59A010,
              'rd_ours': ('map', '?ReleaseDeny@CGameObjectArray@@QAEEHEI@Z'),
              'disp_orig': 0x594280,
              'disp_ours': ('map', '?sub_594280@CInfButtonArray@@QAEXHPAVCGameSprite@@@Z')},
    'returns': 'u32',
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO
    # Per-image seams: the exe side is frozen (listing literals); ours
    # resolves live from the build PDB and the map (task-76b layout rule,
    # c509730 / c405f60 precedent) so a main layout move can not rot the
    # fixture.  'array' was ours-dead (GetDeny's `this` is masked) and is
    # gone from the resolved dict.
    if side == 'orig':
        off = EXE_OFF
        gchitin = addrs['gchitin_orig']
    else:
        import layout
        pdb = Path(pe.path).with_suffix('.pdb')
        grp = layout.our_offsets(pdb, 'CAIGroup')['m_memberList'][0]
        off = {'game_in_chitin': (layout.our_offsets(pdb, 'CBaldurChitin')
                                  ['m_pObjectGame'][0]),
               'group': layout.our_offsets(pdb, 'CInfGame')['m_group'][0],
               # CList seam: m_pNodeHead +4, m_nCount +0xC (c405f60)
               'grp_head': grp + 4, 'grp_count': grp + 0xC,
               'state': (layout.our_offsets(pdb, 'CInfButtonArray')
                         ['m_nState'][0])}
        gchitin = addrs['gchitin_ours']
    dummy = blk_alloc(0x10)
    this = blk_alloc(0x2000)
    nbtn = blk_alloc(4)
    chitin = blk_alloc(0x1C58)
    game = blk_alloc(0x38A0)
    node = blk_alloc(0x10)
    pobj = blk_alloc(0x10)
    group = game + off['group']
    m = Machine(side, pe, addrs[side], 'thiscall', this, 0x2000,
                [('nButtonType', nbtn, 4, 'val')])
    m.set_arg('nButtonType', 0, struct.pack('<i', inp['btn']))
    # customize-state gate: seeded at the per-side m_nState offset with
    # the SAME value (drifted offsets are fixture seeding, not masking).
    m.uc.mem_write(this + off['state'],
                   struct.pack('<i', inp.get('state', 114)))
    # global g_pBaldurChitin -> chitin; chitin -> active game
    m.uc.mem_write(gchitin, struct.pack('<I', chitin))
    m.uc.mem_write(chitin + off['game_in_chitin'], struct.pack('<I', game))
    # group count + leader list for the real CAIGroup::GetGroupLeader
    m.uc.mem_write(group + off['grp_count'], struct.pack('<i', inp.get('count', 1)))
    m.uc.mem_write(group + off['grp_head'], struct.pack('<I', node))
    m.uc.mem_write(node + 8, struct.pack('<i', inp.get('leader', 0x1234)))

    # NB: 'writes' slots index the STACK args only (0-based, this
    # excluded); a scripted 'rets' sequence exhausts to its 'default'
    # (or 0) when it runs out.  The miss path omits 'rets' entirely.
    hit = {'writes': [(2, [pobj])], 'ret': 0}
    gd = {'name': 'CGameObjectArray::GetDeny', 'kind': 'code',
          'addr': addrs['gd_' + side], 'conv': 'thiscall',
          'nargs': 4, 'pop': 16,
          # see docstring: stub this (array drift), flag BYTE (cl-OR
          # artifact), &ppObj (frame-layout drift, value verified via
          # the sub_594280 dispatch arg).
          'arg_masks': [0, None, 0xFF, 0, None],
          'default': hit if inp.get('deny') != 'miss' else {'ret': 2}}
    if inp.get('deny') == 'denied':
        # SHARED then DENIED: the exe/ours loop retries on SHARED only
        # and DENIED falls out to FALSE (no dispatch, no release).
        gd['rets'] = [4, 5]
    elif inp.get('deny') == 'retry':
        # SHARED, SHARED, then the exhausted script falls to the hit.
        gd['rets'] = [4, 4]
    m.add_stub(gd)
    m.add_stub({'name': 'CGameObjectArray::ReleaseDeny', 'kind': 'code',
                'addr': addrs['rd_' + side], 'conv': 'thiscall',
                'nargs': 3, 'pop': 12,
                'arg_masks': [0, None, None, None],
                'default': {'ret': 0}})
    # Dispatch target: this is the case's own `this` block (same
    # address both sides) and the args are (nButtonType, pSprite) —
    # the sprite coming back through the masked out-param slot; the
    # VALUE is compared here.
    m.add_stub({'name': 'CInfButtonArray::sub_594280', 'kind': 'code',
                'addr': addrs['disp_' + side], 'conv': 'thiscall',
                'nargs': 2, 'pop': 8,
                'arg_masks': [None, None, None],
                'default': {'ret': 0}})
    return m


SETS = {
    # --- customize-state gate ---
    'gate0': dict(state=0, btn=5),
    # one below 0x72: off-by-one guard
    'gate113': dict(state=0x71, btn=5),
    # --- the seven dispatch types (byte table zero) ---
    'd3': dict(btn=3),
    'd5': dict(btn=5),
    'd10': dict(btn=10),
    'd14': dict(btn=14),
    'd80': dict(btn=80),
    'd81': dict(btn=81),
    'd82': dict(btn=82),
    # --- in-range but table-nonzero: release, TRUE, no dispatch ---
    'nd4': dict(btn=4),
    'nd79': dict(btn=79),   # 0x4f, last in-range index
    'nd83': dict(btn=83),   # 0x53, one past the table (unsigned ja)
    # --- out of range: type <= 2 -> eax = nButtonType-3 underflows ---
    'nd0': dict(btn=0),
    'ndneg': dict(btn=-1),
    # --- GetDeny non-SUCCESS: FALSE, no dispatch, no ReleaseDeny ---
    'deny-miss': dict(btn=5, deny='miss'),
    # SHARED then DENIED: DENIED does not retry -> FALSE
    'retry-denied': dict(btn=5, deny='denied'),
    # SHARED, SHARED, then SUCCESS: two retries, dispatch + release
    'retry-success': dict(btn=5, deny='retry'),
    # empty party: GetGroupLeader default arm -> id 0, deny miss -> FALSE
    'count0': dict(btn=5, count=0, deny='miss'),
}
