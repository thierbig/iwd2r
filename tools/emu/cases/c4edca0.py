"""0x4EDCA0 CtrlAltDelete_AddSpellClass(const BYTE& nClass, UINT dwCount).

Re-adds every spell a caster of nClass knows up to m_nHighestLevel:
walks the m_group member CObList head at [pGame+0x388E] inline, GetDeny()s
each member id (retrying on DENIED/SHARED), then per level 0..highest-1
walks m_spellsByClass[idx] = pGame + idx*76 + 0x4C18 ({m_pList,m_nCount}
per level at +n*8, m_nHighestLevel at +0x48) and AddKnownSpell()s each
entry id through m_spells.m_pList at [pGame+0x4BF8] (8-byte CResRef
entries).  A trailing arm gated on the nClass byte (2=BARD or 10=SORCERER)
calls GetSpellsAtLevel() three times, RMWs +0x14 of the returned list
(+= dwCount), and hands the list to sub_725D30.

exe 0x4EDCA0 ret 8 (docs/evidence/4EDCA0.md); ours is a cdecl free
function of the same shape (CtrlAltDelete.cpp).  Divergences the fixture
absorbs, all call-vs-inline only:
  - exe materializes pGame inline from *g_pBaldurChitin+0x1C54;
    ours calls CBaldurChitin::GetObjectGame (stub, ours-only, inline_ok,
    pure ret of the same pGame blob -- rets feed nothing recorded).
  - exe reads the object array inline: CGameObjectArray is EMBEDDED in
    CInfGame (exe materializes the receiver as `lea ecx,[eax+0x372c]`,
    no pointer load); ours calls CInfGame::GetObjectArray twice (stubs,
    ours-only, inline_ok, pure ret of pg + ours' m_cObjectArray offset
    resolved from the build PDB via layout.our_offsets -- the ret IS the
    recorded GetDeny/ReleaseDeny receiver, so both sides record the same
    receiver token, and any ours-side layout drift would diverge it).
  - top-level: exe stdcall ret 8 vs ours cdecl -- top-level callee pops
    are unobserved, both sides run 'cdecl' (c4edf60 precedent).
  - ours pushes the GetDeny/ReleaseDeny BYTE bType argument as `mov cl,
    [constant]` into a dirty ecx (high bits = pGame) while exe does
    `xor edx,edx / mov dl` -- arg_masks 0xFF on the bType slot masks the
    declared BYTE width.

Everything else is checked: both sides branch on their OWN image bytes
for the deny status enum (SUCCESS=0 SHARED=4 DENIED=5 THREAD_ASYNCH=0,
verified equal in both images), the member walk, level loops, entry id
arithmetic (the AddKnownSpell CResRef& argument is &m_pList[id], so the
recorded argument token proves both sides computed the same id) and the
bard arm's +0x14 read-modify-write.  The exe's five in-loop range/null
asserts (0x780C00, ids 0x304/0x2D4/0x2D5/0x28C/0x28D) stay dead: highest
level 2 <= 9, one entry per list, lists non-null, ids 0x11/0x22 < 64.

The 'retry' set flips GetDeny's scripted return sequence [SUCCESS] ->
[DENIED, SHARED, SUCCESS], which must produce two extra GetDeny lane
records (the do-while retry) -- control-flow-driving stub ret flip.
The 'bard' set sets nClass=2 to open the GetSpellsAtLevel arm.
"""

import struct

CASE = {
    'name': 'CtrlAltDelete_AddSpellClass',
    'short': 'AddSpellClass',
    'exe': 0x4EDCA0,
    'ours': '?CtrlAltDelete_AddSpellClass@@YAXABEI@Z',
    'convention': 'cdecl',   # top-level: exe ret 8 pops are unobserved
    'this_class': None,      # free function, no this
    'this_size': 0,
    'members': (), 'field_mapped': False,
    'returns': 'void',
    'extra': {
        # CInfGame::GetSpellcasterIndex(const BYTE&) -> caster index
        'gci_orig': 0x5CA5D0,
        'gci_ours': ('map', '?GetSpellcasterIndex@CInfGame@@QAEIABE@Z'),
        # CGameObjectArray::GetDeny(id, bType, CGameObject** out, owner)
        'deny_orig': 0x599C70,
        'deny_ours': ('map', '?GetDeny@CGameObjectArray@@QAEEHEPAPAVCGameObject@@I@Z'),
        # CGameSprite::AddKnownSpell(...6 ref args...)
        'aks_orig': 0x724930,
        'aks_ours': ('map',
                     '?AddKnownSpell@CGameSprite@@QAEEABEABIABVCResRef@@111@Z'),
        # CGameSprite::GetSpellsAtLevel(const BYTE&, unsigned int&)
        'gsl_orig': 0x724790,
        'gsl_ours': ('map',
                     '?GetSpellsAtLevel@CGameSprite@@QAEPAVCGameSpriteSpellList@@ABEABI@Z'),
        # CGameSpriteSpellList::sub_725D30(BYTE, const BYTE&)
        'sub_orig': 0x725D30,
        'sub_ours': ('map', '?sub_725D30@CGameSpriteSpellList@@QAEEABIABE@Z'),
        # CGameObjectArray::ReleaseDeny(id, bType, owner)
        'rd_orig': 0x59A010,
        'rd_ours': ('map', '?ReleaseDeny@CGameObjectArray@@QAEEHEI@Z'),
        # ours-only: exe inlines these two accessors
        'gog_ours': ('map', '?GetObjectGame@CBaldurChitin@@QAEPAVCInfGame@@XZ'),
        'goa_ours': ('map', '?GetObjectArray@CInfGame@@QAEPAVCGameObjectArray@@XZ'),
    },
}

IDX = 1            # caster index returned by the GetSpellcasterIndex stub
HIGHEST = 2        # m_nHighestLevel -> levels 0 and 1
IDS = (0x11, 0x22) # entry ids for levels 0 and 1
NSPELLS = 64       # m_spells list length (assert 0x28C stays dead)
MCOUNT = 0x2A      # the single member's object id


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc

    # deterministic per-side allocation order -> identical blob addresses
    BLK_PTR[0] = BLK_LO
    chitin = blk_alloc(0x2000)     # fake CBaldurChitin (m_pGame at +0x1C54)
    pg = blk_alloc(0x5000)         # fake CInfGame
    node = blk_alloc(0x10)         # CObList node {next, prev, data=id}
    pobj = blk_alloc(0x40)         # the member object GetDeny hands out
    l0 = blk_alloc(0x10)           # level-0 entry list
    l1 = blk_alloc(0x10)           # level-1 entry list
    spells = blk_alloc(NSPELLS * 8)  # m_spells.m_pList CResRef entries
    slist = blk_alloc(0x40)        # GetSpellsAtLevel return (bard arm)

    ncell = blk_alloc(4)           # arg0 block: &nClass (ref)
    dcell = blk_alloc(4)           # arg1 block: dwCount (val)
    nclass = inp.get('nClass', 1)
    dwcount = inp.get('dwCount', 1)

    m = Machine(side, pe, addrs[side], 'cdecl', 0, 0,
                [('nClass', ncell, 4, 'ref'), ('dwCount', dcell, 4, 'val')])

    def w(addr, val):
        m.uc.mem_write(addr, struct.pack('<I', val & 0xffffffff))

    # exe resolves pGame through *g_pBaldurChitin+0x1C54 (inline); ours
    # reaches the same blob via the GetObjectGame stub below
    if side == 'orig':
        w(0x8CF6DC, chitin)        # exe's g_pBaldurChitin pointer cell
    w(chitin + 0x1C54, pg)
    # CInfGame fixture: member CObList head, master spells.  The embedded
    # CGameObjectArray needs no storage: exe computes &pg+0x372C inline
    # (lea) and ours' stub rets pg + ours' own m_cObjectArray offset.
    w(pg + 0x388E, node)
    w(pg + 0x4BF8, spells)
    w(pg + 0x4BFC, NSPELLS)
    w(node, 0)                     # next = NULL -> one-member walk
    w(node + 4, 0)                 # prev
    w(node + 8, MCOUNT)            # member object id
    # m_spellsByClass[IDX]: m_lists[n] = {m_pList, m_nCount} at +n*8
    base = pg + IDX * 76 + 0x4C18
    w(base + 0x48, HIGHEST)        # m_nHighestLevel
    w(base + 0, l0)
    w(base + 4, 1)
    w(base + 8, l1)
    w(base + 12, 1)
    w(l0, IDS[0])                  # entry {m_nID}
    w(l1, IDS[1])
    # bard arm: GetSpellsAtLevel returns slist; its +0x14 is RMW'd
    w(slist + 0x14, 3)
    m.uc.mem_write(ncell, struct.pack('<I', nclass))
    m.uc.mem_write(dcell, struct.pack('<I', dwcount))

    # GetSpellcasterIndex(&nClass) -> fixed caster index (drives the
    # m_spellsByClass stride arithmetic both sides perform inline)
    m.add_stub({'name': 'CInfGame::GetSpellcasterIndex', 'kind': 'func',
                'addr': addrs['gci_' + side], 'conv': 'thiscall',
                'nargs': 1, 'pop': 4, 'default': {'ret': IDX}})

    # GetDeny(id, bType, &pObject, owner): scripted status sequence drives
    # the do-while retry; out-param slot 2 receives the member object.
    # bType mask 0xFF: ours pushes a dirty ecx high half (see docstring).
    deny_rets = inp.get('deny_rets', [0])
    m.add_stub({'name': 'CGameObjectArray::GetDeny', 'kind': 'func',
                'addr': addrs['deny_' + side], 'conv': 'thiscall',
                'nargs': 4, 'pop': 16,
                'arg_masks': [None, None, 0xFF, None, None],
                'rets': deny_rets,
                'rets_writes': [[(2, [(pobj, 4)])] for _ in deny_rets]})

    # AddKnownSpell(...): 6 by-reference args; the CResRef& argument is
    # &m_spells.m_pList[id] -- its recorded token proves the id math.
    # Return value is dead on both sides (al reloaded immediately).
    m.add_stub({'name': 'CGameSprite::AddKnownSpell', 'kind': 'func',
                'addr': addrs['aks_' + side], 'conv': 'thiscall',
                'nargs': 6, 'pop': 24, 'default': {'ret': 0}})

    # bard arm callees (only reached with nClass in {2, 10})
    m.add_stub({'name': 'CGameSprite::GetSpellsAtLevel', 'kind': 'func',
                'addr': addrs['gsl_' + side], 'conv': 'thiscall',
                'nargs': 2, 'pop': 8, 'default': {'ret': slist}})
    m.add_stub({'name': 'CGameSpriteSpellList::sub_725D30', 'kind': 'func',
                'addr': addrs['sub_' + side], 'conv': 'thiscall',
                'nargs': 2, 'pop': 8, 'default': {'ret': 0}})
    m.add_stub({'name': 'CGameObjectArray::ReleaseDeny', 'kind': 'func',
                'addr': addrs['rd_' + side], 'conv': 'thiscall',
                'nargs': 3, 'pop': 12,
                'arg_masks': [None, None, 0xFF, None],
                'default': {'ret': 0}})

    if side == 'ours':
        # exe inlines both accessors; ours calls them.  inline_ok absorbs
        # the ours-only lane records; both stubs are pure rets of blobs
        # exe materializes inline, so the recorded receivers of the deny
        # calls still match.  The object-array receiver is pg + OURS' own
        # m_cObjectArray offset (resolved from the build PDB): a layout
        # drift against exe's embedded +0x372C diverges the token.
        import layout
        from pathlib import Path
        pdb = Path(pe.path).with_suffix('.pdb')
        array_off = layout.our_offsets(pdb, 'CInfGame')['m_cObjectArray'][0]
        m.add_stub({'name': 'CBaldurChitin::GetObjectGame', 'kind': 'func',
                    'addr': addrs['gog_ours'], 'conv': 'thiscall',
                    'nargs': 0, 'pop': 0, 'inline_ok': True,
                    'default': {'ret': pg}})
        m.add_stub({'name': 'CInfGame::GetObjectArray', 'kind': 'func',
                    'addr': addrs['goa_ours'], 'conv': 'thiscall',
                    'nargs': 0, 'pop': 0, 'inline_ok': True,
                    'default': {'ret': pg + array_off}})
    return m


SETS = {
    # one member, one deny (SUCCESS), two AddKnownSpell calls
    'ok': dict(),
    # DENIED then SHARED force two retries before SUCCESS: the GetDeny
    # lane must show three calls (control-flow-driving stub ret flip)
    'retry': {'deny_rets': [5, 4, 0]},
    # nClass=2 (BARD) opens GetSpellsAtLevel x3 + +0x14 RMW + sub_725D30
    'bard': {'nClass': 2},
}
