"""0x50F100 CMessageStartScroll::MarshalMessage(BYTE** pData, DWORD* dwSize).

    UTIL_ASSERT(pData && dwSize);                      (never fires)
    do { rc = GetShare(m_targetId, 0, &pObject, -1); }
    while (rc == SHARED(4) || rc == DENIED(5));
    if (rc != SUCCESS(0)) { *dwSize = 0; return; }     (no ReleaseShare)
    uVar1 = pObject->m_remotePlayerID;                 (pobj+0x62)
    uVar2 = pObject->m_remoteObjectID;                 (pobj+0x66)
    ReleaseShare(m_targetId, 0, -1);
    len = (BYTE)*(char*)(m_sAreaString - 8);           (CStringData::nDataLength)
    *dwSize = len + 0x1a;
    UTIL_ASSERT(*dwSize <= STATICBUFFERSIZE);          (never fires)
    wire[0:4] = uVar1; wire[4:8] = uVar2; wire[8] = len;
    wire[9:9+len] = m_sAreaString bytes (GetBuffer(len));
    wire[9+len : +4] = m_src.x; [+4] = m_src.y;
    wire[+8] = m_dest.x; [+12] = m_dest.y;
    wire[+16] = m_speed;                               (BYTE at this+0x20)
    UTIL_ASSERT(9 + len + 0x11 == *dwSize);            (never fires)

Evidence 50F100.md.  Marshal chassis is c50eee0 (CMessageStartFollow::
MarshalMessage, committed passing): same GetShare retry loop, same chitin->
game->array walk, same pobj remote-id pair, same wire/dwSize ref args.
Payload differs: id pair + len byte + the area string + src/dest points +
speed byte, *dwSize = len + 0x1a.  Unlike StartFollow both sides HAVE the
trailing cnt assert here (exe 0x50F29F call, ours __LINE__ 25210).

The CString member (this+0xC) is seeded read-only with a VC6 CStringData
header (nRefs=1, nDataLength=len, nAllocLength=len+0x40) at data-8 and the
name bytes at data -- NO construction, NO allocation on either side: exe
reads the length byte directly (data[-8]) and ours' GetLength() inlines the
same header read (compat/mfc_string.h:54); exe GetBuffer is the mfc42
import thunk 0x7FCFFE (push esi; mov ecx, edi; call -- thiscall, 1 stack
arg, receiver = the CString member address) stubbed orig-side only with
inline_ok (ret = the data pointer, no realloc since nAllocLength > len);
ours runs the real compat CString::GetBuffer, whose IsShared() only trips
on the EmptyData sentinel and whose EnsureCapacity returns untouched when
nAllocLength >= minLen (compat/mfc_string.cpp) -- with minLen ==
GetLength() nothing allocates.  Exe copies the string dword-wise + tail
while ours memcpy chunks differently: write sequences differ, final arg
state matches -> EQUAL(state) rows are the expected equal verdict for the
copy bytes (row set1/set3/set5).

this is 0x24 on both sides (vptr 0, m_targetId 4, m_sourceId 8,
m_sAreaString 0xC, m_src 0x10, m_dest 0x18, m_speed 0x20 -- exe reads
through this+0x20 incl.; ours layout resolved live from the build's PDB in
build() so future layout moves self-heal (c467a80 pattern); CPoint is
{LONG x; LONG y}, so y sits at member+4 on both sides).
field_mapped resolves every member per side live.

Returns 'void' -- `virtual void MarshalMessage(BYTE**, DWORD*)`
(src/CMessage.h): EAX is not part of the contract.
"""

import struct
from pathlib import Path

# exe side: the frozen binary's own offsets (c50af60/c50eee0 constants).
# ours side: resolved live from the build's PDB in build().
CHITIN_GAME_ORIG = 0x1C54   # -> CInfGame*
GAME_ARRAY_ORIG = 0x372C    # embedded CGameObjectArray (exe constant)
POBJ_PLAYER = {'orig': 0x62, 'ours': 0x62}
POBJ_OBJECT = {'orig': 0x66, 'ours': 0x66}
THIS_SIZE = 0x24
GETBUFFER_THUNK_ORIG = 0x7FCFFE   # mfc42 CString::GetBuffer import thunk

CASE = {
    'name': 'CMessageStartScroll::MarshalMessage',
    'short': 'CMessageStartScroll::Marshal',
    'exe': 0x50F100,
    'ours': 'CMessageStartScroll::MarshalMessage',
    'convention': 'thiscall',
    'this_class': 'CMessageStartScroll',
    'this_size': THIS_SIZE,
    'members': ('m_targetId', 'm_sAreaString', 'm_src', 'm_dest', 'm_speed'),
    'field_mapped': True,
    'extra': {'chitin_orig': 0x8CF6DC,
              'chitin_ours': ('map', '?g_pBaldurChitin@@3PAVCBaldurChitin@@A'),
              'getshare_orig': 0x599A50,
              'getshare_ours': ('map',
                                '?GetShare@CGameObjectArray@@QAEEHEPAPAVCGameObject@@I@Z'),
              'releaseshare_orig': 0x599E70,
              'releaseshare_ours': ('map',
                                    '?ReleaseShare@CGameObjectArray@@QAEEHEI@Z'),
              'getobj_ours': ('map',
                              '?GetObjectGame@CBaldurChitin@@QAEPAVCInfGame@@XZ'),
              'getarr_ours': ('map',
                              '?GetObjectArray@CInfGame@@QAEPAVCGameObjectArray@@XZ'),
              'assert_orig': 0x780C00,
              'assert_ours': ('map', '?UtilAssert@CUtil@@SAXHPBD00@Z'),
              'mcpyiat_ours': ('import', 'memcpy')},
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
    this = blk_alloc(THIS_SIZE)
    ppdata = blk_alloc(0x100)                # wire buffer, len+0x1a payload
    dwsize = blk_alloc(4)
    chitin = blk_alloc(0x1C58)
    game = blk_alloc(0x3900)
    pobj = blk_alloc(0x78)
    strblk = blk_alloc(0x40)
    strdata = strblk + 0x10
    game_side = game + game_shift
    name = inp['area']
    slen = len(name)
    m = Machine(side, pe, addrs[side], 'thiscall', this, THIS_SIZE,
                [('ppData', ppdata, 0x100, 'ref'),
                 ('dwSize', dwsize, 4, 'ref')])
    m.set_this(off(ctx, side, 'm_targetId'), struct.pack('<i', inp['targetId']))
    m.set_this(off(ctx, side, 'm_sAreaString'), struct.pack('<I', strdata))
    m.set_this(off(ctx, side, 'm_src'), struct.pack('<ii', inp['srcx'], inp['srcy']))
    m.set_this(off(ctx, side, 'm_dest'), struct.pack('<ii', inp['destx'], inp['desty']))
    m.set_this(off(ctx, side, 'm_speed'), struct.pack('<B', inp['speed']))
    m.uc.mem_write(ppdata, struct.pack('<I', ppdata + 8))
    m.uc.mem_write(ppdata + 8, b'\0' * 0x18)   # deterministic wire bytes
    m.uc.mem_write(dwsize, struct.pack('<I', 0xEEEEEEEE))
    # VC6 CStringData header: nRefs=1 (not shared), len, spare capacity so
    # GetBuffer never reallocates on either side.
    m.uc.mem_write(strdata - 12, struct.pack('<iii', 1, slen, slen + 0x40))
    m.uc.mem_write(strdata, name.encode('latin-1') + b'\0')
    m.uc.mem_write(chitin + chitin_game, struct.pack('<I', game_side))
    m.uc.mem_write(game_side + GAME_ARRAY_ORIG, struct.pack('<I', 0))  # count
    m.uc.mem_write(pobj + POBJ_PLAYER[side], struct.pack('<i', inp['playerId']))
    m.uc.mem_write(pobj + POBJ_OBJECT[side], struct.pack('<i', inp['objectId']))
    m.uc.mem_write(addrs['chitin_' + side], struct.pack('<I', chitin))

    hit = {'writes': [(2, [pobj])], 'ret': 0}
    gs = {'name': 'CGameObjectArray::GetShare', 'kind': 'code',
          'addr': addrs['getshare_' + side], 'conv': 'thiscall',
          'nargs': 4, 'pop': 16, 'default': hit if inp['hit'] else {'ret': 2},
          'arg_masks': [None, None, 0xFF, None, None]}   # BYTE flag (arg 1)
    if inp['retry']:
        gs['rets'] = list(inp['retry'])   # DENIED(5)/SHARED(4) once, then hit
    m.add_stub(gs)
    m.add_stub({'name': 'CGameObjectArray::ReleaseShare', 'kind': 'code',
                'addr': addrs['releaseshare_' + side], 'conv': 'thiscall',
                'nargs': 3, 'pop': 12, 'default': {'ret': 0},
                'arg_masks': [None, None, 0xFF, None]})   # BYTE flag (arg 1)
    m.add_stub({'name': 'CUtil::UtilAssert', 'kind': 'code',
                'addr': addrs['assert_' + side], 'conv': 'cdecl',
                'nargs': 4, 'pop': 0, 'noreturn': True})
    if side == 'orig':
        # mfc42 import thunk; ours runs its own compat CString::GetBuffer
        # natively, so this stub is one-sided by design (inline_ok).
        m.add_stub({'name': 'CString::GetBuffer', 'kind': 'code',
                    'addr': GETBUFFER_THUNK_ORIG, 'conv': 'thiscall',
                    'nargs': 1, 'pop': 4, 'inline_ok': True,
                    'default': {'ret': strdata}})
    if side == 'ours':
        # vanilla inlines the chitin->game / game->array walks; our build
        # has done too (c50b680 runs bare), but keep inline_ok accessors so
        # a future non-inlined build still drives clean.
        m.add_stub({'name': 'CBaldurChitin::GetObjectGame', 'kind': 'code',
                    'addr': addrs['getobj_ours'], 'conv': 'thiscall',
                    'nargs': 0, 'pop': 0, 'inline_ok': True,
                    'default': {'ret': game_side}})
        m.add_stub({'name': 'CInfGame::GetObjectArray', 'kind': 'code',
                    'addr': addrs['getarr_ours'], 'conv': 'thiscall',
                    'nargs': 0, 'pop': 0, 'inline_ok': True,
                    'default': {'ret': game_side + game_array}})
        # ours' CMessage.cpp calls CRT memcpy through the dynamic-CRT IAT
        # (call bcee99 = jmp [0x103f9fc]); an unbound slot jumps into
        # padding and faults (task-183 pattern) -> iat stub with real
        # copy semantics (c4091b0 kit).
        m.add_stub({'name': 'memcpy', 'kind': 'iat',
                    'addr': addrs['mcpyiat_ours'], 'conv': 'cdecl',
                    'nargs': 3, 'pop': 12, 'action': 'copy',
                    'inline_ok': True, 'default': {'ret': 0}})
    return m


def off(ctx, side, name):
    return ctx['off'][side][name]


SETS = {
    # hit: 6-char area name -> dwSize 0x20, full wire incl. points+speed
    'set1-hit-ar1000': dict(targetId=0x1234, playerId=0xAAAA, objectId=0x3333,
                            area='AR1000', srcx=100, srcy=200,
                            destx=300, desty=400, speed=30,
                            hit=True, retry=[]),
    # miss: *dwSize = 0, immediate return, no ReleaseShare / wire writes
    'set2-miss': dict(targetId=0x1234, playerId=0xBEEF, objectId=-700,
                      area='AR1000', srcx=0, srcy=0, destx=0, desty=0,
                      speed=0, hit=False, retry=[]),
    # DENIED once then SUCCESS; 10-char name -> 2 dword copies + 2 tail
    # bytes, negative point values stored
    'set3-retry-denied': dict(targetId=-2, playerId=0x7FFFFFFF,
                              objectId=-0x80000000,
                              area='LONGNAME10', srcx=-1, srcy=-2,
                              destx=0x7F000000, desty=-0x80000000, speed=255,
                              hit=True, retry=[5]),
    # SHARED once then SUCCESS; empty string -> dwSize 0x1a, len byte 0,
    # no copy loop, points start right after the len byte
    'set4-retry-shared-empty': dict(targetId=0x55, playerId=-5,
                                    objectId=0x7F001,
                                    area='', srcx=7, srcy=8,
                                    destx=9, desty=10, speed=1,
                                    hit=True, retry=[4]),
    # zero ids on a hit with a 1-char name (tail-byte-only copy)
    'set5-zero-ids': dict(targetId=0, playerId=0, objectId=-1,
                          area='X', srcx=0, srcy=0, destx=0, desty=0,
                          speed=0, hit=True, retry=[]),
}
