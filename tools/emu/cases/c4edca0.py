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
bard arm's +0x14 read-modify-write.

Second read (task 259), whole listing 0x4EDCA0-0x4EDF53 against
CtrlAltDelete.cpp: same, no src change.  Sets added: sorcerer (nClass 10,
the other half of the arm), deny-fail-continue (DELETED: member skipped,
no ReleaseDeny), empty-party, highest-zero, empty-bucket (count 0 skips a
level), two-members-fail-then-ok (second member's id, object, receiver),
two-entries-count-five (inner loop's second round, dwCount 5 on both
lanes), two-members-retry (retries then skip, then retry then SUCCESS),
count-wrap (+0x14 RMW wraps as UINT).  Exe flips after build, each !=
EQUAL on the sets that run the instruction: 0x4EDD46/0x4EDD52 retry je ->
nop (retry DIFF), 0x4EDD5E jne -> je (5 sets DIFF), 0x4EDD6F jbe -> jne
(DIFF), 0x4EDCF0/0x4EDCE5 je -> jne (DIFF), 0x4EDD1D bType byte + 1
(DIFF), 0x4EDDA1 jae -> jb and 0x4EDF12 jb -> jmp (loop bounds, DIFF /
ERROR), 0x4EDE98 je -> jne and 0x4EDE9C jne -> je (class 2 / 10, DIFF on
the set that owns the class, EQUAL on the other, as it must be),
0x4EDE72 SIB scale 8 -> 4 (level stride, DIFF), 0x4EDE8A dwCount lane
(DIFF), 0x4EDEBA [eax+ebx] -> [eax+ebp] (ERROR), 0x4EDEDD flag 0 -> 1
(DIFF), 0x4EDEDE count lane (ERROR).  12 sets EQUAL, 33/45 blocks.

NOT TESTED: the five assert bodies (ids 0x304/0x2D4/0x2D5/0x28C/0x28D,
the 12 missed blocks) -- every set keeps highest <= 2, nLevel/nIndex < 9,
ids < 64 and planted lists non-null; the callee bodies (all stubbed, the
deny status values are bytes of each side's own image, never computed);
the top-level callee pops; the +0x14 RMW is seen through the slist cell
only (GetSpellsAtLevel always answers the same list, so a wrong choice
between its three calls shows only through the call order, which is
recorded).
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
    members = inp.get('members', (MCOUNT,))
    nodes = [blk_alloc(0x10) for _ in members]   # CObList {next, prev, data=id}
    pobjs = [blk_alloc(0x40) for _ in range(2)]  # objects GetDeny hands out
    buckets = inp.get('buckets', ((IDS[0],), (IDS[1],)))  # entry ids per level
    highest = inp.get('highest', HIGHEST)
    ls = [blk_alloc(0x20) for _ in range(9)]     # level entry lists
    spells = blk_alloc(NSPELLS * 8)  # m_spells.m_pList CResRef entries
    slist = blk_alloc(0x40)        # GetSpellsAtLevel return (bard arm)

    ncell = blk_alloc(4)           # arg0 block: &nClass (ref)
    dcell = blk_alloc(4)           # arg1 block: dwCount (val)

    nclass = inp.get('nClass', 1)
    dwcount = inp.get('dwCount', 1)
    # which object the nth GetDeny hands out (pobjs index, cycles)
    pseq = inp.get('pobj_seq', (0,))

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
    # Party list: a chain of member nodes (empty -> head NULL).
    for i, nd in enumerate(nodes):
        w(nd, nodes[i + 1] if i + 1 < len(nodes) else 0)      # next
        w(nd + 4, nodes[i - 1] if i else 0)                   # prev
        w(nd + 8, members[i])                                 # member object id
    w(pg + 0x388E, nodes[0] if nodes else 0)
    w(pg + 0x4BF8, spells)
    w(pg + 0x4BFC, NSPELLS)
    # m_spellsByClass[IDX]: m_lists[n] = {m_pList, m_nCount} at +n*8;
    # a level past len(buckets) keeps {0, 0}: the count test skips it
    base = pg + IDX * 76 + 0x4C18
    w(base + 0x48, highest)        # m_nHighestLevel
    for n in range(9):
        ent = buckets[n] if n < len(buckets) else ()
        w(base + n * 8, ls[n])
        w(base + n * 8 + 4, len(ent))
        for k, eid in enumerate(ent):
            w(ls[n] + k * 8, eid)  # entry {m_nID}
            # the master-list cell that id names: distinctive both dwords,
            # so the content lane tells entries apart
            w(spells + eid * 8, 0xA000 + eid)
            w(spells + eid * 8 + 4, 0xB000 + eid)
    # bard arm: GetSpellsAtLevel returns slist; its +0x14 is RMW'd
    w(slist + 0x14, inp.get('field14', 3))
    m.uc.mem_write(ncell, struct.pack('<I', nclass))
    m.uc.mem_write(dcell, struct.pack('<I', dwcount))

    # content lanes: every by-reference argument is recorded as what it
    # points at (a pointer token alone cannot tell nLevel 0 from 1, nor
    # dwCount 1 from 5).  Raw index 0 is the receiver.
    def refs(spec, idxs):
        spec['arg_dwords'] = {i: [0] for i in idxs}
        return spec

    # GetSpellcasterIndex(&nClass) -> fixed caster index (drives the
    # m_spellsByClass stride arithmetic both sides perform inline)
    m.add_stub(refs({'name': 'CInfGame::GetSpellcasterIndex', 'kind': 'func',
                     'addr': addrs['gci_' + side], 'conv': 'thiscall',
                     'nargs': 1, 'pop': 4, 'default': {'ret': IDX}}, (1,)))

    # GetDeny(id, bType, &pObject, owner): scripted status sequence drives
    # the do-while retry; out-param slot 2 receives the member object.
    # bType mask 0xFF: ours pushes a dirty ecx high half (see docstring).
    deny_rets = inp.get('deny_rets', [0])
    m.add_stub({'name': 'CGameObjectArray::GetDeny', 'kind': 'func',
                'addr': addrs['deny_' + side], 'conv': 'thiscall',
                'nargs': 4, 'pop': 16,
                'arg_masks': [None, None, 0xFF, None, None],
                'rets': deny_rets,
                'rets_writes': [[(2, [(pobjs[pseq[i % len(pseq)]], 4)])]
                                for i in range(len(deny_rets))]})

    # AddKnownSpell(...): 6 by-reference args; the CResRef& argument is
    # &m_spells.m_pList[id] -- its recorded token proves the id math and
    # its content lane the entry.  Return value is dead on both sides
    # (al reloaded immediately).
    aks = refs({'name': 'CGameSprite::AddKnownSpell', 'kind': 'func',
                'addr': addrs['aks_' + side], 'conv': 'thiscall',
                'nargs': 6, 'pop': 24, 'default': {'ret': 0}},
               (1, 2, 3, 4, 5, 6))
    aks['arg_dwords'][3].append(4)      # the CResRef: both of its dwords
    m.add_stub(aks)

    # bard arm callees (only reached with nClass in {2, 10})
    m.add_stub(refs({'name': 'CGameSprite::GetSpellsAtLevel', 'kind': 'func',
                     'addr': addrs['gsl_' + side], 'conv': 'thiscall',
                     'nargs': 2, 'pop': 8, 'default': {'ret': slist}}, (1, 2)))
    # sub_725D30(const BYTE& count, const BYTE& flag): the count cell is
    # stored as a dword on both sides, the flag as ONE byte (exe
    # `mov byte [esp+0x40],0` at 0x4eded9) into a cell whose other three
    # bytes are dead stack -- compared at the widths the callee may read
    def sub_args(mach, raw):
        cnt = struct.unpack('<I', mach.uc.mem_read(raw[1], 4))[0]
        flag = mach.uc.mem_read(raw[2], 1)[0]
        return 0, [mach._norm(raw[0]), 'STACK*->%08x' % cnt,
                   'STACK*->%02x' % flag]

    m.add_stub({'name': 'CGameSpriteSpellList::sub_725D30', 'kind': 'func',
                'addr': addrs['sub_' + side], 'conv': 'thiscall',
                'nargs': 2, 'pop': 8, 'action': sub_args})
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
    # --- second read (task 259) -------------------------------------------
    # SORCERER (10) opens the same arm as BARD (2)
    'sorcerer': {'nClass': 10},
    # a status that is neither retryable nor SUCCESS (DELETED): the member
    # is skipped -- no spell, no ReleaseDeny
    'deny-fail-continue': {'deny_rets': [2]},
    # no party at all: the head test returns before any deny
    'empty-party': {'members': ()},
    # highest level 0: no bucket is walked, straight to ReleaseDeny
    'highest-zero': {'highest': 0},
    # level 1 empty (count 0 skips it before the null-list assert)
    'empty-bucket': {'buckets': ((0x11,), ()), 'nClass': 10},
    # second member: the first is denied for good (continue), the second
    # gets the spells and is released under ITS id, on ITS object
    'two-members-fail-then-ok':
        {'members': (0x2A, 0x2B), 'deny_rets': [2, 0], 'pobj_seq': (0, 1)},
    # two entries per bucket (the inner loop's second round), dwCount 5,
    # ids 0x11/0x22/0x33/0x05: the content lanes tell them apart
    'two-entries-count-five':
        {'buckets': ((0x11, 0x22), (0x33, 0x05)), 'dwCount': 5, 'nClass': 2},
    # member 1: SHARED, DENIED, then DELETED (retries, then skipped);
    # member 2: DENIED then SUCCESS
    'two-members-retry':
        {'members': (0x2A, 0x2B), 'deny_rets': [4, 5, 2, 5, 0],
         'pobj_seq': (0, 0, 0, 1, 1)},
    # field_14 + dwCount wraps as UINT
    'count-wrap': {'nClass': 10, 'dwCount': 5, 'field14': 0xFFFFFFFD},
}
