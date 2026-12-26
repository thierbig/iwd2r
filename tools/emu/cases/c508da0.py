"""0x508DA0 CMessageMoveGlobal::MarshalMessage(BYTE** pData, DWORD* dwSize) -> void.

Shape clone of c5086D0 (SetSequence::Marshal) plus the m_sArea
CString wire byte.  Exe (docs/evidence/508DA0.md):

    UTIL_ASSERT(pData && dwSize)                     (never fires)
    GetShare(m_targetId, 0, &obj, -1)                retry loop on 4/5
    if (rc) { *dwSize = 0; return; }                 early out, NO ReleaseShare
    locals = obj+0x62 (m_remotePlayerID), obj+0x66 (m_remoteObjectID)
    ReleaseShare(m_targetId, 0, -1)
    len = *(BYTE*)(*(this+0xC) - 8)                  m_sArea header length
    *dwSize = len + 0x11                             (4+4+1+8)
    [wire] +0/+4 = remote IDs, +8 = len BYTE,
    +9..+9+len = m_sArea chars (rep movsd+movsb INLINED -- ours calls the
    imported memcpy through its IAT, reads the same planted rdata),
    +9+len = m_ptStart.x, +0xD+len = m_ptStart.y
    UTIL_ASSERT(cnt == *dwSize)                      (never fires)

The CString m_sArea needs NO stubs: exe inlines the header read, ours
real-calls compat GetLength / operator LPCTSTR, which read the same
planted rblk (len dword at rdata-8, chars at rdata).  Same absolute
game+0x372C GetShare receiver both sides (ours' m_cObjectArray resolved
live from the PDB; identical in practice).  Flag slot masked at BYTE
width; the wire lands inside the 'ref'-arg ppData block so every wire
byte is compared; *dwSize sentinel 0xEEEEEEEE proves the overwrite.

Sets flip: GetShare result codes (SUCCESS/SHARED/DENIED/miss), the
shared-object remote IDs, the m_sArea seed (empty / 256-char BYTE
truncation), and the trailing m_ptStart dwords.

Expected verdicts: all sets EQUAL.
"""

import struct
from pathlib import Path

# exe side: frozen.  ours side: resolved live from the build's PDB.
CHITIN_GAME_ORIG = 0x1C54   # -> CInfGame*
GAME_ARRAY_ORIG = 0x372C    # embedded CGameObjectArray (exe constant)
POBJ_PLAYER = {'orig': 0x62, 'ours': 0x62}
POBJ_OBJECT = {'orig': 0x66, 'ours': 0x66}

CASE = {
    'name': 'CMessageMoveGlobal::MarshalMessage',
    'short': 'MoveGlobal::Marshal',
    'exe': 0x508DA0,
    'ours': 'CMessageMoveGlobal::MarshalMessage',
    'convention': 'thiscall',
    'this_class': 'CMessageMoveGlobal',
    'this_size': 0x18,          # CMessage 0xC + CString 4 + CPoint 8
    'members': ('m_targetId', 'm_sArea', 'm_ptStart'),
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
              'assert_ours': ('map', '?UtilAssert@CUtil@@SAXHPBD00@Z'),
              'memcpyiat_ours': ('import', 'memcpy')},
    'returns': 'void',
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_PTR, BLK_LO, Machine, blk_alloc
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
    area = inp['name']
    buf_need = 8 + 0x11 + len(area)
    this = blk_alloc(0x18)
    ppdata = blk_alloc(max(0x40, buf_need))  # *pData -> ppdata+8: the wire
    dwsize = blk_alloc(4)                    # lands inside the 'ref' block
    chitin = blk_alloc(0x1C58)
    game = blk_alloc(0x3900)
    pobj = blk_alloc(0x78)                   # m_remote*ID at +0x62/+0x66
    rblk = blk_alloc(8 + len(area))          # fake CString data: len at -8
    rdata = rblk + 8
    game_side = game + game_shift
    m = Machine(side, pe, addrs[side], 'thiscall', this, 0x18,
                [('ppData', ppdata, max(0x40, buf_need), 'ref'),
                 ('dwSize', dwsize, 4, 'ref')])
    off = ctx['off'][side]
    if side == 'orig':
        assert off['m_targetId'] == 0x4
        assert off['m_sArea'] == 0xC and off['m_ptStart'] == 0x10
    m.set_this(off['m_targetId'], struct.pack('<i', inp['targetId']))
    m.set_this(off['m_sArea'], struct.pack('<I', rdata))
    m.set_this(off['m_ptStart'], struct.pack('<ii', *inp['pt']))
    m.uc.mem_write(ppdata, struct.pack('<I', ppdata + 8))
    m.uc.mem_write(dwsize, struct.pack('<I', 0xEEEEEEEE))
    m.uc.mem_write(rblk, struct.pack('<I', len(area)))
    m.uc.mem_write(rdata, area.encode('latin-1'))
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
                'arg_masks': [None, None, 0xFF, None]})  # BYTE flag (arg 1)
    m.add_stub({'name': 'CUtil::UtilAssert', 'kind': 'code',
                'addr': addrs['assert_' + side], 'conv': 'cdecl',
                'nargs': 4, 'pop': 0, 'noreturn': True})
    if side == 'ours':   # rep movsd+movsb in exe; ours imports CRT memcpy
        m.add_stub({'name': 'memcpy', 'kind': 'iat',
                    'addr': addrs['memcpyiat_ours'], 'conv': 'cdecl',
                    'nargs': 3, 'pop': 0, 'action': 'copy',
                    'inline_ok': True})
    return m


SETS = {
    # The names have a zero length byte: the exe sends the CString object's
    # bytes where ours sends the characters, on purpose (see the source).
    # full success: wire = pid, oid, len byte, pt.x, pt.y
    'set1-full-wire': dict(targetId=0x1234, name='',
                           hit=True, retry=0, pid=0xAAAA, oid=0x3333,
                           pt=(100, -200)),
    # GetShare misses: *dwSize = 0, no ReleaseShare, no wire writes
    'set2-share-miss': dict(targetId=0x1234, name='',
                            hit=False, retry=0, pid=0xAAAA, oid=0x3333,
                            pt=(100, -200)),
    # DENIED once, then SUCCESS: the first loop condition
    'set3-retry-denied': dict(targetId=-2, name='',
                              hit=True, retry=5, pid=0xBBBB, oid=0x4444,
                              pt=(7, 8)),
    # SHARED once, then SUCCESS: the outer loop condition
    'set4-retry-shared': dict(targetId=-2, name='',
                              hit=True, retry=4, pid=0xBBBB, oid=0x4444,
                              pt=(7, 8)),
    # 256-char area: both sides truncate the length to BYTE (0)
    'set5-byte-truncation': dict(targetId=0x99, name='A' * 256,
                                 hit=True, retry=0, pid=0xAAAA, oid=0x3333,
                                 pt=(-1, 0x7FFFFFFF)),
}
