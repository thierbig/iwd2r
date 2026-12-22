"""0x509060 CMessageMoveGlobal::Run().

    do {
        rc = game->objectArray.GetDeny(m_targetId, THREAD_ASYNCH,
                                       &pObject, INFINITE);
    } while (rc == SHARED || rc == DENIED);      (exe 0x50909d/0x5090aa
                                                  retry on [0x851870]/
                                                  [0x851871] = 4/5)
    if (rc == SUCCESS) {                          (exe 0x5090b4 vs
                                                   [0x85186c] = 0; the
                                                   miss arm returns with
                                                   NO ReleaseDeny)
        if (pObject->GetObjectType() == 0x31)     (vcall [vt+4] exe
                                                   0x5090bf, al==0x31)
            pObject->MoveGlobal(&m_sArea, &m_ptStart);
                                                  (exe 0x5090c6-0x5090d2:
                                                   lea [esi+0xc] / lea
                                                   [esi+0x10], ours
                                                   (const CString&,
                                                   const CPoint&))
        game->objectArray.ReleaseDeny(m_targetId, THREAD_ASYNCH,
                                      INFINITE);  (exe 0x5090d7-0x5090f7,
                                                   INSIDE the SUCCESS
                                                   branch but OUTSIDE
                                                   the type guard)
    }

The c508f30 shape minus the wire: Run() re-resolves the target by id via
GetDeny's deny loop, moves a sprite, releases.  The found object is a
planted fake (sblk -> vt -> STUB_PAGE+GT_VSTUB, c508d30 idiom; slot
parity enforced by firing -- a different ours-side GetObjectType slot
lands on an unmapped page and crashes the case).  GetObjectType stub
scripted rets [type]: 0x31 (TYPE_SPRITE) fires MoveGlobal on both sides,
0x02 skips it while ReleaseDeny still fires.  GetDeny scripted rets
[4,0]/[5,5,0] drive the retry loop; [1] (neither SHARED nor DENIED nor
SUCCESS) proves the early arm -- no MoveGlobal, no ReleaseDeny.

The object-array receiver sits at game+0x372C (exe) / game_side+0 (ours
resolved live from the PDB, c508da0 game_shift) so the unmasked GetDeny
`this` compares EQUAL.
"""

import struct
from pathlib import Path

# exe side: the frozen binary's own offsets (same seeds as c508da0).  ours
# side: resolved live from the build's PDB in build() (c467a80 pattern).
CHITIN_GAME_ORIG = 0x1C54   # -> CInfGame*
GAME_ARRAY_ORIG = 0x372C    # embedded object array (exe constant)
GT_VSTUB = 0x40             # GetType pocket on the shared STUB_PAGE

CASE = {
    'name': 'CMessageMoveGlobal::Run',
    'short': 'MoveGlobal::Run',
    'exe': 0x509060,
    'ours': 'CMessageMoveGlobal::Run',
    'convention': 'thiscall',
    'this_class': 'CMessageMoveGlobal',
    'this_size': 0x18,                      # CMessage 0xC + CString + CPoint
    'members': ('m_targetId', 'm_sArea', 'm_ptStart'),
    'field_mapped': True,
    'extra': {'chitin_orig': 0x8CF6DC,
              'chitin_ours': ('map', '?g_pBaldurChitin@@3PAVCBaldurChitin@@A'),
              'getdeny_orig': 0x599C70,
              'getdeny_ours': ('map',
                               '?GetDeny@CGameObjectArray@@'
                               'QAEEHEPAPAVCGameObject@@I@Z'),
              'releasedeny_orig': 0x59A010,
              'releasedeny_ours': ('map',
                                   '?ReleaseDeny@CGameObjectArray@@QAEEHEI@Z'),
              'moveglobal_orig': 0x74F6D0,
              'moveglobal_ours': ('map',
                                  '?MoveGlobal@CGameSprite@@'
                                  'QAEXABVCString@@ABVCPoint@@@Z')},
    'returns': 'void',
}


def build(side, inp, pe, addrs, ctx):
    from machine import (BLK_LO, BLK_PTR, STUB_PAGE, Machine, blk_alloc)
    if side == 'ours':
        import layout
        pdb = Path(pe.path).with_suffix('.pdb')
        chitin_game = layout.our_offsets(
            pdb, 'CBaldurChitin')['m_pObjectGame'][0]
        game_array = layout.our_offsets(pdb, 'CInfGame')['m_cObjectArray'][0]
    else:
        chitin_game, game_array = CHITIN_GAME_ORIG, GAME_ARRAY_ORIG
    BLK_PTR[0] = BLK_LO
    this = blk_alloc(0x18)
    sblk = blk_alloc(0x20)                  # the "found" CGameObject
    vt = blk_alloc(8)                       # fake vtable: slot +4 = GetType
    chitin = blk_alloc(0x1C58)
    game = blk_alloc(0x3900)                # one base, carved per side
    objarr = game + 0x3800                  # fixed both sides
    game_side = objarr - game_array
    m = Machine(side, pe, addrs[side], 'thiscall', this, 0x18, [])
    off = ctx['off'][side]
    if side == 'orig':
        assert off['m_targetId'] == 0x4
        assert off['m_sArea'] == 0xC
        assert off['m_ptStart'] == 0x10
    m.set_this(off['m_targetId'], struct.pack('<I', inp['target']))
    m.uc.mem_write(vt + 4, struct.pack('<I', STUB_PAGE + GT_VSTUB))
    m.uc.mem_write(sblk, struct.pack('<I', vt))      # planted fake object
    m.uc.mem_write(chitin + chitin_game, struct.pack('<I', game_side))
    m.uc.mem_write(addrs['chitin_' + side], struct.pack('<I', chitin))

    m.add_stub({'name': 'CGameObjectArray::GetDeny', 'kind': 'code',
                'addr': addrs['getdeny_' + side], 'conv': 'thiscall',
                'nargs': 4, 'pop': 16,
                'arg_masks': [None, None, 0xFF, None, None],
                'rets': inp['deny_rets'],
                # lockstep: one &pObject store per GetDeny call
                'rets_writes': [[(2, [sblk])] for _ in inp['deny_rets']]})
    m.add_stub({'name': 'CGameObjectArray::ReleaseDeny', 'kind': 'code',
                'addr': addrs['releasedeny_' + side], 'conv': 'thiscall',
                'nargs': 3, 'pop': 12,
                'arg_masks': [None, None, 0xFF, None]})
    m.add_stub({'name': 'CGameObject::GetObjectType (vcall)', 'kind': 'code',
                'addr': STUB_PAGE + GT_VSTUB, 'conv': 'thiscall',
                'nargs': 0, 'pop': 0, 'arg_masks': [None],
                'rets': [inp['type']]})
    m.add_stub({'name': 'CGameSprite::MoveGlobal', 'kind': 'code',
                'addr': addrs['moveglobal_' + side], 'conv': 'thiscall',
                'nargs': 2, 'pop': 8, 'arg_masks': [None, None, None]})
    return m


SETS = {
    # SUCCESS first try, sprite: MoveGlobal(&m_sArea, &m_ptStart) then
    # ReleaseDeny -- both stub receivers/args unmasked-compared
    'set1-sprite-move': dict(target=0x1234, deny_rets=[0], type=0x31),
    # SUCCESS, non-sprite: ReleaseDeny STILL fires (it sits outside the
    # type guard on both sides), MoveGlobal does not
    'set2-not-sprite': dict(target=0x1234, deny_rets=[0], type=0x02),
    # SHARED then SUCCESS: the deny loop retries (two GetDeny calls)
    'set3-shared-retry': dict(target=0x4321, deny_rets=[4, 0], type=0x31),
    # DENIED twice then SUCCESS: three calls
    'set4-denied-retry': dict(target=0x4321, deny_rets=[5, 5, 0],
                              type=0x31),
    # rc 1 (not SHARED/DENIED/SUCCESS): early arm -- no MoveGlobal, no
    # ReleaseDeny; m_targetId keeps its value (arg compare vs stub stream)
    'set5-no-success': dict(target=0x9876, deny_rets=[1], type=0x31),
}
