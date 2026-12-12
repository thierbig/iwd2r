"""0x4FD0E0 CMessageDoorOpen::UnmarshalMessage(BYTE* pData, DWORD dwSize).

    UTIL_ASSERT(pData != NULL);                      (never fires here)
    cnt = SPEC_MSG_HEADER_LENGTH                     (exe loads [0x85E670]==3)
    pid1 = *(int*)(pData + 3);   oid1 = *(int*)(pData + 7);
    if (!game->remoteObjectArray.Find(pid1, oid1, &local1))
        m_targetId = INVALID_INDEX;                  (this +4)
        return FALSE;                                (other members poisoned)
    m_targetId = local1;
    pid2 = *(int*)(pData + 0xB); oid2 = *(int*)(pData + 0xF);
    if (game->remoteObjectArray.Find(pid2, oid2, &local2) == TRUE)
        m_sourceId = local2;                         (this +8)
    else
        m_sourceId = INVALID_INDEX;
    m_bOpen = *(BYTE*)(pData + 0x13);                (this +0xC, ONE byte)
    UTIL_ASSERT(cnt == dwSize);                      (never fires here:
                                                     dwSize is always 20)
    return TRUE;

Shape, verified instruction-by-instruction on the exe listing: 4-push
frame, pData at [esp+0x14] (edi), dwSize at [esp+0x18]; the NULL assert
calls 0x780C00 (line 9293); cnt comes from image static [0x85E670] --
read NATIVELY from the mapped image, never planted (asserted == 3 below,
c438560 pattern); INVALID_INDEX comes from image static [0x851878] --
also native (asserted == 0xFFFFFFFF), so the exe's miss-tail store of
[ebx+4]/[ebx+8] carries 0xFFFFFFFF and ours' INVALID_INDEX == -1 store
compares by value.  Ours' image-side equivalents are NOT asserted:
SPEC_MSG_HEADER_LENGTH is behaviorally pinned because a wrong length
would move ours' wire reads (pid/oid Find args, the +0x13 open flag)
and DIFF against the exe, and INVALID_INDEX by the miss-tail write
value; the final cnt == dwSize assert is unreachable in every set
(dwSize == 20 == 3+4+4+4+4+1, the exact wire length).

One stub serves BOTH Find calls: 'rets' scripts the per-call hit/miss
sequence and 'rets_writes' the per-call out-param (c5006c0 precedent);
a miss return makes the caller ignore the written local, so the write
may apply on every call harmlessly.  Find is RECORDED with no masks --
receiver, (pid, oid) pairs and the &local slot compare raw, so a wrong
read offset or a wrong receiver folds DIFFs immediately.  The &local
slot aliases the saved pData argument slot on the exe ([esp+0x14], ebp)
-- the stub's out-write lands on the stack lane (dropped from compare)
and the hit path reads the value back through m_targetId/m_sourceId,
whose this-lane writes ARE compared.

GetObjectGame/GetRemoteObjectArray run INLINE on both sides (exe
[0x8CF6DC]+0x1C54 then lea ecx,[edx+0x375a]; ours compiled the in-class
one-liners inline -- c4fc390 precedent) -- the game pointer is planted
per side as rarray - <per-side m_cRemoteObjectArray offset> so both
receivers fold to the SAME absolute address and Find's receiver
compares raw.  UtilAssert is noreturn on both sides and unreachable.

No CString / CList node-pool traffic on either side -- the parked
mfc_list rewrite is out of scope.

Expected verdict EQUAL on every set: the this-lane write sequence is
exactly (m_targetId, m_sourceId?, m_bOpen byte) per the set's Find
script, the call stream is [Find] on the early miss and [Find, Find]
otherwise, and the u32 return is FALSE only on the first miss.
"""

import struct
from pathlib import Path

# exe side: listing constants.  ours side: resolved live from the build's
# PDB in build() (c4fc390 pattern -- never literals).
CHITIN_GAME = 0x1C54     # CBaldurChitin::m_pObjectGame (both sides today)
GAME_RARRAY_ORIG = 0x375A  # exe: embedded CGameRemoteObjectArray
EXE_SPEC_LEN = 0x85E670  # CNetwork::SPEC_MSG_HEADER_LENGTH image static
EXE_INVAL_IDX = 0x851878  # CGameObjectArray::INVALID_INDEX image static

CASE = {
    'name': 'CMessageDoorOpen::UnmarshalMessage',
    'short': 'DoorOpen::Unmarshal: two remote-object Find resolutions '
             'then the one-byte open flag',
    'exe': 0x4FD0E0,
    'ours': 'CMessageDoorOpen::UnmarshalMessage',
    'convention': 'thiscall',
    'this_class': 'CMessageDoorOpen',
    'this_size': 0x10,           # vtable + target + source + BOOLEAN(+pad)
    'members': ('m_targetId', 'm_sourceId', 'm_bOpen'),
    'field_mapped': True,
    'extra': {
        'chitin_orig': 0x8CF6DC,          # g_pBaldurChitin
        'chitin_ours': ('map', '?g_pBaldurChitin@@3PAVCBaldurChitin@@A'),
        'find_orig': 0x59B300,
        'find_ours': ('map', '?Find@CGameRemoteObjectArray@@QAEHIHAAH@Z'),
        'assert_orig': 0x780C00,
        'assert_ours': ('map', '?UtilAssert@CUtil@@SAXHPBD00@Z'),
    },
    'returns': 'u32',            # BOOL: xor eax,eax on the miss / mov eax,1
}

W = dict(pid1=0x101, oid1=0x201, pid2=0x102, oid2=0x202, open=1,
         local1=0x777, local2=0x888, ret1=1, ret2=1)
SET_WIRE = 20                            # 3 + 4 + 4 + 4 + 4 + 1

SETS = {
    # both Find calls hit: m_targetId=local1, m_sourceId=local2, open=1
    'both-hit':     dict(W),
    # first Find misses: m_targetId=INVALID_INDEX, early FALSE -- only one
    # Find call, m_sourceId/m_bOpen keep their poison
    'first-miss':   dict(W, ret1=0, ret2=0, local1=0x111, local2=0x222),
    # second Find misses: m_targetId=local1, m_sourceId=INVALID_INDEX,
    # open flag still stored, TRUE
    'second-miss':  dict(W, ret2=0, local2=0x333),
    # wire-edge ids (max/min ints) with open=0
    'ids-extremes': dict(W, pid1=0x7FFFFFFF, oid1=-0x80000000, pid2=-1,
                         oid2=0x7F000001, local1=-2, local2=0x7FFFFFFF,
                         open=0),
    # full-width open byte: the one-byte store must carry 0xFF
    'open-byte-ff': dict(W, open=0xFF),
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO                    # same block addresses both sides
    pack = struct.pack

    this = blk_alloc(max(CASE['this_size'], ctx.get('our_end') or 0))
    pdata = blk_alloc(0x20)                # 3-byte header + wire + slack
    dwsize = blk_alloc(4)
    chitin = blk_alloc(0x1C58)             # spans m_pObjectGame 0x1C54
    game = blk_alloc(0x3900)               # one base, receiver carved per side
    rarray = game + 0x3800                 # fixed both sides

    game_rarray = GAME_RARRAY_ORIG         # exe: listing constant
    if side == 'ours':
        import layout
        pdb = Path(pe.path).with_suffix('.pdb')
        off = ctx['off'][side]
        bc = layout.our_offsets(pdb, 'CBaldurChitin')
        assert bc['m_pObjectGame'][0] == CHITIN_GAME, 'm_pObjectGame'
        game_rarray = layout.our_offsets(
            pdb, 'CInfGame')['m_cRemoteObjectArray'][0]
        # exe listing: mov [ebx+4] / mov [ebx+8] / mov byte [ebx+0xc]
        assert off['m_targetId'] == 4, 'm_targetId'
        assert off['m_sourceId'] == 8, 'm_sourceId'
        assert off['m_bOpen'] == 0xC, 'm_bOpen'
    game_side = rarray - game_rarray       # receiver folds back to rarray
    off = ctx['off'][side]

    m = Machine(side, pe, addrs[side], 'thiscall', this, CASE['this_size'],
                [('pData', pdata, 0x20, 'ref'), ('dwSize', dwsize, 4, 'val')])
    m.set_arg('dwSize', 0, pack('<I', SET_WIRE))

    # exe-side image statics are read natively by the body -- assert the
    # values the listing semantics depend on, never plant them.
    if side == 'orig':
        spec = struct.unpack('<I', m.uc.mem_read(EXE_SPEC_LEN, 4))[0]
        assert spec == 3, 'SPEC_MSG_HEADER_LENGTH [0x85e670] == 3'
        inval = struct.unpack('<I', m.uc.mem_read(EXE_INVAL_IDX, 4))[0]
        assert inval == 0xFFFFFFFF, 'INVALID_INDEX [0x851878] == -1'

    # poison every member the body may fail to write
    m.set_this(off['m_targetId'], pack('<I', 0xDEADBEEF))
    m.set_this(off['m_sourceId'], pack('<I', 0xFEEDFACE))
    m.set_this(off['m_bOpen'], pack('<B', 0x99))

    # wire: 3-byte SPEC header, two (pid, oid) int pairs, open byte
    m.uc.mem_write(pdata + 0, b'\xC7\xC6\xC5')          # header, skipped
    m.uc.mem_write(pdata + 3, pack('<i', inp['pid1']))
    m.uc.mem_write(pdata + 7, pack('<i', inp['oid1']))
    m.uc.mem_write(pdata + 0xB, pack('<i', inp['pid2']))
    m.uc.mem_write(pdata + 0xF, pack('<i', inp['oid2']))
    m.uc.mem_write(pdata + 0x13, pack('<B', inp['open']))

    m.uc.mem_write(chitin + CHITIN_GAME, pack('<I', game_side))
    m.uc.mem_write(addrs['chitin_' + side], pack('<I', chitin))

    # THE observable: recorded both sides, per-call hit/miss scripted.
    m.add_stub({'name': 'CGameRemoteObjectArray::Find', 'kind': 'code',
                'addr': addrs['find_' + side], 'conv': 'thiscall',
                'nargs': 3, 'pop': 12,
                'rets': [inp['ret1'], inp['ret2']],
                'rets_writes': [[(2, [inp['local1'] & 0xFFFFFFFF])],
                                [(2, [inp['local2'] & 0xFFFFFFFF])]]})
    # both asserts are unreachable in every set (dwSize == wire length);
    # noreturn keeps a fired assert a loud failure instead of a wrong pass
    m.add_stub({'name': 'CUtil::UtilAssert', 'kind': 'code',
                'addr': addrs['assert_' + side], 'conv': 'cdecl',
                'nargs': 4, 'pop': 0, 'noreturn': True})
    return m
