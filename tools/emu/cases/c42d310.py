"""0x42D310 CBaldurMessage::OnKickPlayerRequest(INT, BYTE*, DWORD).

Server side of the kick handshake: guard chain (session open, hosting,
LEADER permission through the multiplayer settings), parse the inline
request message (SPEC_MSG_HEADER_LENGTH = length byte + name payload),
then locate the kicker, relay KickPlayerServerSupport + HOOFED_OUT send,
SleepEx(500), and KickPlayer(playerID, TRUE).

Waivers:
1. Guard chain -- the exe runs the first two guards inline ([chitin+
   0x1032] session at 0x42d331, [chitin+0x1033] hosting at 0x42d341)
   and GetObjectGame/GetMultiplayerSettings as two chained loads
   (g_pBaldurChitin 0x8cf6dc -> [eax+0x1c54] -> lea [eax+0x1bb2],
   0x42d350-0x42d368); ours calls the four real one-liners (c42cff0
   doctrine).  ours-only inline_ok stubs scripted from the same planted
   bytes: GetSessionOpen/GetSessionHosting return the planted guard
   bytes, GetObjectGame returns the planted game block, GetMultiplayer
   Settings returns game+mps (live-layout asserts fold ours' offsets to
   the exe literals below).
2. CMultiplayerSettings::GetPermission -- recorded both sides
   (0x517fe0 / ?GetPermission@CMultiplayerSettings@@QAEEHH@Z): this is
   THE guard verdict, scripted ret feeds test al/je on both sides
   (0x42d373-0x42d375).  Receiver = game+0x1bb2 both sides (same block
   address), nMsgFrom and the LEADER byte compared full width -- the
   exe zeroes ecx before the byte load (xor ecx,ecx at 0x42d35e), so
   the pushed dword is clean 1 on both sides (no sub-dword garbage).
3. Name parse -- nNameLength = pMessage[SPEC_MSG_HEADER_LENGTH] is an
   inline byte load on both sides (exe 0x42d385 via its baked static
   [0x85e670] = 3; ours via its own image static, same value).  The
   measurement is CString::CString(char*, int): recorded both sides
   (0x7fa7f5 / ??0CString@@QAE@PBDH@Z) with a callable action that
   copies `len` bytes from the stack buffer into a planted heap block
   (same address both sides, so the payload bytes land in final state)
   and records [receiver-masked, str-masked, len] -- a length-byte
   offset divergence (ours reading pMessage[4] not [3]) would record a
   different len AND copy different bytes.  Receiver/str pointers are
   per-image stack addresses -> masked 0.  The 32-byte zero-fill +
   payload copy run inline on the exe (rep stos 0x42d393 / rep movs
   0x42d3b0) and via CRT on ours: ours-only inline_ok _memset/_memcpy
   with fill/copy actions perform the same writes (c42d070 waiver 5).
   Neither side clamps nNameLength to 32 (ours' memcpy into char[32]
   is the exe's rep movs -- symmetric, unexercised: every set plants
   len = 4 so the copy stays inside the frame).
4. ~CString -- inline_ok both sides (exe dtors sPlayerName on both
   tails 0x42d49b/0x42d4c1; ours likewise); the object is a per-image
   stack local and its m_pchData is never read by either body.
5. FindPlayerLocationByName / FindPlayerIDByName -- recorded both
   sides (0x7a7360, 0x7a72b0): the location ret IS the -1 miss guard
   (0x42d3ed) and the first id ret is compared against the planted
   m_idLocalPlayer [chitin+0x104c] inline on both sides (0x42d3f8,
   0x42d412).  ours calls FindPlayerIDByName twice like the exe; rets
   consumed in call order.  sPlayerName& args masked (per-image stack
   objects), the bInvisible flag compared (both sides push 0).
6. KickPlayerServerSupport / SendSpecificMessage / KickPlayer --
   recorded both sides (0x42d4e0, 0x7a84f0, 0x7a6d10); string&
   receivers masked, the SSM flags/type/subtype compared (exe reads
   its baked globals [0x85e664]=0x200, [0x84cf6e]=0x4b,
   [0x84cf71]=HOOFED_OUT; ours' constants match, verified in 42D4E0),
   SSM id/dwSize args masked 0 (both sides push 0).  KickPlayer's
   (playerID, TRUE) args compared -- the id0 set proves the skip.
7. SleepEx -- exe calls through IAT slot 0x84733c (stdcall
   callee-pops); ours lands on the compat wrapper ?SleepEx@@YAIIH@Z
   (cdecl caller-pops).  Args compared both sides; c433950 precedent.
8. Expected verdict -- the body sets land EQUAL(state), not plain
   EQUAL: the exe's inline rep stos/movs write the stack buffer byte
   granular while ours' CRT stubs write dword chunks and the ctor
   action writes the heap copy; final memory, call streams and ret all
   match, only the write sequence differs (same class as c402940).
"""
import struct
from pathlib import Path

EXE_G_CHITIN = 0x8CF6D8          # g_pChitin
EXE_G_BC = 0x8CF6DC              # g_pBaldurChitin
EXE_OB = 0x1C54                  # CBaldurChitin.m_pObjectGame
EXE_MPS = 0x1BB2                 # CInfGame.m_multiplayerSettings
EXE_NET_OPEN = 0x1032            # cNetwork fold: m_bConnectionEstablished
EXE_NET_HOST = 0x1033            # cNetwork fold: m_bIsHost
EXE_IDLOCAL = 0x104C             # cNetwork fold: m_idLocalPlayer (0x952+0x6fa)
EXE_GPERM = 0x517FE0             # CMultiplayerSettings::GetPermission
EXE_CTOR_CI = 0x7FA7F5           # CString::CString(char*, int)
EXE_DTOR = 0x7FCC1A              # CString::~CString
EXE_FPLN = 0x7A7360              # CNetwork::FindPlayerLocationByName
EXE_FPIDN = 0x7A72B0             # CNetwork::FindPlayerIDByName
EXE_KSS = 0x42D4E0               # CBaldurMessage::KickPlayerServerSupport
EXE_SSM = 0x7A84F0               # CNetwork::SendSpecificMessage
EXE_KP = 0x7A6D10                # CNetwork::KickPlayer
EXE_SLEEP_IAT = 0x84733C         # SleepEx IAT slot (stdcall callee-pops)

CASE = {
    'name': 'c42d310',
    'short': 'CBaldurMessage::OnKickPlayerRequest',
    'exe': 0x42D310,
    'ours': ('map', '?OnKickPlayerRequest@CBaldurMessage@@QAEHHPAEI@Z'),
    'convention': 'thiscall',
    'this_class': 'CBaldurMessage',
    'this_size': 0x10,           # never dereferenced by either side
    'members': (),
    'field_mapped': False,
    'returns': 'u32',            # BOOL: mov eax,1 / xor eax,eax tails
    'extra': {
        'chitin_orig': EXE_G_CHITIN,
        'chitin_ours': ('map', '?g_pChitin@@3PAVCChitin@@A'),
        'bc_orig': EXE_G_BC,
        'bc_ours': ('map', '?g_pBaldurChitin@@3PAVCBaldurChitin@@A'),
        'gperm_orig': EXE_GPERM,
        'gperm_ours': ('map', '?GetPermission@CMultiplayerSettings'
                             '@@QAEEHH@Z'),
        'ctorci_orig': EXE_CTOR_CI,
        'ctorci_ours': ('map', '??0CString@@QAE@PBDH@Z'),
        'ctd_orig': EXE_DTOR,
        'ctd_ours': ('map', '??1CString@@QAE@XZ'),
        'gso_ours': ('map', '?GetSessionOpen@CNetwork@@QAEEXZ'),
        'gsh_ours': ('map', '?GetSessionHosting@CNetwork@@QAEEXZ'),
        'getobj_ours': ('map', '?GetObjectGame@CBaldurChitin'
                               '@@QAEPAVCInfGame@@XZ'),
        'getmps_ours': ('map', '?GetMultiplayerSettings@CInfGame'
                               '@@QAEPAVCMultiplayerSettings@@XZ'),
        'fpln_orig': EXE_FPLN,
        'fpln_ours': ('map', '?FindPlayerLocationByName@CNetwork'
                             '@@QAEHABVCString@@E@Z'),
        'fpidn_orig': EXE_FPIDN,
        'fpidn_ours': ('map', '?FindPlayerIDByName@CNetwork'
                              '@@QAEIABVCString@@E@Z'),
        'kss_orig': EXE_KSS,
        'kss_ours': ('map', '?KickPlayerServerSupport@CBaldurMessage'
                            '@@QAEXABVCString@@@Z'),
        'ssm_orig': EXE_SSM,
        'ssm_ours': ('map', '?SendSpecificMessage@CNetwork'
                            '@@QAEEABVCString@@IEEPAXI@Z'),
        'kp_orig': EXE_KP,
        'kp_ours': ('map', '?KickPlayer@CNetwork@@QAEEIE@Z'),
        'sleep_orig': EXE_SLEEP_IAT,
        'sleep_ours': ('map', '?SleepEx@@YAIIH@Z'),
        'memset_ours': ('map', '_memset'),
        'memcpy_ours': ('map', '_memcpy'),
    },
}

# control plane: guard stub rets + planted bytes + scripted callee rets.
W = dict(open=1, host=1, perm=1, loc=0, pid1=5, pid2=7)
SETS = {
    'full-kick':      dict(W),                 # relay + KickPlayer(7,1)
    'kick-id-zero':   dict(W, pid2=0),         # TRUE, KickPlayer skipped
    'loc-miss':       dict(W, loc=-1),         # FALSE after ctor
    'pid-eq-local':   dict(W, pid1=2),         # == m_idLocalPlayer -> FALSE
    'perm-denied':    dict(W, perm=0),         # LEADER check fails -> FALSE
    'not-host':       dict(W, host=0),         # hosting guard -> FALSE
    'session-closed': dict(W, open=0),         # session guard -> FALSE
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO                    # same block addresses both sides
    pack = struct.pack

    # ours-side offsets, read live (never literal): the exe offsets above
    # are listing literals; ours' must fold to the same guard bytes,
    # local-player slot, object-game pointer and settings sub-object.
    mps_off = EXE_MPS
    if side == 'ours':
        import layout
        pdb = Path(pe.path).with_suffix('.pdb')
        net_rel = layout.our_offsets(pdb, 'CChitin')['cNetwork'][0]
        net = layout.our_offsets(pdb, 'CNetwork')
        assert net_rel + net['m_bConnectionEstablished'][0] == EXE_NET_OPEN
        assert net_rel + net['m_bIsHost'][0] == EXE_NET_HOST
        assert net_rel + net['m_idLocalPlayer'][0] == EXE_IDLOCAL
        assert (layout.our_offsets(pdb, 'CBaldurChitin')
                ['m_pObjectGame'][0] == EXE_OB)
        mps_off = layout.our_offsets(
            pdb, 'CInfGame')['m_multiplayerSettings'][0]
        assert mps_off == EXE_MPS

    # deterministic blobs, identical addresses both sides
    this = blk_alloc(CASE['this_size'])
    chitin = blk_alloc(0x2000)     # spans the guard/id-local bytes
    game = blk_alloc(0x2000)       # m_pObjectGame target (mps sub-object)
    pdata = blk_alloc(0x40)        # the request message
    namebuf = blk_alloc(0x40)      # ctor-action heap copy of the name
    b_nmsg = blk_alloc(4)
    b_pdata = blk_alloc(4)
    b_dws = blk_alloc(4)
    m = Machine(side, pe, addrs[side], 'thiscall', this, CASE['this_size'],
                [('nMsgFrom', b_nmsg, 4, 'val'), ('pMessage', b_pdata, 4,
                                                  'val'),
                 ('dwSize', b_dws, 4, 'val')])
    m.set_arg('nMsgFrom', 0, pack('<I', 2))
    m.set_arg('pMessage', 0, pack('<I', pdata))
    m.set_arg('dwSize', 0, pack('<I', 0x4011))

    # pMessage: 3-byte header, length byte, payload (waiver 3: len stays
    # inside the 32-byte stack buffer on both sides)
    m.uc.mem_write(pdata, b'\x00\x00\x00\x04' + b'NAME' + b'\x00' * 0x38)

    m.uc.mem_write(addrs['chitin_' + side], pack('<I', chitin))
    m.uc.mem_write(addrs['bc_' + side], pack('<I', chitin))
    m.uc.mem_write(chitin + EXE_NET_OPEN, bytes([inp['open']]))
    m.uc.mem_write(chitin + EXE_NET_HOST, bytes([inp['host']]))
    m.uc.mem_write(chitin + EXE_IDLOCAL, pack('<I', 2))
    m.uc.mem_write(chitin + EXE_OB, pack('<I', game))

    def stub(name, addr, conv, nargs, pop, **kw):
        d = {'name': name, 'kind': 'code', 'addr': addr, 'conv': conv,
             'nargs': nargs, 'pop': pop}
        d.update(kw)
        m.add_stub(d)

    def ctor_ci(mach, raw):        # CString(char*, int): heap-copy `len`
        n = raw[2] & 0xFF
        payload = bytes(mach.uc.mem_read(raw[1], n))
        mach.uc.mem_write(namebuf, payload)
        return namebuf, [0, 0, n]

    # THE guard verdict (waiver 2), recorded: scripted ret feeds the
    # test/je both sides; receiver/nMsgFrom/LEADER byte compared.
    stub('CMultiplayerSettings::GetPermission', addrs['gperm_' + side],
         'thiscall', 2, 8, arg_masks=[None, None, None],
         rets=[inp['perm']])

    # name parse measurement (waiver 3), recorded
    stub('CString::CString(char*,int)', addrs['ctorci_' + side],
         'thiscall', 2, 8, action=ctor_ci)
    stub('CString::~CString', addrs['ctd_' + side], 'thiscall', 0, 0,
         arg_masks=[0], default={'ret': 0}, inline_ok=True)

    if side == 'ours':
        # guard chain (waiver 1): scripted from the same planted bytes
        stub('CNetwork::GetSessionOpen', addrs['gso_ours'], 'thiscall',
             0, 0, default={'ret': inp['open']}, inline_ok=True)
        stub('CNetwork::GetSessionHosting', addrs['gsh_ours'], 'thiscall',
             0, 0, default={'ret': inp['host']}, inline_ok=True)
        stub('CBaldurChitin::GetObjectGame', addrs['getobj_ours'],
             'thiscall', 0, 0, default={'ret': game}, inline_ok=True)
        stub('CInfGame::GetMultiplayerSettings', addrs['getmps_ours'],
             'thiscall', 0, 0, default={'ret': game + mps_off},
             inline_ok=True)
        # CRT name build -- the exe runs these inline (rep stos/movs)
        stub('_memset', addrs['memset_ours'], 'cdecl', 3, 0,
             action='fill', inline_ok=True)
        stub('_memcpy', addrs['memcpy_ours'], 'cdecl', 3, 0,
             action='copy', inline_ok=True)

    # network callees, recorded (waivers 5/6)
    stub('CNetwork::FindPlayerLocationByName', addrs['fpln_' + side],
         'thiscall', 2, 8, arg_masks=[0, 0, None], rets=[inp['loc']])
    stub('CNetwork::FindPlayerIDByName', addrs['fpidn_' + side],
         'thiscall', 2, 8, arg_masks=[0, 0, None],
         rets=[inp['pid1'], inp['pid2']])
    stub('CBaldurMessage::KickPlayerServerSupport', addrs['kss_' + side],
         'thiscall', 1, 4, arg_masks=[0, 0], default={'ret': 0})
    stub('CNetwork::SendSpecificMessage', addrs['ssm_' + side],
         'thiscall', 6, 24, arg_masks=[0, 0, None, None, None, 0, None],
         default={'ret': 0})
    stub('CNetwork::KickPlayer', addrs['kp_' + side], 'thiscall', 2, 8,
         arg_masks=[0, None, None], default={'ret': 0})

    # SleepEx: exe calls through IAT slot 0x84733c (stdcall callee-pops);
    # ours lands on the compat wrapper ?SleepEx@@YAIIH@Z (cdecl
    # caller-pops).  Args compared both sides; c433950 precedent.
    m.add_stub({'name': 'SleepEx',
                'kind': 'iat' if side == 'orig' else 'code',
                'addr': addrs['sleep_' + side], 'conv': 'cdecl', 'nargs': 2,
                'pop': 8 if side == 'orig' else 0, 'default': {'ret': 0}})
    return m
