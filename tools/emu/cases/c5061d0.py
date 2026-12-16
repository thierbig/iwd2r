"""0x5061D0 CMessageSetDialogWait::UnmarshalMessage(BYTE* pData, DWORD dwSize).

    UTIL_ASSERT(pData != NULL);                      (never fires here)
    cnt   = CNetwork::SPEC_MSG_HEADER_LENGTH;        (image dword 3 at
                                                      0x85E670, own copy
                                                      per side)
    player    = *(int*)(pData + 3);                  (wire +cnt+0)
    remoteId  = *(int*)(pData + 7);                  (wire +cnt+4)
    if (game->remoteObjectArray.Find(player, remoteId, &local) != 1)
        return FALSE;                                (0x5062B5: no stores)
    m_targetId = local;                              (this +4)
    m_wait     = *(int*)(pData + 11);                (this +0xC, wire +cnt+8)
    waitPlayer   = *(int*)(pData + 15);              (wire +cnt+12)
    waitRemoteId = *(int*)(pData + 19);              (wire +cnt+16)
    if (Find(waitPlayer, waitRemoteId, &local) == 1)
        m_waitTarget = local;                        (this +0x10)
    else if (waitRemoteId == -1 && waitPlayer == 0)
        m_waitTarget = -1;                           (image default dword
                                                      0x851878 / ours -1,
                                                      both verified; exe
                                                      0x506287 mov
                                                      [ebp+0x10],eax --
                                                      an explicit store)
    else
        return FALSE;                                (non-sentinel pair
                                                      rejects the message)
    UTIL_ASSERT(dwSize == cnt);                      (cnt = 3 + 5*4 = 0x17;
                                                      mismatch -> UtilAssert
                                                      0x4366 then TRUE)
    return TRUE;

The counterpart of c506000 (the Marshal side of the same wire).  The exe
reads the header length from .data 0x85E670 (image value 3) and adds it to
every wire index (esi accumulates 3 + 5*4 = 0x17, which is what the final
`cmp esi,[esp+0x18]` checks against the dwSize ARG -- raw bytes
8b 35 70 e6 85 00 / 8b 04 3e verified); ours hardcodes the constant, so
each side plants its own cnt-derived reads identically.

Find is stubbed (c511f40's CGameRemoteObjectArray::Find idiom): the out
local is a stack slot on both sides and the stub writes the canned localId
through it; per-call rets/rets_writes drive the two dances independently.
The sentinel-pair arm (set3) exercises the exe's [0x851878] = 0xFFFFFFFF
default: m_waitTarget takes -1 via the explicit store at 0x506287
(mov [ebp+0x10],eax) -- a real store on both sides, not the sentinel.

The two reject arms (sets 4/5) leave this+0x10 at its planted sentinel --
only the return lane (FALSE) and the call list (one Find call, second
dance rejected) pin them.

Sets driving the dwSize mismatch (set7) halt BOTH sides at the noreturn
UtilAssert stub -- calls EQUAL up to the assert is the verdict surface;
the post-assert TRUE return is unreachable under the stub model, matching
how the harness treats every other assert-firing set.

Returns 'u32' -- `virtual BOOL UnmarshalMessage(BYTE*, DWORD)`
(src/CMessage.h): FALSE on target/wait reject, TRUE otherwise.
"""

import struct
from pathlib import Path

# exe side: the frozen binary's own offsets/constants.  ours side: resolved
# live from the build's PDB in build() (c511f40 pattern).
CHITIN_GAME_ORIG = 0x1C54   # -> CInfGame*
GAME_RARRAY_ORIG = 0x375A   # embedded remote array (exe constant)
WIRE_CNT_ORIG = 3           # CNetwork::SPEC_MSG_HEADER_LENGTH (0x85E670)

CASE = {
    'name': 'CMessageSetDialogWait::UnmarshalMessage',
    'short': 'SetDialogWait::Unmarshal',
    'exe': 0x5061D0,
    'ours': 'CMessageSetDialogWait::UnmarshalMessage',
    'convention': 'thiscall',
    'this_class': 'CMessageSetDialogWait',
    'this_size': 0x14,
    'members': ('m_targetId', 'm_wait', 'm_waitTarget'),
    'field_mapped': True,
    'extra': {'chitin_orig': 0x8CF6DC,
              'chitin_ours': ('map', '?g_pBaldurChitin@@3PAVCBaldurChitin@@A'),
              'find_orig': 0x59B300,
              'find_ours': ('map',
                            '?Find@CGameRemoteObjectArray@@QAEHIHAAH@Z'),
              'cnt_orig': 0x85E670,
              'assert_orig': 0x780C00,
              'assert_ours': ('map', '?UtilAssert@CUtil@@SAXHPBD00@Z'),
              # ours' codegen calls the two getters (the exe inlines both);
              # inline_ok keeps the one-sided calls out of the compare.
              'gbc_ours': ('map', '?GetObjectGame@CBaldurChitin@@QAEPAVCInfGame@@XZ'),
              'groa_ours': ('map',
                            '?GetRemoteObjectArray@CInfGame@@QAEPAVCGameRemoteObjectArray@@XZ')},
    'returns': 'u32',
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    if side == 'ours':
        import layout
        pdb = Path(pe.path).with_suffix('.pdb')
        chitin_game = layout.our_offsets(
            pdb, 'CBaldurChitin')['m_pObjectGame'][0]
        game_rarray = layout.our_offsets(
            pdb, 'CInfGame')['m_cRemoteObjectArray'][0]
        cnt = WIRE_CNT_ORIG
    else:
        # image dword at 0x85E670 verified = 3 (raw bytes 03 00 00 00)
        chitin_game, game_rarray, cnt = (CHITIN_GAME_ORIG, GAME_RARRAY_ORIG,
                                         WIRE_CNT_ORIG)
    BLK_PTR[0] = BLK_LO
    this = blk_alloc(0x14)
    pdata = blk_alloc(0x20)
    pdwsize = blk_alloc(4)
    chitin = blk_alloc(0x2000)
    game = blk_alloc(0x3900)              # one base, carved per side
    rarray = game + 0x3800                # fixed both sides
    game_side = rarray - game_rarray
    m = Machine(side, pe, addrs[side], 'thiscall', this, 0x14,
                [('pData', pdata, 0x20, 'ref'),
                 ('dwSize', pdwsize, 4, 'val')])
    m.set_arg('dwSize', 0, struct.pack('<I', inp['dwSize']))
    off = ctx['off'][side]
    m.set_this(off['m_targetId'], struct.pack('<I', 0xAAAAAAAA))
    m.set_this(off['m_wait'], struct.pack('<I', 0xBBBBBBBB))
    m.set_this(off['m_waitTarget'], struct.pack('<I', 0xCCCCCCCC))
    m.uc.mem_write(pdata + 0, b'\xC7\xC6\xC5'[:cnt])      # spec header, skipped
    m.uc.mem_write(pdata + cnt, struct.pack('<i', inp['p1']))
    m.uc.mem_write(pdata + cnt + 4, struct.pack('<i', inp['r1']))
    m.uc.mem_write(pdata + cnt + 8, struct.pack('<i', inp['wait']))
    m.uc.mem_write(pdata + cnt + 12, struct.pack('<i', inp['p2']))
    m.uc.mem_write(pdata + cnt + 16, struct.pack('<i', inp['r2']))
    m.uc.mem_write(chitin + chitin_game, struct.pack('<I', game_side))
    m.uc.mem_write(addrs['chitin_' + side], struct.pack('<I', chitin))

    rets = inp['rets']
    m.add_stub({'name': 'CGameRemoteObjectArray::Find', 'kind': 'code',
                'addr': addrs['find_' + side], 'conv': 'thiscall',
                'nargs': 3, 'pop': 12,
                'rets': rets,
                'rets_writes': [[(2, [v])] for v in
                                (inp['local1'], inp['local2'])]})
    m.add_stub({'name': 'CUtil::UtilAssert', 'kind': 'code',
                'addr': addrs['assert_' + side], 'conv': 'cdecl',
                'nargs': 4, 'pop': 16, 'arg_masks': [0, 0, 0, 0],
                'noreturn': True})
    if side == 'ours':
        m.add_stub({'name': 'CBaldurChitin::GetObjectGame', 'kind': 'code',
                    'addr': addrs['gbc_ours'], 'conv': 'thiscall',
                    'nargs': 0, 'pop': 0, 'default': {'ret': game_side},
                    'inline_ok': True})
        m.add_stub({'name': 'CInfGame::GetRemoteObjectArray', 'kind': 'code',
                    'addr': addrs['groa_ours'], 'conv': 'thiscall',
                    'nargs': 0, 'pop': 0, 'default': {'ret': rarray},
                    'inline_ok': True})
    return m


SETS = {
    # both dances hit: m_targetId/m_wait/m_waitTarget all stored, TRUE
    'set1-success': dict(p1=0x2A5, r1=0x11, wait=0x12345678,
                         p2=0x3B7, r2=0x22, local1=0x777, local2=0x888,
                         rets=[1, 1], dwSize=0x17),
    # full-width ids and wait value; second dance hit with negative localId
    'set2-fullwidth': dict(p1=-1, r1=0x7F001, wait=-2,
                           p2=0x7FFFFFFF, r2=-0x80000000,
                           local1=-2, local2=0x55,
                           rets=[1, 1], dwSize=0x17),
    # dance-2 MISS with the marshal-side sentinel pair (remote -1, player 0):
    # m_waitTarget = image default -1, still TRUE
    'set3-wait-sentinel': dict(p1=0x99, r1=0x33, wait=1,
                               p2=0, r2=-1,            # wire sentinel 0xFFFFFFFF
                               local1=0x123, local2=0x999,
                               rets=[1, 0], dwSize=0x17),
    # dance-2 miss, non-sentinel player -> whole message rejected (FALSE),
    # m_waitTarget keeps its sentinel
    'set4-wait-reject-player': dict(p1=0x99, r1=0x33, wait=1,
                                    p2=5, r2=-1,         # sentinel remote,
                                                         # nonzero player
                                    local1=0x123, local2=0x999,
                                    rets=[1, 0], dwSize=0x17),
    # dance-2 miss, non-sentinel remote -> FALSE
    'set5-wait-reject-remote': dict(p1=0x99, r1=0x33, wait=1,
                                    p2=0, r2=0x1234,
                                    local1=0x123, local2=0x999,
                                    rets=[1, 0], dwSize=0x17),
    # dance-1 miss -> FALSE before any store; only one Find call
    'set6-target-fail': dict(p1=0x99, r1=0x33, wait=1,
                             p2=0, r2=0,
                             local1=0x123, local2=0x999,
                             rets=[0], dwSize=0x17),
    # dwSize != cnt(0x17): both sides halt at the noreturn UtilAssert stub
    'set7-dwsize-mismatch': dict(p1=0x2A5, r1=0x11, wait=0x12345678,
                                 p2=0x3B7, r2=0x22, local1=0x777, local2=0x888,
                                 rets=[1, 1], dwSize=0x1B),
}
