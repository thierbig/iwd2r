# 0x43B380 CBaldurMessage::OnDeleteAreaResult(INT nMsgFrom, BYTE*
# pByteMessage, DWORD dwSize) -> BOOLEAN.
#
# exe map (iwd2.exe 0x43b380, ret 0xc):
#   0x43b39b  mov eax,[0x8cf6d8]            g_pChitin cell
#   0x43b3a1  mov al,[eax+0x1032] / 0x43b3a5 test / 0x43b3a9 je 0x43b49e
#             bail iff !m_bConnectionEstablished (combined chitin+cNetwork
#             offset 0x952+0x6e0)
#   0x43b3af  mov al,[eax+0x1033] / 0x43b3b5 test al,al / 0x43b3b7 je 0x43b49e
#             bail iff m_bIsHost == 0 -- any NONZERO host byte proceeds
#   0x43b3c3  mov esi,[0x85e670]            SPEC_MSG_HEADER_LENGTH image (=3)
#   0x43b3c9  mov al,[esi+ebx]              areaLen = pkt[3]
#   0x43b3d6  and edi,0xff                  clamp 0..255
#   0x43b3dd  lea ecx,[esi+ebx] / 0x43b3e5  call 0x7fa7f5
#             CString_ConstructWithLength(&sArea, pkt+4, areaLen)
#   0x43b3f1  mov dl,[esi+ebx]              vote = pkt[4+areaLen] (read
#             BEFORE the poll gate, both sides)
#   0x43b3ea  mov al,[ebp+0x73] / 0x43b3ef cmp al,1 / 0x43b400 jne 0x43b476
#             poll gate: m_bDeleteAreaPolling == TRUE
#   0x43b402  call 0x43b4c0 GetDeleteAreaString -> retbuf in eax (temp)
#   0x43b416  call 0x7e7a54 strcmp(sArea.m_pchData, temp.m_pchData)
#             neg/sbb/inc -> match iff ==0 (0x43b431 je 0x43b476 skips the
#             tally on mismatch)
#   0x43b443  call 0x7a7220 CNetwork::GetPlayerID(nMsgFrom) on [chitin+0x952]
#   0x43b44a  mov al,[0x84d59c]             vote-loop bound = image byte (6),
#             re-read each iteration (0x43b469); voters [this+0x82] stride
#             4, vote write [this+0x7c+i] at 0x43b463
#   0x43b482  Destruct sArea; 0x43b48a mov al,1; 0x43b49b ret 0xc
#   0x43b49e  bail: xor al,al ret 0xc (no dtors -- guards precede the ctor)
#
# ours map (0x686190, RelWithDebInfo build):
#   0x6861bb  mov eax,[0xecc280] (g_pChitin) / 0x6861c0 cmp byte
#             [eax+0x1032],0 / je bail -- same combined guard
#   0x6861cd  cmp byte [eax+0x1033],1 / 0x6861d4 jne bail -- was
#             `m_bIsHost != TRUE`: on a host byte of 2 ours returned FALSE
#             where the exe (test al,al) tallies the vote. FIXED to
#             `m_bIsHost == 0` (exe 0x43b3af/0x43b3b5/0x43b3b7); the
#             'host-2' set pins the exe semantics.
#   0x6861da  mov edi,[0xc63488]            SPEC_MSG_HEADER_LENGTH image (=3)
#   0x6861e6  areaLen / 0x6861f2 call CString(char const*, int) -- ours'
#             real compat ctor deep-copies through the malloc/memcpy/free
#             IAT seams
#   0x68620a  cmp byte [ebx+0x73],1         poll gate -- same
#   0x686210  lea eax,[ebp-0x14] / 0x686216 call GetDeleteAreaString (sret)
#   0x68621b-0x686242  ours INLINES the strcmp==0 byte compare over the two
#             real buffers; the exe calls CRT strcmp 0x7e7a54 -- stubbed
#             exe-side only (inline_ok), its rets scripted to agree with
#             the planted bytes' true comparison: both callers branch on
#             ==0 only (exe neg/sbb/inc 0x43b425, ours test esi,esi
#             0x68624f), the sign is unobservable
#   0x686251  mov ecx,[0xecc280] / 0x68625a lea ecx,[eax+0x952] / 0x686260
#             call GetPlayerID -- same receiver
#   0x686282  cmp ecx,6                     vote-loop bound -- the exe reads
#             image byte [0x84d59c] instead; the case asserts that byte is
#             6 so both sides run 6 iterations (ours' constant is the exe
#             bound's real value, never planted)
#   0x68628f  mov al,1 / 0x6862a2 ret 0xc; bail xor al,al
#
# fixture: the chitin block plants the two guard bytes at the asserted
# combined live offsets (both sides read them inline); pkt is a 'ref'
# block holding the 3-byte spec header + areaLen@+3 + area@+4 + vote@
# +4+areaLen; area_buf is the exe init_cstr plant target (ours' real ctor
# builds its own buffer with equal CONTENT, which is what ours' inline
# compare reads); blob is the shared m_sDeleteAreaString buffer the
# GetDeleteAreaString stub hands both sides ('ret':'arg0' -- the recorded
# ret normalizes to 'STACK*' both sides; the sret fill lands in the
# dropped stack lane but materializes, so ours' inline compare reads real
# bytes). dtors stubbed no-op both sides (exe 2 calls, ours 2 calls --
# traffic never compared, inline_ok). IAT malloc/free/memcpy for the live
# ours ctor (c43bf80/c438710 precedent).
import struct
from pathlib import Path

GUARD_OPEN_ORIG = 0x1032
GUARD_HOST_ORIG = 0x1033
POLLING_ORIG = 0x73
VOTES_ORIG = 0x7C
VOTERS_ORIG = 0x82

CASE = {
    'name': 'CBaldurMessage::OnDeleteAreaResult',
    'short': 'OnDeleteAreaResult',
    'exe': 0x43B380,
    'ours': ('map', '?OnDeleteAreaResult@CBaldurMessage@@QAEEHPAEI@Z'),
    'convention': 'thiscall',
    'this_class': 'CBaldurMessage',
    'this_size': 0xF8,
    'members': (),
    'field_mapped': False,
    'returns': 'u8',
    'extra': {
        'gchitin_orig': 0x8CF6D8,
        'gchitin_ours': ('map', '?g_pChitin@@3PAVCChitin@@A'),
        'hdrlen_orig': 0x85E670,
        'hdrlen_ours': ('map', '?SPEC_MSG_HEADER_LENGTH@CNetwork@@2HB'),
        # exe-only image byte: the exe's vote-loop bound (ours hardcodes 6)
        'maxp_orig': 0x84D59C,
        # exe-only CRT strcmp (ours inlines the byte compare)
        'cmp_orig': 0x7E7A54,
        'cwl_orig': 0x7FA7F5,
        'gdas_orig': 0x43B4C0,
        'gdas_ours': ('map', '?GetDeleteAreaString@CBaldurMessage@@QAE?AVCString@@XZ'),
        'gpid_orig': 0x7A7220,
        'gpid_ours': ('map', '?GetPlayerID@CNetwork@@QAEIH@Z'),
        'destruct_orig': 0x7FCC1A,
        'dtor_ours': ('map', '??1CString@@QAE@XZ'),
        'malloc_ours': ('import', 'malloc'),
        'free_ours': ('import', 'free'),
        'memcpy_ours': ('import', 'memcpy'),
    },
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, ESP0, Machine, blk_alloc
    if side == 'ours':
        import layout
        pdb = Path(pe.path).with_suffix('.pdb')
        net_rel = layout.our_offsets(pdb, 'CChitin')['cNetwork'][0]
        assert net_rel == 0x952
        net = layout.our_offsets(pdb, 'CNetwork')
        assert net_rel + net['m_bConnectionEstablished'][0] == GUARD_OPEN_ORIG
        assert net_rel + net['m_bIsHost'][0] == GUARD_HOST_ORIG
        bm = layout.our_offsets(pdb, 'CBaldurMessage')
        assert bm['m_bDeleteAreaPolling'][0] == POLLING_ORIG
        assert bm['m_pnDeleteAreaVotes'][0] == VOTES_ORIG
        assert bm['m_pnDeleteAreaVoters'][0] == VOTERS_ORIG

    BLK_PTR[0] = BLK_LO
    MALLOC_RET = ESP0 - 0x400
    size = max(CASE['this_size'], ctx.get('our_end') or 0)
    this = blk_alloc(size)
    chitin = blk_alloc(0x1100)
    pkt = blk_alloc(0x110)
    area_buf = blk_alloc(0x100)
    blob = blk_alloc(0x100)
    cell_from = blk_alloc(4)
    cell_size = blk_alloc(4)
    m = Machine(side, pe, addrs[side], 'thiscall', this, size, [
        ('msgfrom', cell_from, 4, 'val'),
        ('pkt', pkt, 0x110, 'ref'),
        ('dwsize', cell_size, 4, 'val'),
    ])

    # packet: 3-byte spec header, areaLen at +3, area at +4, vote at
    # +4+areaLen (exe 0x43b3c9/0x43b3e5/0x43b3f1; ours 0x6861e6/0x6861f2/
    # 0x686201)
    area = inp['area']
    assert 5 + len(area) <= 0x110 and len(area) + 1 <= 0x100
    m.set_arg('pkt', 0, b'\x01\x02\x03')
    m.set_arg('pkt', 3, bytes([len(area)]))
    m.set_arg('pkt', 4, area)
    m.set_arg('pkt', 4 + len(area), bytes([inp['vote']]))
    m.set_arg('msgfrom', 0, struct.pack('<i', inp['msgfrom']))
    m.set_arg('dwsize', 0, struct.pack('<I', inp['dwsize']))
    m.uc.mem_write(area_buf, area + b'\0')
    m.uc.mem_write(blob, inp['delarea'] + b'\0')
    m.uc.mem_write(this + VOTERS_ORIG, struct.pack('<6i', *inp['voters']))
    m.uc.mem_write(this + POLLING_ORIG, bytes([inp['polling']]))

    m.uc.mem_write(addrs['gchitin_' + side], struct.pack('<I', chitin))
    m.uc.mem_write(chitin + GUARD_OPEN_ORIG, bytes([inp['conn']]))
    m.uc.mem_write(chitin + GUARD_HOST_ORIG, bytes([inp['host']]))

    # image constants both sides read (never planted)
    assert m.uc.mem_read(addrs['hdrlen_' + side], 4) == struct.pack('<i', 3)
    if side == 'orig':
        # the exe's vote-loop bound is this image byte (0x43b44a, re-read
        # per iteration); ours hardcodes 6 -- the case pins them equal
        assert m.uc.mem_read(addrs['maxp_orig'], 1) == b'\x06'

    for spec in (
        # GetDeleteAreaString -> temp CString (exe retbuf-in-eax 0x43b402,
        # ours sret 0x686216): the stub fills the slot with the shared
        # blob pointer and hands back 'arg0'. Receiver (this) is the same
        # block both sides; the sret slot is per-side stack (masked).
        {'name': 'CBaldurMessage::GetDeleteAreaString', 'kind': 'code',
         'addr': addrs['gdas_' + side], 'conv': 'thiscall', 'nargs': 1,
         'pop': 4, 'arg_masks': [None, 0], 'ret': 'arg0',
         'default': {'writes': [(0, [blob])]}},
        # CNetwork::GetPlayerID on [chitin+0x952] (exe 0x43b443, ours
        # 0x686260): receiver is the same block both sides (compared);
        # nMsgFrom is compared; the mapped PLAYER_ID answers from the
        # fixture.
        {'name': 'CNetwork::GetPlayerID', 'kind': 'code',
         'addr': addrs['gpid_' + side], 'conv': 'thiscall', 'nargs': 1,
         'pop': 4, 'arg_masks': [None, None],
         'default': {'ret': inp['playerid']}},
    ):
        m.add_stub(spec)

    if side == 'orig':
        # exe CString traffic: ConstructWithLength plants area_buf through
        # ECX (0x43b3e5); destruct cascade (temp 0x43b42a, sArea 0x43b482).
        # Never compared (inline_ok).
        m.add_stub({'name': 'CString::construct-with-length', 'kind': 'code',
                    'addr': addrs['cwl_orig'], 'conv': 'thiscall',
                    'nargs': 2, 'pop': 8, 'arg_masks': [0, 0, 0],
                    'action': 'init_cstr', 'val': area_buf, 'ret': 0,
                    'inline_ok': True})
        m.add_stub({'name': 'CString::destruct', 'kind': 'code',
                    'addr': addrs['destruct_orig'], 'conv': 'thiscall',
                    'nargs': 0, 'pop': 0, 'arg_masks': [0],
                    'default': {'ret': 0}, 'inline_ok': True})
        # CRT strcmp (0x43b416): ours INLINES the byte compare over the
        # real buffers, so this stub is exe-only (inline_ok) and its
        # scripted ret agrees with the planted bytes' true comparison --
        # both callers branch on ==0 only, the sign is unobservable.
        m.add_stub({'name': 'strcmp', 'kind': 'code',
                    'addr': addrs['cmp_orig'], 'conv': 'cdecl',
                    'nargs': 2, 'pop': 0, 'arg_masks': [0, 0],
                    'rets': [0 if inp['area'] == inp['delarea'] else 1],
                    'inline_ok': True})
    else:
        # ours: dtor stubbed no-op (temp 0x686248 + sArea 0x68628a); the
        # live CString(char const*, int) ctor runs through the IAT seams
        # (c43bf80/c438710 precedent).
        m.add_stub({'name': 'CString::dtor', 'kind': 'code',
                    'addr': addrs['dtor_ours'], 'conv': 'thiscall',
                    'nargs': 0, 'pop': 0, 'arg_masks': [0],
                    'default': {'ret': 0}, 'inline_ok': True})
        m.add_stub({'name': 'CRT malloc', 'kind': 'iat',
                    'addr': addrs['malloc_ours'], 'conv': 'cdecl', 'nargs': 1,
                    'pop': 0, 'arg_masks': [None],
                    'default': {'ret': MALLOC_RET}, 'inline_ok': True})
        m.add_stub({'name': 'CRT free', 'kind': 'iat',
                    'addr': addrs['free_ours'], 'conv': 'cdecl', 'nargs': 1,
                    'pop': 0, 'arg_masks': [None],
                    'default': {'ret': 0}, 'inline_ok': True})
        # ours' live ctor memcpy must actually copy: the inline strcmp==0
        # loop (0x68621b-0x686242) reads the ctor's buffer, so a no-op stub
        # leaves zeros there and the accept sets would read as mismatch.
        # 'copy' materializes n bytes at dst (stack region -> dropped from
        # the diff) so ours' byte compare sees area+NUL as planted.
        m.add_stub({'name': 'CRT memcpy', 'kind': 'iat',
                    'addr': addrs['memcpy_ours'], 'conv': 'cdecl', 'nargs': 3,
                    'pop': 0, 'arg_masks': [None] * 3,
                    'action': 'copy', 'default': {'ret': 0},
                    'inline_ok': True})
    return m


BASE = dict(conn=1, host=1, polling=1, area=b'AR1000', delarea=b'AR1000',
            vote=0x79, msgfrom=3, playerid=3, voters=[3, 9, 3, 7, 3, 4],
            dwsize=0x14)
SETS = {
    # base: name match, voter slots 0/2/4 hold msgfrom 3 -> three vote
    # writes at this+0x7c/+0x7e/+0x80, TRUE
    'accept': dict(BASE),
    # area mismatch -> no GetPlayerID, no vote writes, still TRUE
    'mismatch-area': dict(BASE, delarea=b'AR2000'),
    # not polling: ctor + vote read still happen, no compare/GetPlayerID/
    # writes (exe jne 0x43b476, ours jne 0x686287)
    'not-polling': dict(BASE, polling=0),
    # closed session -> FALSE before any CString work
    'closed': dict(BASE, conn=0),
    # host byte 0 -> FALSE
    'not-host': dict(BASE, host=0),
    # host byte 2: the exe proceeds (test al,al at 0x43b3b5), ours used to
    # bail on != 1 (cmp/jne 0x6861cd/0x6861d4) -- the set that pins the
    # FIXED guard
    'host-2': dict(BASE, host=2),
    # no voter slot matches -> GetPlayerID runs, no vote writes
    'no-voter-match': dict(BASE, voters=[9, 9, 9, 9, 9, 9]),
    # negative PLAYER_ID: exe cmp edi,[esi] is bitwise (0x43b45b), ours
    # cmp dword likewise -> slot 5 write
    'playerid-neg': dict(BASE, playerid=-2, voters=[9, 9, 9, 9, 9, -2]),
    # empty area name: ctor len 0, "" == "" -> match arm still runs
    'arealen-0': dict(BASE, area=b'', delarea=b'', vote=0xFF),
    # dwSize is never read by either side (exe pops it with ret 0xc)
    'dwsize-ignored': dict(BASE, dwsize=0),
}
