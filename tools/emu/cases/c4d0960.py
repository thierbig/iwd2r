"""0x4D0960 CGameSpy::~CGameSpy.

23-byte thiscall destructor, ret 0:

  4d0960  mov esi,ecx
  4d0963  cmp byte [esi],1
  4d0966  jne skip
  4d0968  call dword [0x847558]     ; WS2_32 WSACleanup (IAT slot)
  skip:
  4d096e  mov byte [esi],0
  4d0971  mov byte [esi+1],0
  4d0976  ret

Cleans winsock up only when +0 is exactly 1, then clears +0 (m_bWSAStarted)
and +1 (m_bHeartbeatActive). Ours is `if (m_bWSAStarted == 1) WSACleanup();`
followed by the two zero stores (src/CGameSpy.cpp:23). The exe calls
WSACleanup through its WS2_32 IAT slot 0x847558; ours calls the platform
shim `int WSACleanup()` (C++ linkage, map symbol ?WSACleanup@@YAHXZ). Both
sides stub it under the same name so the call list records whether cleanup
ran: exactly 1 does, 0 and 2 do not. Three sets pin that: +0 = 1, 0 and 2
(with +1 = 1 set in some sets to show the store still clears it).
"""

CASE = {
    'name': 'CGameSpy::~CGameSpy',
    'short': 'GameSpyDtor',
    'exe': 0x4D0960,
    'ours': ('map', '??1CGameSpy@@QAE@XZ'),
    'convention': 'thiscall',
    'this_class': 'CGameSpy',
    'this_size': 0x2C,
    'members': ('m_bWSAStarted', 'm_bHeartbeatActive'),
    'field_mapped': False,
    'returns': 'void',
    'extra': {
        'wsa_orig': 0x847558,
        'wsa_ours': ('map', '?WSACleanup@@YAHXZ'),
    },
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO
    this = blk_alloc(0x2C)
    m = Machine(side, pe, addrs[side], 'thiscall', this, 0x2C, [])
    m.uc.mem_write(this, bytes([inp.get('wsa', 0), inp.get('heartbeat', 0)]))
    if side == 'orig':
        m.add_stub({'name': 'WSACleanup', 'kind': 'iat',
                    'addr': addrs['wsa_orig'], 'conv': 'stdcall',
                    'nargs': 0, 'pop': 0, 'default': {'ret': 0}})
    else:
        m.add_stub({'name': 'WSACleanup', 'kind': 'code',
                    'addr': addrs['wsa_ours'], 'conv': 'cdecl',
                    'nargs': 0, 'pop': 0, 'default': {'ret': 0}})
    return m


SETS = {
    # +0 == 1: WSACleanup runs; both bytes clear
    'started': {'wsa': 1, 'heartbeat': 1},
    # +0 == 0: no call; +1 still clears
    'not-started': {'wsa': 0, 'heartbeat': 1},
    # +0 == 2: the exact-1 compare is false, no call; both bytes clear
    'started-is-two': {'wsa': 2, 'heartbeat': 1},
    # both zero
    'both-zero': {'wsa': 0, 'heartbeat': 0},
}
