"""0x513E60 CMessageStartCombatMusic::Run().

exe (docs/evidence/513E60.md + annotation): retry loop over
g_pBaldurChitin[0x8cf6dc]->m_pObjectGame[+0x1c54]->objectArray[+0x372c]:
GetShare(m_targetId, THREAD_ASYNCH, &pObject, INFINITE), retry while
SHARED / DENIED, straight out otherwise (NO ReleaseShare).  On SUCCESS:
0x513ebd `mov ecx,[ecx+0x12]` -- GetArea() inlined, the area pointer
read at pObject+0x12; 0x513ec2 `mov ax, word ptr [esi+0xc]` -- m_slot
read as a 16-bit WORD (zero-extended); then `push 0x101f4; push eax;
call 0x479e80` CGameArea::PlaySong(area, slot, 0x101f4) and
ReleaseShare on the way out (both inside SUCCESS).

Ours (src/CMessage.cpp): pObject->GetArea()->PlaySong(m_slot, 0x10000 |
... | 0x04) -- the same flags mask (0x101f4).  Ours' GetArea is
declared out-of-line (src/CGameObject.h:82) so it may emit a call where
the exe inlined it: an ours-side stub (inline_ok) returns the same
`area` block, and the exe side reads the planted area pointer at
pObject+0x12 either way.  PlaySong takes SHORT slot
(src/CGameArea.h:230): the exe zero-extends the word it reads, ours
sign-extends the int member -- the 0xFFFF width mask on the slot stack
arg compares both at push width.  The share seam is the c513a50
game_shift pattern: the object array lands at the same absolute address
on both sides, so GetShare/ReleaseShare receivers compare raw.

Returns 'void' -- `virtual void Run()`: EAX is not part of the
contract.
"""

import struct
from pathlib import Path

CHITIN_GAME_ORIG = 0x1C54   # -> CInfGame* (exe constant)
GAME_ARRAY_ORIG = 0x372C    # embedded CGameObjectArray (exe constant)
POBJ_AREA = 0x12            # GetArea() inlined: *(pObject+0x12)
EXE_PLAYSONG = 0x479E80     # CGameArea::PlaySong (direct call)
PLAYSONG_FLAGS = 0x101F4    # 0x10000|0x100|0x80|0x40|0x20|0x10|0x04

CASE = {
    'name': 'CMessageStartCombatMusic::Run',
    'short': 'MessageStartCombatMusic::Run',
    'exe': 0x513E60,
    'ours': 'CMessageStartCombatMusic::Run',
    'convention': 'thiscall',
    'this_class': 'CMessageStartCombatMusic',
    'this_size': 0x10,                      # vptr + base ids + m_slot
    'members': ('m_targetId', 'm_slot'),
    'field_mapped': True,
    'extra': {'chitin_orig': 0x8CF6DC,
              'chitin_ours': ('map', '?g_pBaldurChitin@@3PAVCBaldurChitin@@A'),
              'rc_shr_orig': 0x851870,
              'rc_shr_ours': ('map', '?SHARED@CGameObjectArray@@2EB'),
              'rc_den_orig': 0x851871,
              'rc_den_ours': ('map', '?DENIED@CGameObjectArray@@2EB'),
              'getshare_orig': 0x599A50,
              'getshare_ours': ('map',
                                '?GetShare@CGameObjectArray@@QAEEHEPAPAVCGameObject@@I@Z'),
              'releaseshare_orig': 0x599E70,
              'releaseshare_ours': ('map',
                                    '?ReleaseShare@CGameObjectArray@@QAEEHEI@Z'),
              'playsong_orig': EXE_PLAYSONG,
              'playsong_ours': ('map', '?PlaySong@CGameArea@@QAEXFI@Z'),
              'getarea_ours': ('map',
                               '?GetArea@CGameObject@@QAEPAVCGameArea@@XZ')},
    'returns': 'void',
}

W = dict(tgt=0x1234, slot=0x51, rcs=('SHARED', 'DENIED', 'SUCCESS'))

SETS = {
    # full retry loop, then area/slot/flags land in PlaySong and the
    # ReleaseShare closes out
    'share-retry': dict(W),
    # straight to SUCCESS; SHORT slot at its negative boundary (the
    # zero- vs sign-extension divergence the width mask folds)
    'success-direct': dict(W, rcs=('SUCCESS',), slot=-0x8000),
    # a non-success rc on the first GetShare: straight out, NO
    # PlaySong, NO ReleaseShare
    'fail-no-release': dict(W, rcs=(0x42,)),
    # one retry then through; different ids, positive SHORT boundary
    'fields-varied': dict(W, rcs=('DENIED', 'SUCCESS'), tgt=0x7F,
                          slot=0x7FFF),
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    if side == 'ours':
        import layout
        pdb = Path(pe.path).with_suffix('.pdb')
        chitin_game = layout.our_offsets(
            pdb, 'CBaldurChitin')['m_pObjectGame'][0]
        game_array = layout.our_offsets(
            pdb, 'CInfGame')['m_cObjectArray'][0]
        game_shift = GAME_ARRAY_ORIG - game_array
    else:
        chitin_game, game_array = CHITIN_GAME_ORIG, GAME_ARRAY_ORIG
        game_shift = 0
    BLK_PTR[0] = BLK_LO
    this = blk_alloc(0x10)
    ppdata = blk_alloc(0x40)                 # unused here, kept for shape
    chitin = blk_alloc(0x1C58)
    game = blk_alloc(0x3900)                 # one base, carved per side
    pobj = blk_alloc(0x78)                   # CGameObject: +0x12 area ptr
    area = blk_alloc(0x40)
    game_side = game + game_shift
    m = Machine(side, pe, addrs[side], 'thiscall', this, 0x10, [])

    off = ctx['off'][side]
    if side == 'orig':
        assert off['m_targetId'] == 4
        assert off['m_slot'] == 0xC
    m.set_this(off['m_targetId'], struct.pack('<i', inp['tgt']))
    m.set_this(off['m_slot'], struct.pack('<i', inp['slot']))

    # chitin -> game seam (c513a50 pattern); the array lands at the same
    # absolute address both sides (game_shift)
    m.uc.mem_write(chitin + chitin_game, struct.pack('<I', game_side))
    m.uc.mem_write(addrs['chitin_' + side], struct.pack('<I', chitin))

    # the object GetShare hands back: area pointer planted at +0x12 for
    # the exe's inlined GetArea; ours' stub returns the same block
    m.uc.mem_write(pobj + POBJ_AREA, struct.pack('<I', area))

    rc_shr = addrs['rc_shr_' + side]
    rc_den = addrs['rc_den_' + side]
    rc = {'SUCCESS': 0, 'SHARED': m.uc.mem_read(rc_shr, 1)[0],
          'DENIED': m.uc.mem_read(rc_den, 1)[0]}
    if side == 'orig':
        assert rc['SHARED'] == 4 and rc['DENIED'] == 5
    rcs = list(inp['rcs'])
    rets = [rc.get(r, r) if isinstance(r, str) else r for r in rcs]
    rets_writes = [[(2, [pobj])] if r == 'SUCCESS' else [] for r in rcs]

    m.add_stub({'name': 'CGameObjectArray::GetShare', 'kind': 'code',
                'addr': addrs['getshare_' + side], 'conv': 'thiscall',
                'nargs': 4, 'pop': 16,
                'arg_masks': [None, None, 0xFF, None, None],
                'rets': rets, 'rets_writes': rets_writes})
    m.add_stub({'name': 'CGameObjectArray::ReleaseShare', 'kind': 'code',
                'addr': addrs['releaseshare_' + side], 'conv': 'thiscall',
                'nargs': 3, 'pop': 12,
                'arg_masks': [None, None, 0xFF, None],
                'default': {'ret': 0}})
    # ours only: the exe inlined GetArea as *(pObject+0x12); if ours'
    # build also inlines it the stub never fires and the planted
    # pointer serves instead
    if side == 'ours':
        m.add_stub({'name': 'CGameObject::GetArea', 'kind': 'code',
                    'addr': addrs['getarea_ours'], 'conv': 'thiscall',
                    'nargs': 0, 'pop': 0, 'arg_masks': [None],
                    'rets': [area], 'inline_ok': True})
    # the music arm: receiver = area block (same address both sides),
    # slot is SHORT -- masked at push width, flags compared raw; void
    # return, not part of the contract
    m.add_stub({'name': 'CGameArea::PlaySong', 'kind': 'code',
                'addr': addrs['playsong_' + side], 'conv': 'thiscall',
                'nargs': 2, 'pop': 8,
                'arg_masks': [None, 0xFFFF, None],
                'default': {'ret': 0}})
    return m
