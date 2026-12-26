"""0x4FBA30 CMessageContainerItems::Run() (evidence
docs/evidence/4FBA30.md; exe listing /tmp/exe-4fba30.txt, all
addresses listing-verified).

Shape (both sides): deny-lock m_targetId via CGameObjectArray::GetDeny
(id, THREAD_ASYNCH, &pContainer, INFINITE) -- retry while SHARED (4)
or DENIED (5); any other non-SUCCESS status bails WITHOUT a release.
On SUCCESS: maxcnt = max(m_nItems, container m_lstItems count); loop
i in [0, maxcnt): old = GetItem(i); SetItem(i, i < m_nItems ?
m_pItems[i] : NULL); if (old != NULL && old != m_pItems[i])
CInfGame::AddDisposableItem(old).  Then ReleaseDeny(m_targetId).

THE FINDING (fixed in this commit): ours computed maxcnt but looped
`cnt < m_nItems` -- the `else SetItem(cnt, NULL)` arm was dead under
its own bound, and container slots [m_nItems, maxcnt) kept their old
items.  The exe guards the loop with maxcnt (bound built at
0x4FBA8F-0x4FBAB3, guard `cmp si,[esp+0x14] / jl` at 0x4FBB0F); ours
now loops to maxcnt too.  One deliberate non-copy: the exe re-reads
m_pItems[i] for the disposition compare even when i >= m_nItems --
past the end of the 4*m_nItems allocation (cmp at 0x4FBAF6).  That is
an out-of-bounds read and was NOT copied: ours compares old against
(i < m_nItems ? m_pItems[i] : NULL).  In the fixture both sides see
the same thing -- arr is allocated with zeroed slack so the exe's OOB
read lands on zeros, which equals the NULL ours passes -- identical
recorded calls, no UB in ours.

Fixture mechanics (c4fb230 doctrine): the chitin->game chain is
planted as data at each side's own g_pBaldurChitin / m_pObjectGame
(the walk is real code on ours, inline reads on the exe; neither side
records a stub for it); the GetDeny receiver ends at game+0x372C on
both sides (computed, never dereferenced -- GetDeny is stubbed).
Container count is seeded at +0x5BA on the exe and via
layout.nested_offset on ours (same value today).  GetItem/SetItem/
AddDisposableItem/ReleaseDeny are action-less stubs: the verdict rides
the recorded call lanes (which slots are cleared, which old items are
disposed, in what order), so a bound mismatch surfaces as a call-count
DIFF, not as bytes.  GetItem rets are scripted 0x21000000+i per loop
iteration; SetItem's pItem arg is m_pItems[i] (0x20000000+i) or NULL.
Seeds stay clear of both image spans (0x2xxxxxxx): vptr_norm would zap
in-range values on that side only.

SETS cover: m_nItems=3 < contCount=5 (the discriminator -- pre-fix
ours stopped at 3, the exe clears all 5); equal counts 5/5 (control);
empty message 0/2 (everything in the container cleared and disposed);
GetDeny SHARED(4) retry once into SUCCESS; GetDeny NO_MEMORY(6) bail
(no release, no container calls).  Vacuity: the retry set flips the
control-flow-driving GetDeny ret 4->0 (visible with --verbose), and
the plain set's pre-fix DIFF was the call-count split itself.
"""

import struct
from pathlib import Path

# exe-side frozen literals (listing-verified; evidence 4FBA30.md)
EXE_TID = 0x4        # CMessage::m_targetId (exe)
EXE_CNT = 0xC        # CMessageContainerItems::m_nItems (exe)
EXE_ARR = 0xE        # m_pItems (exe)
EXE_CCNT = 0x5BA     # CGameContainer::m_lstItems.m_nCount (exe)
EXE_CHITIN_GAME = 0x1C54  # CBaldurChitin::m_pObjectGame (exe)
EXE_ARRAY_OFF = 0x372C    # CInfGame::m_cObjectArray (exe)

CASE = {
    'name': 'CMessageContainerItems::Run',
    'short': 'ContainerItems::Run',
    'exe': 0x4FBA30,
    'ours': ('map', '?Run@CMessageContainerItems@@UAEXXZ'),
    'convention': 'thiscall',
    'this_class': 'CMessageContainerItems',
    'this_size': 0x12,
    'members': (),
    'field_mapped': False,
    'vptr_norm': True,
    'extra': {
        'gd_orig': 0x599C70,
        'gd_ours': ('map',
                    '?GetDeny@CGameObjectArray@@QAEEHEPAPAVCGameObject@@'
                    'I@Z'),
        'rd_orig': 0x59A010,
        'rd_ours': ('map', '?ReleaseDeny@CGameObjectArray@@QAEEHEI@Z'),
        'gi_orig': 0x4802B0,
        'gi_ours': ('map', '?GetItem@CGameContainer@@QAEPAVCItem@@F@Z'),
        'si_orig': 0x480300,
        'si_ours': ('map', '?SetItem@CGameContainer@@QAEXFPAVCItem@@@Z'),
        'ad_orig': 0x5BF4B0,
        'ad_ours': ('map', '?AddDisposableItem@CInfGame@@QAEXPAVCItem@@'
                           '@Z'),
        'chitinb_orig': 0x8CF6DC,
        'chitinb_ours': ('map', '?g_pBaldurChitin@@3PAVCBaldurChitin@@A'),
    },
    'returns': 'void',
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO
    pack = struct.pack
    size = max(CASE['this_size'], ctx.get('our_end') or 0)
    this = blk_alloc(size)
    cont = blk_alloc(0x600)
    # m_pItems array with zeroed slack: the original re-reads
    # m_pItems[i] past the array end for i >= m_nItems (0x4FBAF6); the
    # slack gives that read mapped, zero memory on both sides.
    arr = blk_alloc(4 * max(inp['m_nItems'], 1) + 0x40)
    game = blk_alloc(0x10)
    chb = blk_alloc(0x1D00)

    m = Machine(side, pe, addrs[side], 'thiscall', this, size, [])

    # ours-side live offsets; the orig branch uses frozen literals only
    # (pe.path on the orig side is the vanilla exe, which has no PDB)
    if side == 'ours':
        import layout
        pdb = Path(pe.path).with_suffix('.pdb')
        off = layout.our_offsets(pdb, 'CMessageContainerItems')
        tid = off['m_targetId'][0]
        cnt = off['m_nItems'][0]
        arrp = off['m_pItems'][0]
        ccnt = layout.nested_offset(pdb, 'CGameContainer',
                                    ('m_lstItems', 'm_nCount'))
        ch_game = layout.our_offsets(pdb, 'CBaldurChitin')['m_pObjectGame'][0]
        game_pad = EXE_ARRAY_OFF - \
            layout.our_offsets(pdb, 'CInfGame')['m_cObjectArray'][0]
    else:
        tid, cnt, arrp = EXE_TID, EXE_CNT, EXE_ARR
        ccnt, ch_game, game_pad = EXE_CCNT, EXE_CHITIN_GAME, 0

    # message fields: m_targetId, m_nItems, m_pItems (+ item cells)
    m.uc.mem_write(this + tid, pack('<I', inp['tid']))
    m.uc.mem_write(this + cnt, pack('<H', inp['m_nItems']))
    m.uc.mem_write(this + arrp, pack('<I', arr))
    for i in range(inp['m_nItems']):
        m.uc.mem_write(arr + 4 * i, pack('<I', 0x20000000 + i))
    m.uc.mem_write(cont + ccnt, pack('<I', inp['contCount']))

    # chitin -> game chain; both sides end at the same computed-never-
    # dereferenced receiver game+0x372C (c4facf0 doctrine)
    m.uc.mem_write(addrs['chitinb_' + side], pack('<I', chb))
    if side == 'ours':
        m.uc.mem_write(chb + ch_game, pack('<I', game + game_pad))
    else:
        m.uc.mem_write(chb + EXE_CHITIN_GAME, pack('<I', game))

    maxcnt = max(inp['m_nItems'], inp['contCount'])

    # GetDeny: scripted status codes (0 SUCCESS, 4 SHARED, 5 DENIED,
    # 6 NO_MEMORY -- baked constants in both images); the container
    # pointer is delivered to the &ppObj slot (stack index 2) on the
    # SUCCESS code only
    m.add_stub({'name': 'CGameObjectArray::GetDeny', 'kind': 'code',
                'addr': addrs['gd_' + side], 'conv': 'thiscall',
                'nargs': 4, 'pop': 16,
                'arg_masks': [None, None, 0xFF, 0, None],
                'rets': list(inp['dq']),
                'rets_writes': [[(2, [cont])] if c == 0 else []
                                for c in inp['dq']]})

    m.add_stub({'name': 'CGameObjectArray::ReleaseDeny',
                'kind': 'code', 'addr': addrs['rd_' + side],
                'conv': 'thiscall', 'nargs': 3, 'pop': 12,
                'arg_masks': [None, None, 0xFF, None],
                'default': {'ret': 0}})

    # GetItem(i): scripted old item per loop iteration (distinct cells,
    # never dereferenced -- the disposition compare is value-only)
    m.add_stub({'name': 'CGameContainer::GetItem', 'kind': 'code',
                'addr': addrs['gi_' + side], 'conv': 'thiscall',
                'nargs': 1, 'pop': 4,
                'arg_masks': [None, 0xFFFF],
                'rets': [0x21000000 + i for i in range(maxcnt)],
                'default': {'ret': 0}})

    # SetItem(i, pItem): action-less; the lane records which slots are
    # cleared and with what, which is exactly the behavior under test
    m.add_stub({'name': 'CGameContainer::SetItem', 'kind': 'code',
                'addr': addrs['si_' + side], 'conv': 'thiscall',
                'nargs': 2, 'pop': 8,
                'arg_masks': [None, 0xFFFF, None],
                'default': {'ret': 0}})

    m.add_stub({'name': 'CInfGame::AddDisposableItem', 'kind': 'code',
                'addr': addrs['ad_' + side], 'conv': 'thiscall',
                'nargs': 1, 'pop': 4,
                'arg_masks': [None, None],
                'default': {'ret': 0}})
    return m


W = dict(tid=0x4001, m_nItems=2, contCount=2, dq=(0,))

SETS = {
    # m_nItems < container count: the original clears slots
    # [m_nItems, maxcnt) to NULL and disposes their old items;
    # pre-fix ours stopped at m_nItems -- this set is the discriminator
    'plain': dict(W, m_nItems=3, contCount=5),
    # equal counts: both bounds agree (control shape set)
    'equal-count': dict(W, m_nItems=5, contCount=5),
    # empty message: every container slot cleared and disposed
    'clear-extra': dict(W, m_nItems=0, contCount=2),
    # GetDeny SHARED(4) once, then SUCCESS: retry loop shape
    'retry': dict(W, dq=(4, 0)),
    # GetDeny NO_MEMORY(6): bail with NO release of anything
    'deny-fail': dict(W, dq=(6,)),
}
