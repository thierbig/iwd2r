"""0x42D070 CBaldurMessage::KickPlayerRequest(const CString& sPlayerName).

Kick flow: host-name early-outs, one-message build (length byte + name
payload), then either the host-side relay (locate -> server-support ->
HOOFED_OUT send -> SleepEx -> KickPlayer) or the REQUEST send.

Waivers:
1. operator== -- exe calls the global MFC op== 0x7E7A54 (cdecl, caller
   cleans with `add esp,8` at 0x42d0f9/0x42d116); ours compiles the
   same two compares to the compat helper ?CStringCompare@@YAHPBD0@Z
   (cdecl, no cleanup) through ILT 0x417904.  Same stream name, same
   `test eax,eax / je FALSE-tail` polarity both sides (0x42d0fc-0xfe /
   0x67da4b-0x4d), so the scripted ret IS the verdict; pointer args
   masked 0 (frame CStrings).
2. GetHostPlayerName -- exe inlines it (m_nHostPlayer read at
   [chitin+0x10e0], empty-name branch = op=(LPCTSTR "")); ours calls
   the real ?GetHostPlayerName@CNetwork@@QAEXAAVCString@@@Z through
   ILT 0x41f8bb.  ours-only inline_ok stub; planted m_nHostPlayer = -1
   keeps the exe in the empty-name branch uniformly and sHostName only
   ever feeds masked args / scripted compares afterwards.
3. CString ops -- both sides' op=(const CString&) (0x7fcd07 /
   ??4CString@@QAEAAV0@ABV0@@Z), op=(LPCTSTR) (0x7fcd57 /
   ??4CString@@QAEAAV0@PBD@Z) and ours' default ctor (??0CString@@
   QAE@XZ; the exe inlines its afxEmptyString store) are absorbed
   callable-action stubs doing the shallow m_pchData store only:
   sCopyPlayerName must hold the planted buffer for the later inlined
   GetLength reads ([m_pchData-8] at 0x42d124 and ours' inline copy)
   and for the GetBuffer/memcpy payload source.  No real MFC
   allocation runs on either side; refcount headers are out of scope.
   ~CString inline_ok both sides (exe dtors sHostName at 0x42d2ae;
   ours dtors both frame CStrings).
4. GetBuffer -- recorded both sides (0x7fcffe /
   ?GetBuffer@CString@@QAEPADH@Z): nGrow (= GetLength = 0x4010)
   compared at full width, receiver masked; scripted ret = the planted
   data pointer so both sides memcpy from the same source bytes.
5. Buffer build -- exe builds inline (length byte 0x42d173-0x42d17c,
   rep-stos memset 0x42d158-0x42d16e, rep-movs memcpy 0x42d19e-0x1ab);
   ours calls CRT _memset/_memcpy: ours-only stubs with action
   fill/copy + inline_ok perform the same writes (bytes compared via
   final state) and stay out of the streams.  dwSize = 0x4011 > 0x4000
   forces the operator-new arm in every set (exe [0x8abe0c] vs ours'
   0x4000 at 0x67da69), so pMessage comes from the bump allocator at
   the same address both sides.
6. GetSessionHosting -- exe inlines the byte test ([chitin+0x1033]
   != 1 at 0x42d1b2-0x42d1ba -> REQUEST arm); ours calls the real
   one-liner (ILT 0x41931c).  ours-only inline_ok stub, scripted ret =
   the same planted byte (c42cff0 doctrine).
7. Session-open guard -- the exe tests [chitin+0x1032] first
   (0x42d0a9) and jumps straight to the FALSE tail; ours has no
   counterpart call in this function (the guard lives inside
   GetHostPlayerName, which is stubbed).  No set plants session=0:
   the guard itself is not exercised, and ours' closed-session
   behaviour reduces to the same empty-name early-out via waiver 2.
8. Message constants -- exe reads its baked globals ([0x85e664]
   SEND_GUARANTEED, [0x84cf6e] MSG_TYPE_KICK_PLAYER, [0x84cf6f]/
   [0x84cf71] REQUEST/HOOFED_OUT); ours' definitions match
   (src/CMessage.cpp:535/541, src/CNetwork.cpp:68 -- verified in
   42D4E0), so no plant.
9. Location-miss leak -- ours' FIXME: pMessage leaks on the -1
   location early-out; the exe leaks it too (je straight into the
   dtor tail past destroy).  Symmetric leak on the same bump block.
10. Expected verdict -- the four body sets land EQUAL(state), not
   plain EQUAL: the exe's inline rep stos/movs zero+copy pMessage
   byte-granular (~12k one-byte writes) while ours' _memset/_memcpy
   stubs write dword chunks; final memory, call streams and ret all
   match, only the write sequence differs (same class as c402940).
"""
import struct
from pathlib import Path

EXE_G_CHITIN = 0x8CF6D8          # g_pChitin
EXE_NET_OPEN = 0x1032            # [chitin] cNetwork.m_bConnectionEstablished
EXE_NET_HOST = 0x1033            # [chitin] cNetwork.m_bIsHost
EXE_HOSTNUM = 0x10E0             # cNetwork fold: m_nHostPlayer (0x952+0x78e)
EXE_NEW = 0x7FC95B               # operator new
EXE_DEL = 0x7FC984               # operator delete
EXE_OPEQ = 0x7E7A54              # operator==(const CString&, LPCTSTR)
EXE_OPA_C = 0x7FCD07             # CString::operator=(const CString&)
EXE_OPA_P = 0x7FCD57             # CString::operator=(LPCTSTR)
EXE_GETBUF = 0x7FCFFE            # CString::GetBuffer(int)
EXE_DTOR = 0x7FCC1A              # CString::~CString
EXE_FPLN = 0x7A7360              # CNetwork::FindPlayerLocationByName
EXE_FPIDN = 0x7A72B0             # CNetwork::FindPlayerIDByName
EXE_KSS = 0x42D4E0               # CBaldurMessage::KickPlayerServerSupport
EXE_SSM = 0x7A84F0               # CNetwork::SendSpecificMessage
EXE_KP = 0x7A6D10                # CNetwork::KickPlayer
EXE_SLEEP_IAT = 0x84733C         # SleepEx IAT slot (stdcall callee-pops)

CASE = {
    'name': 'c42d070',
    'short': 'CBaldurMessage::KickPlayerRequest',
    'exe': 0x42D070,
    'ours': ('map', '?KickPlayerRequest@CBaldurMessage@@QAEEABVCString@@@Z'),
    'convention': 'thiscall',
    'this_class': 'CBaldurMessage',
    'this_size': 0x10,           # never dereferenced by either side
    'members': (),
    'field_mapped': False,
    'returns': 'u8',             # BOOLEAN: test/je tails + ret al both sides
    'extra': {
        'chitin_orig': EXE_G_CHITIN,
        'chitin_ours': ('map', '?g_pChitin@@3PAVCChitin@@A'),
        'new_orig': EXE_NEW,
        'new_ours': ('map', '??_U@YAPAXI@Z'),
        'del_orig': EXE_DEL,
        'del_ours': ('map', '??_V@YAXPAX@Z'),
        'opeq_orig': EXE_OPEQ,
        'opeq_ours': ('map', '?CStringCompare@@YAHPBD0@Z'),
        'opa_orig': EXE_OPA_C,
        'opa_ours': ('map', '??4CString@@QAEAAV0@ABV0@@Z'),
        'opap_orig': EXE_OPA_P,
        'opap_ours': ('map', '??4CString@@QAEAAV0@PBD@Z'),
        'gb_orig': EXE_GETBUF,
        'gb_ours': ('map', '?GetBuffer@CString@@QAEPADH@Z'),
        'ctd_orig': EXE_DTOR,
        'ctd_ours': ('map', '??1CString@@QAE@XZ'),
        'cto_ours': ('map', '??0CString@@QAE@XZ'),
        'ghost_ours': ('map', '?GetHostPlayerName@CNetwork'
                              '@@QAEXAAVCString@@@Z'),
        'gsh_ours': ('map', '?GetSessionHosting@CNetwork@@QAEEXZ'),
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

# opeq = the two op== gate verdicts in call order (ret 0 = je -> FALSE
# tail, ret 1 = fall through; shared polarity both sides, waiver 1);
# host = m_bIsHost byte; loc/pid = FindPlayerLocation/FindPlayerID rets.
GATES = [1, 1]                   # pass both name compares, reach the body
W = dict(open=1, host=0, opeq=GATES, loc=5, pid=7)
SETS = {
    'host-empty':        dict(W, opeq=[0]),      # sHostName == "" -> FALSE
    'host-eq-name':      dict(W, opeq=[1, 0]),   # gate2 fails -> FALSE
    'request-arm':       dict(W),                # REQUEST send + destroy
    'hosting-loc-miss':  dict(W, host=1, loc=-1),  # FALSE, pMessage leaks
    'hosting-kick-id0':  dict(W, host=1, pid=0),   # KickPlayer skipped
    'hosting-full-kick': dict(W, host=1),          # full relay + KickPlayer
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO                    # same block addresses both sides
    pack = struct.pack

    # ours-side offsets, read live (never literal): the exe offsets above
    # are listing literals; ours' must fold to the same guard bytes and
    # host-number slot -- pinned where the compiled code reads them.
    if side == 'ours':
        import layout
        pdb = Path(pe.path).with_suffix('.pdb')
        net_rel = layout.our_offsets(pdb, 'CChitin')['cNetwork'][0]
        net = layout.our_offsets(pdb, 'CNetwork')
        assert net_rel + net['m_bConnectionEstablished'][0] == EXE_NET_OPEN
        assert net_rel + net['m_bIsHost'][0] == EXE_NET_HOST
        assert net_rel + net['m_nHostPlayer'][0] == EXE_HOSTNUM

    # deterministic blobs, identical addresses both sides
    this = blk_alloc(CASE['this_size'])
    chitin = blk_alloc(0x2000)     # spans the guard/host bytes
    nameobj = blk_alloc(0x10)      # const CString& arg: 4-byte m_pchData
    namebuf = blk_alloc(0x4020)    # MFC header (len, alloc) + 0x4010 bytes
    data = namebuf + 8
    m = Machine(side, pe, addrs[side], 'thiscall', this, CASE['this_size'],
                [('sPlayerName', nameobj, 4, 'ref')])
    # 'ref': the pushed dword IS &nameobj (const CString&); the CString
    # object itself is one dword of m_pchData -> the planted buffer.
    m.uc.mem_write(nameobj, pack('<I', data))
    m.uc.mem_write(namebuf, pack('<II', 0x4010, 0x4011))
    m.uc.mem_write(data, b'P' * 0x4010 + b'\x00')

    m.uc.mem_write(addrs['chitin_' + side], pack('<I', chitin))
    m.uc.mem_write(chitin + EXE_NET_OPEN, bytes([inp['open']]))
    m.uc.mem_write(chitin + EXE_NET_HOST, bytes([inp['host']]))
    m.uc.mem_write(chitin + EXE_HOSTNUM, pack('<i', -1))

    def stub(name, addr, conv, nargs, pop, **kw):
        d = {'name': name, 'kind': 'code', 'addr': addr, 'conv': conv,
             'nargs': nargs, 'pop': pop}
        d.update(kw)
        m.add_stub(d)

    def opa_c(mach, raw):          # op=(const CString&): share src buffer
        src = int.from_bytes(mach.uc.mem_read(raw[1], 4), 'little')
        mach.uc.mem_write(raw[0], pack('<I', src))
        return src, None

    def opa_p(mach, raw):          # op=(LPCTSTR): point at the literal
        mach.uc.mem_write(raw[0], pack('<I', raw[1]))
        return raw[1], None

    def ctor(mach, raw):           # default ctor: seed the planted buffer
        mach.uc.mem_write(raw[0], pack('<I', data))
        return data, None

    # absorbed CString mechanics (waiver 3)
    stub('CString::operator=', addrs['opa_' + side], 'thiscall', 1, 4,
         action=opa_c)
    stub('CString::operator=(LPCTSTR)', addrs['opap_' + side], 'thiscall',
         1, 4, action=opa_p)
    stub('CString::~CString', addrs['ctd_' + side], 'thiscall', 0, 0,
         arg_masks=[0], default={'ret': 0}, inline_ok=True)
    if side == 'ours':
        stub('CString::CString', addrs['cto_ours'], 'thiscall', 0, 0,
             action=ctor)
        stub('CNetwork::GetHostPlayerName', addrs['ghost_ours'], 'thiscall',
             1, 4, default={'ret': 0}, inline_ok=True)
        stub('CNetwork::GetSessionHosting', addrs['gsh_ours'], 'thiscall',
             0, 0, default={'ret': inp['host']}, inline_ok=True)
        # CRT buffer build -- the exe runs these inline (rep stos/movs)
        stub('_memset', addrs['memset_ours'], 'cdecl', 3, 0,
             action='fill', inline_ok=True)
        stub('_memcpy', addrs['memcpy_ours'], 'cdecl', 3, 0,
             action='copy', inline_ok=True)

    # THE comparison verdicts (waiver 1), recorded: ret IS the verdict.
    stub('CString::operator==', addrs['opeq_' + side], 'cdecl', 2, 0,
         arg_masks=[0, 0], rets=list(inp['opeq']))

    # allocator + destroy (waiver 5): bump_new zeroes and returns the
    # same address both sides; delete hidden (exe nargs 1 / ours 2 raw).
    stub('operator new', addrs['new_' + side], 'cdecl', 1, 0,
         action='bump_new')
    stub('operator delete', addrs['del_' + side], 'cdecl',
         1 if side == 'orig' else 2, 0, action='free', inline_ok=True)

    # GetBuffer recorded (waiver 4): nGrow compared, receiver masked.
    stub('CString::GetBuffer', addrs['gb_' + side], 'thiscall', 1, 4,
         arg_masks=[0, None], default={'ret': data})

    # network callees, recorded
    stub('CNetwork::FindPlayerLocationByName', addrs['fpln_' + side],
         'thiscall', 2, 8, arg_masks=[0, 0, None], rets=[inp['loc']])
    stub('CNetwork::FindPlayerIDByName', addrs['fpidn_' + side],
         'thiscall', 2, 8, arg_masks=[0, 0, None], rets=[inp['pid']])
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
