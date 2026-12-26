# emu case 0x43BF80 CBaldurMessage::OnVersionServer -- version-control
# handshake on the client side of a connection.
#
# exe map (iwd2.exe, VC6, SEH frame 0x43bf80..0x43c2aa, `ret 0xc`):
#   entry gates (g_pChitin cell 0x8cf6d8, receiver arithmetic inline):
#     0x43bf9d  mov ecx,[0x8cf6d8]
#     0x43bfa3  mov al,[ecx+0x1032]   ; GetSessionOpen byte
#     0x43bfab  je 0x43c296           ; closed -> FALSE (quiet destruct tail,
#                                     ;   ret 0xc at 0x43c2aa)
#     0x43bfb2  mov cl,[ecx+0x1033]   ; GetSessionHosting byte
#     0x43bfbd  cmp cl,bl (bl=1)      ; hosting -> same FALSE tail
#   CString locals (all in the dropped stack region):
#     0x43bfc5  mov eax,[0x8c1758]    ; empty-data static, inline default ctor
#     0x43bfca  mov [esp+0x10],eax    ; sClientVersion.m_pchData = empty
#     0x43bfce  push 0x8fb940; lea ecx,[esp+0x20]; call 0x7fc98f  ; sVersion =
#                                     ;   CChitin::m_sVersionNumber copy
#     0x43bfe4  push 0x8fb938; ...; call 0x7fc98f  ; sBuild = m_sBuildNumber
#     0x43c00f  call 0x7e7b99 _sscanf ; sscanf(sVersion, "%d, %d",
#                                     ;   &nMajor, &nMinor), ret unchecked
#     0x43c030  call 0x7faee8 CString_Format ; sClientVersion.Format(
#                                     ;   "v%d.%d.%s", nMajor, nMinor, sBuild)
#   packet walk (N=[0x85e670] SPEC_MSG_HEADER_LENGTH, TPS=[0x8b9e48] dword):
#     0x43c035/0x43c03a static reads; L = pkt[N+1] (0x43c047, clamped
#     `and ebp,0xff` 0x43c05a); suffix = pkt[N+2..N+2+L) via
#     0x43c069 call 0x7fa7f5 CString_ConstructWithLength(sServerVersion,
#     pkt+N+2, L); compare 0x43c07f call 0x7e7a54 strcmp over the two
#     locals' m_pchData.
#   arms (bl=1 from 0x43bfb8):
#     mismatch 0x43c08b..0x43c0d9: [esi+0xe5]=1 (0x43c097),
#       [esi+0xee]=1 (0x43c09d), temp Construct 0x43c0a3 +
#       SetVersionControlShutdownServerString 0x43c2f0 @0x43c0aa,
#       Construct 0x43c0bb + ...ClientString 0x43c340 @0x43c0c2,
#       CloseSession(TRUE) receiver [g_pChitin]+0x952 @0x43c0d4, ret 0
#     expansion 0x43c0f2..0x43c1a0: two Format("%d") 0x43c126/0x43c13a,
#       [esi+0xe5]=1 (0x43c119), [esi+0xee]=2 (0x43c11f), Set x2
#       0x43c154/0x43c16c, second [esi+0xe5]=1 (0x43c171) before
#       CloseSession 0x43c184, ret 0
#     frame-rate 0x43c1a5..0x43c25b: framerate dword vs TPS dword,
#       je 0x43c2ad quiet; else two Format("%d") 0x43c1de/0x43c1f1,
#       [esi+0xe5]=1 (0x43c1d1), [esi+0xee]=3 (0x43c1d7 -- THE FIX: ours
#       wrote reason 2 here, consumers CScreenConnection.cpp:5124 /
#       CScreenStart.cpp:518 map case 3 -> strref 1614), Set x2
#       0x43c20b/0x43c223, second [esi+0xe5]=1 (0x43c228) before
#       CloseSession 0x43c23b, ret 0
#     quiet 0x43c2ad: destruct cascade, mov al,bl (0x43c2e7) -> ret 1
#   this = CBaldurMessage in esi; m_bVersionControlShutdown = +0xe5,
#   m_nVersionControlShutdownReason = +0xee (ours' CMessage.h annotates the
#   same frozen offsets) -> compared as 'this' writes.
#
# fixture: chitin block spans +0x1032/+0x1033 (exe seeds the conn/host
# bytes; ours answers them from the GetSessionOpen/GetSessionHosting stubs
# -- inline deref vs stub call, waived ours-side inline_ok).
# SPEC_MSG_HEADER_LENGTH=8 and TPS=30 are seeded into BOTH sides' statics
# (exe dword-reads
# TPS at 0x43c03a, so all four bytes are planted symmetrically). pkt block
# is the pByteMessage arg ('ref'): pkt[9]=L, pkt[10:10+L]=suffix,
# pkt[10+L]=expansion byte, pkt[11+L:15+L]=framerate dword, per ours' cnt
# walk and the exe's edi walk (identical addressing; a wrong walk shows as
# DIFF, not as vacuous pass). ver_buf/suffix_buf hold the planted strings;
# the Format stub plants ver_buf's pointer through the dest& arg so
# sClientVersion.m_pchData points at the planted "v%d" rendering on both
# sides (exe's inline default ctor first stores 0x8c1758, ours' stubbed
# default ctor stores nothing -- the plant normalizes both), and the
# ConstructWithLength stub uses the init_cstr action to plant suffix_buf
# into sServerVersion. sscanf stub writes nMajor=1/nMinor=3 through the
# &n slots; the Format stub deref-compares only the fmt literal and the
# first value slot (arg2 = nMajor / the arm's value -- push order is
# right-to-left on both compilers).
#
# compare stub: the arm gate branches ONLY on !=0 (exe 0x43c085
# test eax,eax / jne 0x43c08b; ours the same !=0 branch), so the sign of
# the compare is unobservable behavior -- and the compilers push the two
# CStrings in opposite order (exe arg0 = sServerVersion 0x43c06e..7f,
# ours arg0 = sClientVersion), which flips the sign of a live byte
# compare (+1 vs -1) on identical planted bytes. The stub therefore
# scripts the exe-canonical signed compare of the planted buffers per
# set (c4297c0 precedent): zero/non-zero stays fixture-driven, so the
# arm choice is still honestly exercised, and both sides' recorded ret
# is the same exe-canonical value.
#
# ours-side live code: ONLY the real CString(char const*, int) ctor for
# sServerVersion runs (deep copy through the bound malloc/memcpy/free IAT
# stubs, buffer at MALLOC_RET, per the c438710 precedent); every other
# CString op is stubbed no-op on both sides, so sVersion/sBuild keep
# zeroed m_pchData symmetrically and sscanf's arg0 / Format's sBuild slot
# are masked.
#
# waivers: exe's VC6 CString traffic (CString_Construct 0x7fc98f x4 on the
# shutdown arms, ConstructWithLength 0x7fa7f5, Destruct 0x7fcc1a) is
# inline_ok exe-side vs ours' stubbed compat ctor/dtor traffic inline_ok
# ours-side; ours' GetSessionOpen/GetSessionHosting calls inline_ok vs the
# exe's inline byte reads; CRT malloc/free/memcpy iat stubs inline_ok both
# sides (ours-only live code); SetVersionControlShutdown*String take the
# CString by value -> the temp& arg is masked (exe builds it via a stubbed
# Construct, ours via its stubbed copy ctor); CloseSession receiver
# normalizes natively ('blk+0x952' both sides -- exe `add ecx,0x952`
# 0x43c17e/0x43c235, ours lea [eax+0x952]); nMsgFrom/dwSize are never
# read by either side (undriven, seeded for the ret 0xc cleanup).
# undriven: the [esp+0x40]-style SEH scope-state byte writes are stack
# traffic (dropped); the exe's `and ebp,0xff` L clamp is only exercised
# with L<=8.
import struct

CASE = {
    'name': 'CBaldurMessage::OnVersionServer',
    'short': 'OnVersionServer',
    'exe': 0x43BF80,
    'ours': ('map', '?OnVersionServer@CBaldurMessage@@QAEEHPAEI@Z'),
    'convention': 'thiscall',
    'this_class': 'CBaldurMessage',
    'this_size': 0xF8,
    'members': (),
    'field_mapped': False,
    'returns': 'u8',
    'extra': {
        'chitin_orig': 0x8CF6D8,
        'chitin_ours': ('map', '?g_pChitin@@3PAVCChitin@@A'),
        'spec_orig': 0x85E670,
        'spec_ours': ('map', '?SPEC_MSG_HEADER_LENGTH@CNetwork@@2HB'),
        'tps_orig': 0x8B9E48,
        'tps_ours': ('map', '?TIMER_UPDATES_PER_SECOND@CChitin@@2IA'),
        'sc_orig': 0x7E7B99,
        'sc_ours': ('map', '_sscanf'),
        'cmp_orig': 0x7E7A54,
        'cmp_ours': ('map', '?CStringCompare@@YAHPBD0@Z'),
        'fmt_orig': 0x7FAEE8,
        'fmt_ours': ('map', '?FormatPrintf@CString@@AAAXPBDZZ'),
        'setsrv_orig': 0x43C2F0,
        'setsrv_ours': ('map',
                        '?SetVersionControlShutdownServerString@CBaldurMessage@@QAEXVCString@@@Z'),
        'setcli_orig': 0x43C340,
        'setcli_ours': ('map',
                        '?SetVersionControlShutdownClientString@CBaldurMessage@@QAEXVCString@@@Z'),
        'cses_orig': 0x7A5A20,
        'cses_ours': ('map', '?CloseSession@CNetwork@@QAEXE@Z'),
        'construct_orig': 0x7FC98F,
        'cwl_orig': 0x7FA7F5,
        'destruct_orig': 0x7FCC1A,
        'copyctor_ours': ('map', '??0CString@@QAE@ABV0@@Z'),
        'defctor_ours': ('map', '??0CString@@QAE@XZ'),
        'dtor_ours': ('map', '??1CString@@QAE@XZ'),
        'gso_ours': ('map', '?GetSessionOpen@CNetwork@@QAEEXZ'),
        'gsh_ours': ('map', '?GetSessionHosting@CNetwork@@QAEEXZ'),
        'malloc_ours': ('import', 'malloc'),
        'free_ours': ('import', 'free'),
        'memcpy_ours': ('import', 'memcpy'),
    },
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, ESP0, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO
    MALLOC_RET = ESP0 - 0x400
    size = max(CASE['this_size'], ctx.get('our_end') or 0)
    this = blk_alloc(size)
    chitin = blk_alloc(0x1040)
    pkt = blk_alloc(0x40)
    ver_buf = blk_alloc(0x10)
    suffix_buf = blk_alloc(0x10)
    cell_from = blk_alloc(4)
    cell_size = blk_alloc(4)
    m = Machine(side, pe, addrs[side], 'thiscall', this, size, [
        ('msgfrom', cell_from, 4, 'val'),
        ('pkt', pkt, 0x40, 'ref'),
        ('dwsize', cell_size, 4, 'val'),
    ])

    # packet layout for SPEC_MSG_HEADER_LENGTH = 8 (see header): length
    # byte at +9, suffix at +10, expansion byte, framerate dword.
    L = len(inp['suffix'])
    assert 11 + L + 4 <= 0x40
    m.set_arg('pkt', 9, bytes([L]))
    m.set_arg('pkt', 10, inp['suffix'])
    m.set_arg('pkt', 10 + L, bytes([inp['expansion']]))
    m.set_arg('pkt', 11 + L, struct.pack('<I', inp['framerate']))
    m.set_arg('msgfrom', 0, struct.pack('<I', 1))
    m.set_arg('dwsize', 0, struct.pack('<I', 0x20))
    m.uc.mem_write(ver_buf, inp['ver'] + b'\0')
    m.uc.mem_write(suffix_buf, inp['suffix'] + b'\0')

    if side == 'orig':
        m.uc.mem_write(addrs['chitin_orig'], struct.pack('<I', chitin))
        m.uc.mem_write(chitin + 0x1032, bytes([inp['conn']]))
        m.uc.mem_write(chitin + 0x1033, bytes([inp['host']]))
        m.uc.mem_write(addrs['spec_orig'], struct.pack('<i', 8))
        # exe dword-reads TPS (0x43c03a); plant all four bytes symmetrically
        m.uc.mem_write(addrs['tps_orig'], struct.pack('<I', 30))
    else:
        m.uc.mem_write(addrs['chitin_ours'], struct.pack('<I', chitin))
        m.uc.mem_write(addrs['spec_ours'], struct.pack('<i', 8))
        m.uc.mem_write(addrs['tps_ours'], struct.pack('<I', 30))

    for spec in (
        # sscanf(sVersion, "%d, %d", &nMajor, &nMinor): pointers into each
        # frame are masked; fmt literal deref-compared; writes nMajor=1,
        # nMinor=3 through the &n slots (exe 0x43c00f, ours _sscanf; ret
        # unchecked by both).
        {'name': 'sscanf', 'kind': 'code', 'addr': addrs['sc_' + side],
         'conv': 'cdecl', 'nargs': 4, 'pop': 0,
         'arg_masks': [0, 0, 0, 0],
         'arg_cstr': [False, True, False, False],
         'default': {'ret': 2, 'writes': [(2, [(1, 4)]), (3, [(3, 4)])]}},
        # the arm gate (exe 0x43c07f over the locals' m_pchData, ours
        # CStringCompare): scripted exe-canonical signed compare -- see
        # the header (sign unobservable: caller branches on !=0 only;
        # compilers push the operands in opposite order).
        {'name': 'strcmp', 'kind': 'code', 'addr': addrs['cmp_' + side],
         'conv': 'cdecl', 'nargs': 2, 'pop': 0, 'arg_masks': [0, 0],
         'rets': [0 if inp['suffix'] == inp['ver']
                  else (-1 if inp['suffix'] < inp['ver'] else 1)]},
        # CString::Format: arg0 is the dest& (exe) / stack-passed this
        # (ours) -- the same local address either way; the stub plants
        # ver_buf as the local's m_pchData so the strcmp sees the planted
        # rendering. fmt literal deref-compared; value slot arg2 compared
        # (nMajor=1, expansion, framerate, TPS); remaining slots masked
        # (sBuild pointer / padding).
        {'name': 'CString::Format', 'kind': 'code',
         'addr': addrs['fmt_' + side], 'conv': 'cdecl', 'nargs': 5,
         'pop': 0, 'arg_masks': [0, 0, None, 0, 0],
         'arg_cstr': [False, True, False, False, False],
         'default': {'ret': 0, 'writes': [(0, [(ver_buf, 4)])]}},
        # by-value CString params: temp& masked (exe builds it via the
        # stubbed Construct, ours via its stubbed copy ctor); receiver is
        # this on both sides.
        {'name': 'CBaldurMessage::SetVersionControlShutdownServerString',
         'kind': 'code', 'addr': addrs['setsrv_' + side],
         'conv': 'thiscall', 'nargs': 1, 'pop': 4,
         'arg_masks': [None, 0], 'default': {'ret': 0}},
        {'name': 'CBaldurMessage::SetVersionControlShutdownClientString',
         'kind': 'code', 'addr': addrs['setcli_' + side],
         'conv': 'thiscall', 'nargs': 1, 'pop': 4,
         'arg_masks': [None, 0], 'default': {'ret': 0}},
        # CloseSession(TRUE): receiver normalizes natively to blk+0x952 on
        # both sides (exe add ecx,0x952 @0x43c17e/0x43c235, ours lea
        # [eax+0x952]); the TRUE arg is compared.
        {'name': 'CNetwork::CloseSession', 'kind': 'code',
         'addr': addrs['cses_' + side], 'conv': 'thiscall', 'nargs': 1,
         'pop': 4, 'arg_masks': [None, None], 'default': {'ret': 0}},
    ):
        m.add_stub(spec)

    if side == 'orig':
        # VC6 CString traffic: by-value copy ctor, ConstructWithLength
        # (plants suffix_buf as sServerVersion.m_pchData through ECX),
        # destruct cascade. Never compared (inline_ok).
        m.add_stub({'name': 'CString::construct', 'kind': 'code',
                    'addr': addrs['construct_orig'], 'conv': 'thiscall',
                    'nargs': 1, 'pop': 4, 'arg_masks': [0, 0],
                    'default': {'ret': 0}, 'inline_ok': True})
        m.add_stub({'name': 'CString::construct-with-length', 'kind': 'code',
                    'addr': addrs['cwl_orig'], 'conv': 'thiscall',
                    'nargs': 2, 'pop': 8, 'arg_masks': [0, 0, 0],
                    'action': 'init_cstr', 'val': suffix_buf, 'ret': 0,
                    'inline_ok': True})
        m.add_stub({'name': 'CString::destruct', 'kind': 'code',
                    'addr': addrs['destruct_orig'], 'conv': 'thiscall',
                    'nargs': 0, 'pop': 0, 'arg_masks': [0],
                    'default': {'ret': 0}, 'inline_ok': True})
    else:
        # ours: compat ctor/dtor traffic stubbed no-op so sVersion/sBuild
        # keep zeroed m_pchData (exe keeps its locals zeroed the same way
        # via its stubbed Construct); the ONLY live ours code is the real
        # CString(char const*, int) for sServerVersion, bound below.
        m.add_stub({'name': 'CString::copy-ctor', 'kind': 'code',
                    'addr': addrs['copyctor_ours'], 'conv': 'thiscall',
                    'nargs': 1, 'pop': 4, 'arg_masks': [0, 0],
                    'default': {'ret': 0}, 'inline_ok': True})
        m.add_stub({'name': 'CString::default-ctor', 'kind': 'code',
                    'addr': addrs['defctor_ours'], 'conv': 'thiscall',
                    'nargs': 0, 'pop': 0, 'arg_masks': [0],
                    'default': {'ret': 0}, 'inline_ok': True})
        m.add_stub({'name': 'CString::dtor', 'kind': 'code',
                    'addr': addrs['dtor_ours'], 'conv': 'thiscall',
                    'nargs': 0, 'pop': 0, 'arg_masks': [0],
                    'default': {'ret': 0}, 'inline_ok': True})
        # session gates answer from the seeded fixture (exe reads the
        # chitin bytes inline).
        m.add_stub({'name': 'CNetwork::GetSessionOpen', 'kind': 'code',
                    'addr': addrs['gso_ours'], 'conv': 'thiscall',
                    'nargs': 0, 'pop': 0, 'arg_masks': [None],
                    'default': {'ret': inp['conn']}, 'inline_ok': True})
        m.add_stub({'name': 'CNetwork::GetSessionHosting', 'kind': 'code',
                    'addr': addrs['gsh_ours'], 'conv': 'thiscall',
                    'nargs': 0, 'pop': 0, 'arg_masks': [None],
                    'default': {'ret': inp['host']}, 'inline_ok': True})
        # IAT seams for the live (pch, len) ctor (c438710 precedent).
        for nm, addr, ret, n in (('CRT malloc', addrs['malloc_ours'],
                                  MALLOC_RET, 1),
                                 ('CRT free', addrs['free_ours'], 0, 1),
                                 ('CRT memcpy', addrs['memcpy_ours'], 0, 3)):
            m.add_stub({'name': nm, 'kind': 'iat', 'addr': addr,
                        'conv': 'cdecl', 'nargs': n, 'pop': 0,
                        'arg_masks': [None] * n, 'default': {'ret': ret},
                        'inline_ok': True})
    return m


BASE = dict(conn=1, host=0, suffix=b'v1.3.abc', ver=b'v1.3.abc',
            expansion=0, framerate=30)
SETS = {
    # closed session -> FALSE before any CString work, no calls
    'conn-closed': dict(BASE, conn=0),
    # hosting -> FALSE, no calls
    'hosting': dict(BASE, host=1),
    # server version differs -> shutdown reason 1, Set x2 + CloseSession
    'suffix-mismatch': dict(BASE, ver=b'v1.3.xyz'),
    # expansion byte set -> shutdown reason 2, two "%d" Formats, Set x2 +
    # CloseSession (both sides write [0xe5] twice on this arm)
    'expansion': dict(BASE, expansion=5),
    # frame-rate mismatch (25 vs TPS 30) -> shutdown reason 3: THE FIX,
    # ours wrote 2 here before; two "%d" Formats, Set x2 + CloseSession
    'framerate': dict(BASE, framerate=25),
    # versions equal, expansion 0, frame rate == TPS -> quiet TRUE after
    # sscanf/Format/compare (compare returns 0, no this-writes)
    'quiet': dict(BASE),
    # zero-length server version -> mismatch arm via L=0 addressing
    'len-zero': dict(BASE, suffix=b'', ver=b'v1.4.ab'),
}
