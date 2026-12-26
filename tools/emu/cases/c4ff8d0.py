"""0x4FF8D0 CMessageStopEscapeArea::Run -- deny loop on m_targetId,
sprite-gate the m_bEscapingArea CLEAR, ReleaseDeny on success only.

c4ff670's Run shape verbatim; the only semantic difference is the
hit-path value.  exe (disasm 0x4FF8D0): no prologue gate -- straight
into the deny loop.  GetDeny(m_targetId, THREAD_ASYNCH, &pSprite,
INFINITE) on receiver [0x8CF6DC] -> +0x1C54 -> +0x372C (CInfGame
m_cObjectArray), retried while the return equals the SHARED
(0x851870) / DENIED (0x851871) cells; any other non-SUCCESS status
exits WITHOUT the release (0x4ff927 jne 0x4ff967).  On SUCCESS
(rc == cell 0x85186C): vcall [vptr+4] (GetObjectType) and
`cmp al,0x31` -- the exe folds TYPE_SPRITE to the immediate 49, ours
loads its ?TYPE_SPRITE@CGameObject@@2EB cell (49 natively in both
images -- no plant).  Hit: `mov byte [sprite+0x5321],0` 0x4ff93a --
the exe's CGameSprite m_bEscapingArea offset, 0x5321 = ours' live
PDB offset 21281 (both images agree, so the write lane compares
directly, no pad) -- FALSE here (escape cancel) vs c4ff670's TRUE.
Finally ReleaseDeny(m_targetId, THREAD_ASYNCH, INFINITE) 0x59A010 on
SUCCESS only.  ret (cdecl-clean, no stack args).

Constants are NOT planted -- both images hold them natively and they
agree: exe .rdata bytes 0x85186C/0x851870/0x851871/0x851873 =
SUCCESS 0 / SHARED 4 / DENIED 5 / THREAD_ASYNCH 0, ours'
?SUCCESS@/?SHARED@/?DENIED@/?THREAD_ASYNCH@CGameObjectArray@@2EB
declared 0/4/5/0 in CGameObjectArray.cpp.  (c4fe230 precedent:
native image reads of static consts.)

Fixture: c4ff670 verbatim -- fake sprite with a hand-built vtable
(GetObjectType stub at +0x4, ret compared; c4fa840 precedent);
GetDeny stub writes the sprite pointer THROUGH the &pSprite stack
slot ('writes': [(2, [pobj])], machine write-through mechanic,
c4fe2e0 precedent); ret scripts drive the retry loop.  The pobj
block triples as the chitin (m_pObjectGame 0x1C54 seam) AND the
sprite object (vptr at +0, m_bEscapingArea write lands at +0x5321 --
block sized 0x5400 to cover both, pool stays under its 0x8000
assert).  chitin seam -- ours' real GetObjectGame/GetObjectArray run
natively over [chitin + m_pObjectGame] = game + (0x372C - live
m_cObjectArray) so ours' deny receiver matches the exe's (c4f9590
pad precedent).  m_sourceId is never read in Run (wire format only)
-- preseeded, state-stable.
"""
from pathlib import Path
import struct

CASE = {
    'name': 'CMessageStopEscapeArea::Run',
    'short': 'deny loop -> sprite gate -> m_bEscapingArea clear -> '
             'ReleaseDeny on success only',
    'exe': 0x4FF8D0,
    'ours': 'CMessageStopEscapeArea::Run',
    'convention': 'thiscall',
    'this_class': 'CMessageStopEscapeArea',
    'this_size': 0xC,
    'members': ('m_targetId', 'm_sourceId'),
    'field_mapped': True,
    'extra': {
        'gd_orig': 0x599C70,
        'gd_ours': ('map',
                    '?GetDeny@CGameObjectArray@@QAEEHEPAPAVCGameObject@@I@Z'),
        'rd_orig': 0x59A010,
        'rd_ours': ('map', '?ReleaseDeny@CGameObjectArray@@QAEEHEI@Z'),
        'chitin_orig': 0x8CF6DC,
        'chitin_ours': ('map', '?g_pBaldurChitin@@3PAVCBaldurChitin@@A'),
    },
    'strings': [],
    'returns': 'void',
    'sets': ['full-path', 'non-sprite', 'deny-miss', 'deny-retry',
             'deny-denied', 'extreme-members'],
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, STUB_PAGE, Machine, blk_alloc

    BLK_PTR[0] = BLK_LO

    GTOT = STUB_PAGE + 0x100            # sprite vtable +0x04 GetObjectType

    this = blk_alloc(0xC)
    pobj = blk_alloc(0x5400)            # chitin + game + sprite (0x5321 write)
    sprvt = blk_alloc(0x10)             # sprite vtable (slot 1 GetObjectType)
    game = blk_alloc(0x10)              # fictive CInfGame (receiver only)

    m = Machine(side, pe, addrs[side], 'thiscall', this, CASE['this_size'],
                [])
    off = ctx['off'][side]

    # Per-image layout seam (exe frozen; ours live from the PDB so a
    # main layout change can not rot the fixture).  c4f9590 precedent.
    EXE_ARRAY_OFF = 0x372C              # CInfGame m_cObjectArray
    EXE_GAME_IN_CHITIN = 0x1C54         # CBaldurChitin m_pObjectGame
    if side == 'ours':
        import layout
        pdb = Path(pe.path).with_suffix('.pdb')
        game_in_chitin = (layout.our_offsets(pdb, 'CBaldurChitin')
                          ['m_pObjectGame'][0])
        array_off = (layout.our_offsets(pdb, 'CInfGame')
                     ['m_cObjectArray'][0])
        game_pad = EXE_ARRAY_OFF - array_off
    else:
        game_in_chitin = EXE_GAME_IN_CHITIN
        game_pad = 0

    # Message blob = `this`: vt dummy, m_targetId +4, m_sourceId +8.
    m.uc.mem_write(this + 0x0, struct.pack('<I', 0))
    m.set_this(off['m_targetId'], struct.pack('<I', inp['tid']))
    m.set_this(off['m_sourceId'], struct.pack('<I', inp['sid']))

    # Fake sprite: vtable (GetObjectType stub at +0x4).
    m.uc.mem_write(pobj, struct.pack('<I', sprvt))
    m.uc.mem_write(sprvt + 0x04, struct.pack('<I', GTOT))

    # Chitin seam: [chitin cell] = pobj; m_pObjectGame -> the game
    # object placed so ours' GetDeny/ReleaseDeny receiver equals the
    # exe's game+0x372C.
    m.uc.mem_write(addrs['chitin_' + side], struct.pack('<I', pobj))
    m.uc.mem_write(pobj + game_in_chitin,
                   struct.pack('<I', game + game_pad))

    gd = {'name': 'CGameObjectArray::GetDeny', 'kind': 'code',
          'addr': addrs['gd_' + side], 'conv': 'thiscall',
          'nargs': 4, 'pop': 16,
          'arg_masks': [None, None, 0xFF, 0, None]}
    if inp['deny'] == 'miss':
        gd['default'] = {'ret': 2}
    else:
        gd['default'] = {'writes': [(2, [pobj])], 'ret': 0}
        if inp['deny'] == 'retry':
            gd['rets'] = [4, 4]
        elif inp['deny'] == 'denied':
            gd['rets'] = [4, 5]
    m.add_stub(gd)

    m.add_stub({'name': 'CGameObjectArray::ReleaseDeny', 'kind': 'code',
                'addr': addrs['rd_' + side], 'conv': 'thiscall',
                'nargs': 3, 'pop': 12, 'default': {'ret': 0},
                'arg_masks': [None, None, 0xFF, None]})

    m.add_stub({'name': 'CGameObject::GetObjectType', 'kind': 'code',
                'addr': GTOT, 'conv': 'thiscall', 'nargs': 0, 'pop': 0,
                'arg_masks': [0], 'default': {'ret': inp['otype']}})

    return m


W = dict(tid=0x1234, sid=0x55667788, otype=0x31, deny='hit')

SETS = {
    # Deny hit on first try, sprite object: m_bEscapingArea = FALSE at
    # sprite+0x5321 + ReleaseDeny.
    'full-path': dict(W),
    # GetObjectType != TYPE_SPRITE: straight to ReleaseDeny, no
    # m_bEscapingArea write.
    'non-sprite': dict(W, otype=0x30),
    # GetDeny returns the miss status (2): single call, no release,
    # no write.
    'deny-miss': dict(W, deny='miss'),
    # SHARED twice then SUCCESS: two loop rounds, then the full path.
    'deny-retry': dict(W, deny='retry'),
    # SHARED then DENIED then SUCCESS: both retry gates exercised.
    'deny-denied': dict(W, deny='denied'),
    # Extreme member width: m_targetId full dword -- raw arg compare.
    'extreme-members': dict(W, tid=0xFFFFFFFF),
}
