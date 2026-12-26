"""0x4D0B80 CGameSpy::sub_4D0B80 -- differential emu case (GameSpy query
response receiver).  exe 0x4d0b80 / ours CGameSpy::sub_4D0B80, thiscall,
this=CGameSpy (0x2C bytes, receiver untouched), ret BOOLEAN, 5 stack args
(hSocket, pAddress, pPort, ppData, pLength).

Flow (exe listing /tmp/t169/4D0B80.asm): operator new(0x100) (0x4d0b8c
call 0x7fc95b, cdecl caller-pop 0x4d0b93) -> NULL arm returns FALSE
(0x4d0b96 test esi,esi); else recvfrom #1 with flags=2 (peek) at 0x4d0bd6
(call ebp, IAT cached from 0x847584) -> -1 arm: operator delete[] +
return FALSE (0x4d0bde call 0x7fc984, caller-pop 0x4d0be3); else
memset/re-stosd the buffer (exe inlines rep stosd at 0x4d0bea, ours calls
CRT memset -- neither recorded) and recvfrom #2 with flags=0 (0x4d0c18)
-> -1 arm: delete[] + FALSE (0x4d0c22); else *pAddress =
addr.sin_addr.s_addr (0x4d0c2b mov edx,[esp+0x18]), *pPort =
ntohs(addr.sin_port) (0x4d0c45 call [0x847580]), *pLength = nResult
(0x4d0c56), *ppData = pData (0x4d0c5e), return TRUE (0x4d0c65 mov al,1;
ret 0x14).

winsock stubs: exe hooks the real IAT slots (pefile-confirmed 0x847584
recvfrom / 0x847580 ntohs); ours dispatches the same APIs through the
image global g_gameSpySockets (platform/win32_stubs.cpp) -- the case
plants a 0x28-byte per-side table with self-pointing entries and hooks
the recvfrom slot (tbl+0x18) as a code stub; ours' ntohs is the real
internal ?ntohs@@YAGG@Z (pure byteswap, runs unstubbed on ours and is
inline_ok on the exe side so the call compare stays aligned -- the
*pPort WORD store into the out-param block is compared instead, and both
sides push the same fused sin_port dword (port low word + sin_addr low
2 bytes as dead high word) whose bytes are stub-written, so no arg mask
is needed).  operator new/delete[] are stubbed per side: exe CRT thunks
0x7fc95b / 0x7fc984 (cdecl caller-pop), ours statically linked
??2@YAPAXI@Z / ??_V@YAXPAX@Z (map symbols, cdecl).  ours' CRT memset +
__security_check_cookie run unstubbed (pure, unrecorded).

recvfrom stub semantics: stdcall pop 24 on the exe (6 stack args), cdecl
pop 0 on ours (table fn pointers are
cdecl, our wrapper cleans).  rets_writes plant the datagram into the buf
slot (12 dwords for the 0x30-byte peek, 16 dwords for the 0x40-byte real
read -- heap lane, compared) and the sockaddr_in (fused family|port
dword 0x42300002 + sin_addr 0x7F000001 at slot 4) and nFromLength=16 at
slot 5 -- slots 4/5 point at per-side stack frames (exe [esp+0x14],
ours [ebp-0x14]) whose stack-lane writes the default compare skips
(machine.py drops 'stack'/'tib' writes), and the slot args are masked to
0 for the same reason.  Sets: newfail (new -> NULL), recv1fail (peek
recvfrom -> -1), recv2fail (real recvfrom -> -1), ok (0x30 then 0x40
bytes -- recv2fail vs ok differ ONLY in the recvfrom#2 stub ret, which
drives delete[]+FALSE vs the four out-param stores).

Not driven: the *pLength value when the datagram is longer than 0x100
(recvfrom is stubbed to ret <= 0x100 always) and the sockaddr family
branch (exe ignores sin_family entirely; the fused dword is compared
through ours' identical stub write, not parsed).
"""

CASE = {
    'name': 'CGameSpy::sub_4D0B80',
    'short': 'GameSpyRecv',
    'exe': 0x4D0B80,
    'ours': 'CGameSpy::sub_4D0B80',
    'convention': 'thiscall',
    'this_class': 'CGameSpy',
    'this_size': 0x2C,
    'members': (),                       # receiver untouched; outputs are
    'field_mapped': False,               # the four caller out-param blocks
    'vptr_norm': True,
    'returns': 'u8',
    'extra': {
        'gspy_ours': ('map', '?g_gameSpySockets@?A0xb8fa35dc@@3PBUIWD2R_GameSpySockets@@B'),
        'op_new_ours': ('map', '??2@YAPAXI@Z'),
        'op_del_ours': ('map', '??_V@YAXPAX@Z'),
        # ours' two CRT memset import-thunk calls (0xbcb0a9); exe inlines
        # rep stosd -- one-sided inline_ok keeps the call lists aligned
        'memset_ours': ('import', 'memset'),
        # exe CRT/VC6 helper entries + winsock IAT slots (pefile-confirmed)
        'op_new_orig': 0x7FC95B,
        'op_del_orig': 0x7FC984,
        'recvfrom_orig': 0x847584,
        'ntohs_orig': 0x847580,
    },
}

_TBL_SLOTS = (0x00, 0x04, 0x08, 0x0C, 0x10, 0x14, 0x18, 0x1C, 0x20, 0x24)

# recvfrom rets/rets_writes per set: (rets, hw) where hw entries are
# (stack-arg slot, [(val, nbytes) at stride 4*j]).
_ADDR_W = [(0x42300002, 4), (0x7F000001, 4)]     # fused AF_INET|port + sin_addr
_LEN_W = [(16, 4)]                               # nFromLength = sizeof(sockaddr_in)
_PL1 = [(0x5A5A0000 + j, 4) for j in range(12)]  # 0x30-byte peek datagram
_PL2 = [(0x31330000 + j, 4) for j in range(16)]  # 0x40-byte real datagram
_RECV_SPEC = {
    'newfail':   ([], []),
    'recv1fail': ([0xFFFFFFFF], []),
    'recv2fail': ([0x30, 0xFFFFFFFF], [[(1, _PL1), (4, _ADDR_W), (5, _LEN_W)]]),
    'ok':        ([0x30, 0x40],       [[(1, _PL1), (4, _ADDR_W), (5, _LEN_W)],
                                       [(1, _PL2), (4, _ADDR_W), (5, _LEN_W)]]),
}


def build(side, inp, pe, addrs, ctx):
    import struct
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    p = struct.pack
    BLK_PTR[0] = BLK_LO
    this = blk_alloc(CASE['this_size'])
    o_addr = blk_alloc(8)                # *pAddress (ULONG)
    o_port = blk_alloc(8)                # *pPort (u_short)
    o_pdata = blk_alloc(8)               # *ppData (BYTE*)
    o_plen = blk_alloc(8)                # *pLength (DWORD)
    payload = blk_alloc(0x100)           # operator new result
    sock = blk_alloc(4)                  # fake SOCKET handle cell
    tbl = blk_alloc(0x28)                # ours' winsock dispatch table
    m = Machine(side, pe, addrs[side], 'thiscall', this, CASE['this_size'], [
        ('hSocket', sock, 4, 'val'),
        ('pAddress', o_addr, 8, 'ref'),
        ('pPort', o_port, 8, 'ref'),
        ('ppData', o_pdata, 8, 'ref'),
        ('pLength', o_plen, 8, 'ref'),
    ])
    m.uc.mem_write(sock, p('<I', 0x01B3))  # lint: ok fake SOCKET handle value

    setname = ('newfail' if inp.get('newfail') else
               'recv2fail' if inp.get('r2fail') else
               'recv1fail' if inp.get('r1fail') else 'ok')
    recv_rets, hw = _RECV_SPEC[setname]

    if side == 'ours':
        # Plant the winsock dispatch table (all slots self-point; the
        # recvfrom slot is additionally hooked as a code stub below).
        m.uc.mem_write(addrs['gspy_ours'], p('<I', tbl))
        for k in _TBL_SLOTS:
            m.uc.mem_write(tbl + k, p('<I', tbl + k))
        m.add_stub({'name': 'op_new', 'kind': 'code',
                    'addr': addrs['op_new_ours'], 'conv': 'cdecl',
                    'nargs': 1, 'pop': 0,
                    'rets': [0] if inp.get('newfail') else [payload]})
        m.add_stub({'name': 'op_del', 'kind': 'code',
                    'addr': addrs['op_del_ours'], 'conv': 'cdecl',
                    'nargs': 1, 'pop': 0, 'default': {'ret': 0}})
        m.add_stub({'name': 'memset', 'kind': 'iat',
                    'addr': addrs['memset_ours'], 'conv': 'cdecl',
                    'nargs': 3, 'pop': 0, 'action': 'fill',
                    'inline_ok': True})
        m.add_stub({'name': 'recvfrom', 'kind': 'code',
                    'addr': tbl + 0x18, 'conv': 'cdecl',
                    'nargs': 6, 'pop': 0,
                    'arg_masks': [None, None, None, None, 0, 0],
                    'rets': recv_rets, 'rets_writes': hw})
    else:
        m.add_stub({'name': 'op_new', 'kind': 'code',
                    'addr': addrs['op_new_orig'], 'conv': 'cdecl',
                    'nargs': 1, 'pop': 0,
                    'rets': [0] if inp.get('newfail') else [payload]})
        m.add_stub({'name': 'op_del', 'kind': 'code',
                    'addr': addrs['op_del_orig'], 'conv': 'cdecl',
                    'nargs': 1, 'pop': 0, 'default': {'ret': 0}})
        m.add_stub({'name': 'recvfrom', 'kind': 'iat',
                    'addr': addrs['recvfrom_orig'], 'conv': 'stdcall',
                    'nargs': 6, 'pop': 24,
                    'arg_masks': [None, None, None, None, 0, 0],
                    'rets': recv_rets, 'rets_writes': hw})
        # exe's IAT ntohs MUST be stubbed (import slot); ours runs the real
        # internal byteswap -- one-sided inline_ok keeps it out of the call
        # compare; *pPort is compared through the out-param block instead.
        m.add_stub({'name': 'ntohs', 'kind': 'iat',
                    'addr': addrs['ntohs_orig'], 'conv': 'stdcall',
                    'nargs': 1, 'pop': 4, 'arg_masks': [None],
                    'rets': [0x3042], 'inline_ok': True})
    return m


SETS = {
    'newfail': {'newfail': True},
    'recv1fail': {'r1fail': True},
    'recv2fail': {'r2fail': True},
    'ok': {},
}
