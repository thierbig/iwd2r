"""0x4FB3C0 CMessageContainerItems::CMessageContainerItems(pContainer,
caller, target) -- container-copy ctor.

Evidence docs/evidence/4FB3C0.md: thiscall ret 0xc (pContainer, caller,
target), sizeof 0x12 (pack(2)).  Shape (exe 0x4FB3C0 vs ours 0x66C110):
SEH frame + vptr store, then NULL/empty guard on pContainer and the MFC
CPtrList count, then m_nItems (word +0xc) = count, array new count*4,
m_pItems (+0xe) = array, per-index GetItem(cnt) fills the array; the
NULL/empty path stores m_nItems=0 and m_pItems=NULL.

Comparison surface:
- base CMessage(caller, target): the exe inlines it (0x4FB3E7 mov
  [esi+8],eax / 0x4FB3EA mov [esi+4],ecx -> caller lands in m_sourceId
  +8, target in m_targetId +4); ours calls the real base ctor
  (0x66C141 -> CMessage::CMessage).  Same stores, no stub needed.
- the count: BOTH sides inline CPtrList::GetCount as a word read at
  cont+0x5BA (exe 0x4FB401 mov eax,[ebp+0x5ba]; ours 0x66C15A mov
  eax,[ebx+0x5ba]) -- ours' compat CPtrList m_nCount nests at the same
  0x5BA (layout.nested_offset CGameContainer m_lstItems.m_nCount), so
  each side seeds its own cont at its own resolved rel.
- array new: exe 0x4FB419 -> 0x7FC95B operator new(size=count*4), ours
  0x66C17C -> ??2@YAPAXI@Z.  Stubbed both sides (same name 'operator
  new'), size arg compared unmasked, ret scripted to the array block.
  VC6 uses the scalar operator new for T[] (no cookie); ours computes
  the size with cwde+mul+cmovb (0x66C170-0x66C178) where the exe uses
  and 0xffff/shl (0x4FB410) -- identical for counts < 0x4000; negative
  or huge counts are out of comparison scope (ours overflow-checks to
  0xffffffff, the exe would loop 65535 times), so sets keep counts in
  [0, 3].
- GetItem: exe 0x4FB430 -> 0x4802B0 CGameContainer::GetItem(SHORT),
  ours 0x66C194 -> ?GetItem@CGameContainer@@QAEPAVCItem@@F@Z.  Stubbed
  both sides (same name/arity), index masked at SHORT width so the
  recorded lanes prove the loop passes 0..n-1 in order; rets scripted
  per set to distinct item cells, which the array stores make visible
  in final_state.  Stubbing avoids MFC CPtrList node traffic on the exe
  side (real GetItem walks nodes) -- c578110 precedent: ctor-stage
  lists stamp state only, no nodes.
- empty rets on the never-called sets: if a regression made the ctor
  call GetItem/new on the NULL or count==0 path, the stub errors and
  the set fails instead of silently comparing zeros.

Sets: plain (count 3, distinct items, caller/target separated),
one (count 1), empty (count 0 -> NULL/NULL), null-cont (pContainer
NULL, caller/target still nonzero so the base-ctor stores still run).
Vacuity: count flips 3/1/0 across sets, flipping the guard branch and
the GetItem/new call counts (visible with --verbose).

SEEDS: caller/target values must stay clear of each side's PE image
span: vptr_norm zaps any this/heap write whose VALUE lands inside that
side's image (ours' span reaches past 0xEBA700), so a cute 0x00C0FFEE
target collided with ours' span and was masked to 0 on ours only --
fixture artifact, not a divergence.  All ids here are either below
0x400000 (empty set) or above 0x12340000.

Verdict note: ours runs the real out-of-line base ctor (extra vtbl
store) vs the exe's single inlined one -- two image-range +0 stores on
ours vs one on the exe, both zapped by vptr_norm, final bytes equal.
Expect EQUAL(state) (one positional write-seq extra), not plain EQUAL.
"""

import struct

CASE = {
    'name': 'CMessageContainerItems::CMessageContainerItems',
    'short': 'container-copy ctor: base(caller,target) + count/new/GetItem fill',
    'exe': 0x4fb3c0,
    'ours': ('map', '??0CMessageContainerItems@@QAE@PAVCGameContainer@@HH@Z'),
    'convention': 'thiscall',
    'this_class': 'CMessageContainerItems',
    'this_size': 0x12,
    'members': (),
    'field_mapped': False,
    'vptr_norm': True,
    'extra': {
        'new_orig': 0x7fc95b,
        'new_ours': ('map', '??2@YAPAXI@Z'),
        'gi_orig': 0x4802b0,
        'gi_ours': ('map', '?GetItem@CGameContainer@@QAEPAVCItem@@F@Z'),
    },
    'returns': 'void',
}

EXE_CNT = 0x5BA  # exe inlines CPtrList::GetCount here; ours' pdb resolves
                 # m_lstItems.m_nCount to the same 0x5BA


def build(side, inp, pe, addrs, ctx):
    from pathlib import Path

    import layout
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO
    size = max(CASE['this_size'], ctx.get('our_end') or 0)
    this = blk_alloc(size)
    pack = struct.pack
    if inp['cont_null']:
        cont = None
        cont_cell = blk_alloc(4)
        blocks = [('cont', cont_cell, 4, 'val')]
    else:
        cont_cell = None
        cont = blk_alloc(0x600)
        blocks = [('cont', cont, 4, 'ref')]
    caller = blk_alloc(4)
    target = blk_alloc(4)
    blocks += [('caller', caller, 4, 'val'),
               ('target', target, 4, 'val')]
    m = Machine(side, pe, addrs[side], 'thiscall', this, size, blocks)
    if inp['cont_null']:
        m.uc.mem_write(cont_cell, pack('<I', 0))
    else:
        if side == 'ours':
            pdb = Path(pe.path).with_suffix('.pdb')
            cnt_rel = layout.nested_offset(pdb, 'CGameContainer',
                                           ('m_lstItems', 'm_nCount'))
        else:
            cnt_rel = EXE_CNT
        m.uc.mem_write(cont + cnt_rel, pack('<H', inp['count']))
    m.uc.mem_write(caller, pack('<I', inp['caller']))
    m.uc.mem_write(target, pack('<I', inp['target']))
    items = [blk_alloc(4) for _ in range(inp['count'])]
    arr = blk_alloc(max(4, 4 * inp['count']))
    m.add_stub({
        'name': 'operator new', 'kind': 'func',
        'addr': addrs['new_' + side], 'conv': 'cdecl', 'nargs': 1,
        'pop': 0, 'arg_masks': [None, None],
        'default': {'ret': arr},
    })
    m.add_stub({
        'name': 'CGameContainer::GetItem', 'kind': 'func',
        'addr': addrs['gi_' + side], 'conv': 'thiscall', 'nargs': 1,
        'pop': 4, 'arg_masks': [None, 0xFFFF],
        'rets': [] if inp['cont_null'] else items,
    })
    return m


SETS = {
    'plain': dict(count=3, caller=0x11111111, target=0x22222222,
                  cont_null=False),
    'one': dict(count=1, caller=0x7fff1234, target=0x1234abcd,
                cont_null=False),
    'empty': dict(count=0, caller=0x00000001, target=0x00000002,
                  cont_null=False),
    'null-cont': dict(count=3, caller=0x33333333, target=0x44444444,
                      cont_null=True),
}
