"""0x507CF0 CMessageSetNumTimesTalkedTo::MarshalMessage(BYTE**, DWORD*).

    UTIL_ASSERT(pData && dwSize);                    (0x49f8, never fires)
    do { rc = GetShare(m_targetId, flag, &pObj, INFINITE); }
    while (rc == SHARED || rc == DENIED);            (m_targetId [ecx+4],
                                                      retry head)
    if (rc != SUCCESS) { *dwSize = 0; return; }      early out, NO ReleaseShare
    pid = pObj->m_remotePlayerID;                    (+0x62, both layouts)
    oid = pObj->m_remoteObjectID;                    (+0x66)
    ReleaseShare(m_targetId, flag, INFINITE);        (inside the SUCCESS branch,
                                                      BEFORE the size store)
    *dwSize = 0xC;                                   (4 + 4 + 4)
    UTIL_ASSERT(*dwSize <= STATICBUFFERSIZE);        (0x4a0d vs DAT_008abe0c
                                                      0x4000, never fires)
    (*pData)[0..4)   = pid;                          wire = pid, oid, times
    (*pData)[4..8)   = oid;
    (*pData)[8..0xC) = m_nNumTimesTalkedTo;          (this+0xC, LONG)
    UTIL_ASSERT(cnt == *dwSize);                     (0x4a24, never fires)

The c506DD0 (SetInCutScene::Marshal) shape verbatim -- the minimal member of
the Marshal family -- with the third wire dword swapped from m_status to
m_nNumTimesTalkedTo (LONG at this+0xC in both headers).  Same GetShare
scripting via 'rets'/'rets_writes': the miss arm returns from the exe and
reaches ours' `else { *dwSize = 0; }` tail -- identical observable behavior.

Both sides inline the getter chain ([chitin+0x1C54]+array): the exe steps
+0x372C, ours' rebuild +0x36DC (offsets resolve live from the build's PDB
in build()); the seeding store puts game+game_shift at chitin+0x1C54 so both
sides hand GetShare the same absolute game+0x372C receiver and its recorded
`this` is a real compared value.  The flag slot is masked at BYTE width
(exe literal 0 vs ours' THREAD_ASYNCH static -- each side reads its own
image).

Returns 'void' -- `virtual void MarshalMessage(BYTE**, DWORD*)`; EAX is not
part of the contract.
"""

import struct
from pathlib import Path

# exe side: the frozen binary's own offsets (same seeds as c506DD0).  ours
# side: resolved live from the build's PDB in build() (c467a80 pattern).
CHITIN_GAME_ORIG = 0x1C54   # -> CInfGame*
GAME_ARRAY_ORIG = 0x372C    # embedded CGameObjectArray (exe constant)
POBJ_PLAYER = {'orig': 0x62, 'ours': 0x62}
POBJ_OBJECT = {'orig': 0x66, 'ours': 0x66}

CASE = {
    'name': 'CMessageSetNumTimesTalkedTo::MarshalMessage',
    'short': 'NumTimesTalkedTo::Marshal',
    'exe': 0x507CF0,
    'ours': 'CMessageSetNumTimesTalkedTo::MarshalMessage',
    'convention': 'thiscall',
    'this_class': 'CMessageSetNumTimesTalkedTo',
    'this_size': 0x10,                      # CMessage 0xC + LONG m_nNumTimes...
    'members': ('m_targetId', 'm_nNumTimesTalkedTo'),
    'field_mapped': True,
    'extra': {'chitin_orig': 0x8CF6DC,
              'chitin_ours': ('map', '?g_pBaldurChitin@@3PAVCBaldurChitin@@A'),
              'getshare_orig': 0x599A50,
              'getshare_ours': ('map',
                                '?GetShare@CGameObjectArray@@QAEEHEPAPAVCGameObject@@I@Z'),
              'releaseshare_orig': 0x599E70,
              'releaseshare_ours': ('map',
                                    '?ReleaseShare@CGameObjectArray@@QAEEHEI@Z'),
              'assert_orig': 0x780C00,
              'assert_ours': ('map', '?UtilAssert@CUtil@@SAXHPBD00@Z')},
    'returns': 'void',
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
    ppdata = blk_alloc(0x40)                 # *pData -> ppdata+8: the 12-byte
    dwsize = blk_alloc(4)                    # wire lands inside this block
    chitin = blk_alloc(0x1C58)
    game = blk_alloc(0x3900)
    pobj = blk_alloc(0x78)                   # m_remote*ID at +0x62/+0x66
    game_side = game + game_shift
    m = Machine(side, pe, addrs[side], 'thiscall', this, 0x10,
                [('ppData', ppdata, 0x40, 'ref'),
                 ('dwSize', dwsize, 4, 'ref')])
    off = ctx['off'][side]
    if side == 'orig':
        assert off['m_targetId'] == 0x4
        assert off['m_nNumTimesTalkedTo'] == 0xC
    m.set_this(off['m_targetId'], struct.pack('<i', inp['targetId']))
    m.set_this(off['m_nNumTimesTalkedTo'], struct.pack('<i', inp['times']))
    m.uc.mem_write(ppdata, struct.pack('<I', ppdata + 8))
    m.uc.mem_write(dwsize, struct.pack('<I', 0xEEEEEEEE))
    m.uc.mem_write(chitin + chitin_game, struct.pack('<I', game_side))
    m.uc.mem_write(pobj + POBJ_PLAYER[side], struct.pack('<i', inp['pid']))
    m.uc.mem_write(pobj + POBJ_OBJECT[side], struct.pack('<i', inp['oid']))
    m.uc.mem_write(addrs['chitin_' + side], struct.pack('<I', chitin))

    gs = {'name': 'CGameObjectArray::GetShare', 'kind': 'code',
          'addr': addrs['getshare_' + side], 'conv': 'thiscall',
          'nargs': 4, 'pop': 16, 'default': {},
          'arg_masks': [None, None, 0xFF, None, None]}   # BYTE flag (arg 1)
    hit = [(2, [pobj])] if inp['hit'] else []
    if inp['retry']:
        # DENIED/SHARED once (no out-param write), then scripted SUCCESS.
        gs['rets'] = [inp['retry'], 0]
        gs['rets_writes'] = [[], hit]
    else:
        gs['rets'] = [0 if inp['hit'] else 2]
        gs['rets_writes'] = [hit]
    m.add_stub(gs)
    m.add_stub({'name': 'CGameObjectArray::ReleaseShare', 'kind': 'code',
                'addr': addrs['releaseshare_' + side], 'conv': 'thiscall',
                'nargs': 3, 'pop': 12, 'default': {'ret': 0},
                'arg_masks': [None, None, 0xFF, None]})   # BYTE flag (arg 1)
    m.add_stub({'name': 'CUtil::UtilAssert', 'kind': 'code',
                'addr': addrs['assert_' + side], 'conv': 'cdecl',
                'nargs': 4, 'pop': 0, 'noreturn': True})
    return m


SETS = {
    # full success: 12-byte wire = pid, oid, times
    'set1-full-wire': dict(targetId=0x1234, times=5,
                           hit=True, retry=0, pid=0xAAAA, oid=0x3333),
    # GetShare misses: *dwSize = 0, no ReleaseShare, no wire writes
    'set2-share-miss': dict(targetId=0x1234, times=5,
                            hit=False, retry=0, pid=0xAAAA, oid=0x3333),
    # DENIED once, then SUCCESS: exercises the first loop condition
    'set3-retry-denied': dict(targetId=-2, times=5,
                              hit=True, retry=5, pid=0xBBBB, oid=0x4444),
    # SHARED once, then SUCCESS: exercises the outer loop condition
    'set4-retry-shared': dict(targetId=-2, times=5,
                              hit=True, retry=4, pid=0xBBBB, oid=0x4444),
    # negative times value: the third wire dword flips vs set1
    'set5-negative-times': dict(targetId=0x99, times=-3,
                                hit=True, retry=0, pid=0xAAAA, oid=0x3333),
}
