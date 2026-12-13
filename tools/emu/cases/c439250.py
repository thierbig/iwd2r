"""0x439250 CBaldurMessage::OnLeaveAreaNameAnnounce(LONG nMsgFrom, BYTE* pByteMessage, DWORD dwSize).

The host's LEAVE_AREA_NAME announce to the other machines (survey 124) --
the same wire as 0x438BF0's request arm, minus everything that made the
request conditional: NO feedback block (no sub_518560/sub_5186A0/
GetShare/FeedBack/ReleaseShare), NO permit gates (no blocking flag, no
world pause, no save-mode, no GetPermission, no host-permitted dialog)
and NO reply (no SendSpecificMessage / static buffer).  The whole flow:

    if (!cNetwork.m_bConnectionEstablished [+0x1032]) return FALSE;
    if ( cNetwork.m_bIsHost [+0x1033] == 1)           return FALSE;
        (exe bail dtors sPlayerName only -- sAreaName not built yet)
    GetPlayerName(nMsgFrom, sPlayerName);             (chitin+0x952)
    -- wire (SPEC_MSG_HEADER_LENGTH [0x85E670] = 3, image):
    pid1 = DWORD +0; oid1 = DWORD +4; pid2 = DWORD +8; oid2 = DWORD +12;
    areaLen = BYTE +16; chars at +17
    nCharacterId = game->m_cRemoteObjectArray (exe [baldur+0x1C54]+0x375A
        / ours GetObjectGame()->GetRemoteObjectArray())
        .Find(pid1, oid1, &out) ? out : INVALID ([0x851878] = -1, image)
    nTriggerId = same Find on (pid2, oid2) ? out : INVALID
    sAreaName = CString(chars, areaLen)      (exe ctorptrlen 0x7FA7F5)
    temp = CString(sAreaName)                (exe ctorcopy 0x7FC98F staged
        straight into sub_5C4AD0's outgoing 3rd-arg slot)
    game->sub_5C4AD0(nCharacterId, nTriggerId, temp);  (GetObjectsGame
        0x40CB10 on ds:0x8CF6DC supplies the receiver)
    dtors sAreaName, sPlayerName; return TRUE            (ret 0xC)

Comparison surface = the stub stream with wire-derived args, the u8
return and the two Find out-writes.  No image watch: nothing is written
back into the PE image (the request arm's STATICBUFFER reply is absent).

Masks (width/frame only):
* Find &out and GetPlayerName &sPlayerName: per-side frame slots (exe
  reuses the dead nMsgFrom incoming slot for Find's out, ours uses its
  own locals).
* Find/GetPlayerName receivers: the exe embeds the array at ITS offset
  (game+0x375A, inline [baldur+0x1C54]), ours goes through
  GetObjectGame()->GetRemoteObjectArray() (game+0x3728 via the ours-only
  accessor stubs) -- mask[0] on those calls.
* sub_5C4AD0's by-value CString slot mask 0: ctorcopy-staged per side,
  never written under the stubbed ctors (c43a470 rule).

Shape asymmetries, stub/compare-level (never restructure ours):
* Ours declares sAreaName with CString(char*,BYTE) and passes it by
  value to sub_5C4AD0 (ctorcopy temp + callee dtor); the exe does the
  same ctorptrlen + ctorcopy-into-arg-slot dance -- but the *counts*
  along the bail/reaching paths differ (exe bail dtors sPlayerName,
  ours' guard return has no locals alive yet).  cstringdtor inline_ok.
* Ours re-fires GetObjectGame + the GetRemoteObjectArray accessor per
  Find and per sub_5C4AD0; the exe loads [baldur+0x1C54] inline twice
  and never calls 0x40CB10 -- getgame/accessor stubs inline_ok ours-side,
  exe never emits those calls (stub simply unused on the orig side).
* ours' Find writes its LONG out-param through the SHORT& declared
  signature; only the ret drives the branch on both sides, the out slot
  is masked.

Per-side offsets: the chitin embedding (cNetwork 0x952) and the guard
bytes 0x1032/0x1033 agree (asserted).  The remote-object-array embed
drifts (exe game+0x375A vs ours game+0x3728) -- resolved live per side;
the receiver ride is masked, the stub rets carry the decision.

Image constants asserted, never planted: SPEC_MSG_HEADER_LENGTH
[0x85E670]=3, INVALID_INDEX [0x851878]=-1.

Expected verdicts: the two guard bails land EQUAL (AL=0 both sides, the
exe's lone bail dtor swallowed by inline_ok); every reaching set lands
EQUAL -- no image writes anywhere on this path.
"""

import struct
from pathlib import Path

# exe side: frozen offsets.  ours side: resolved live in build().
GUARD_OPEN_ORIG = 0x1032   # CChitin::cNetwork + CNetwork::m_bConnectionEstablished
GUARD_HOST_ORIG = 0x1033   # + CNetwork::m_bIsHost

CASE = {
    'name': 'CBaldurMessage::OnLeaveAreaNameAnnounce',
    'short': 'BaldurMessage::OnLeaveAreaNameAnnounce',
    'exe': 0x439250,
    'ours': ('map', '?OnLeaveAreaNameAnnounce@CBaldurMessage@@QAEEHPAEI@Z'),
    'convention': 'thiscall',
    'this_class': 'CBaldurMessage',
    'this_size': 0x88,
    'members': (),
    'field_mapped': False,
    'extra': {
        'gchitin_orig': 0x8CF6D8,
        'gchitin_ours': ('map', '?g_pChitin@@3PAVCChitin@@A'),
        'gbaldur_orig': 0x8CF6DC,
        'gbaldur_ours': ('map', '?g_pBaldurChitin@@3PAVCBaldurChitin@@A'),
        'getplayername_orig': 0x7A7240,
        'getplayername_ours': ('map', '?GetPlayerName@CNetwork@@QAEXHAAVCString@@@Z'),
        'find_orig': 0x59B300,
        'find_ours': ('map', '?Find@CGameRemoteObjectArray@@QAEHIHAAH@Z'),
        'getgame_orig': 0x40CB10,
        'getgame_ours': ('map', '?GetObjectGame@CBaldurChitin@@QAEPAVCInfGame@@XZ'),
        'trans_orig': 0x5C4AD0,
        'trans_ours': ('map', '?sub_5C4AD0@CInfGame@@QAEXHHVCString@@@Z'),
        'ctorptrlen_orig': 0x7FA7F5,
        'ctorptrlen_ours': ('map', '??0CString@@QAE@PBDH@Z'),
        'ctorcopy_orig': 0x7FC98F,
        'ctorcopy_ours': ('map', '??0CString@@QAE@ABV0@@Z'),
        'cstringdtor_orig': 0x7FCC1A,
        'cstringdtor_ours': ('map', '??1CString@@QAE@XZ'),
        # ours-only: exe inlines these (empty-global init of sPlayerName,
        # flat member loads through [baldur+0x1C54]+0x375A)
        'ctordef_ours': ('map', '??0CString@@QAE@XZ'),
        # header inline: a build that inlines every use emits no
        # out-of-line body, and the stub below is skipped
        'rroa_ours': ('map?', '?GetRemoteObjectArray@CInfGame@@'
                      'QAEPAVCGameRemoteObjectArray@@XZ'),
        # image constants: asserted live, never planted
        'hdrlen_orig': 0x85E670,
        'invalid_orig': 0x851878,
    },
    'image': [],
    'returns': 'u8',
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    # -- per-side member offsets ------------------------------------------
    # The chitin embedding (cNetwork 0x952) and the session-guard bytes
    # 0x1032/0x1033 agree between exe and ours (asserted).  The remote
    # object array embed drifts (exe game+0x375A vs ours game+0x3728):
    # the exe reads [baldur+0x1C54] inline and walks game+0x375A, ours
    # goes through GetObjectGame()->GetRemoteObjectArray() -- the receiver
    # ride is arg_mask[0]-masked, so only ours' rroa stub needs the live
    # offset (it returns game+rmt_off).
    if side == 'ours':
        import layout
        pdb = Path(pe.path).with_suffix('.pdb')
        net_rel = layout.our_offsets(pdb, 'CChitin')['cNetwork'][0]
        assert net_rel == 0x952
        net = layout.our_offsets(pdb, 'CNetwork')
        assert net_rel + net['m_bConnectionEstablished'][0] == GUARD_OPEN_ORIG
        assert net_rel + net['m_bIsHost'][0] == GUARD_HOST_ORIG
        rmt_off = layout.our_offsets(pdb, 'CInfGame')['m_cRemoteObjectArray'][0]
    else:
        rmt_off = 0x375A

    area_s = inp['area']
    la = len(area_s)
    BLK_PTR[0] = BLK_LO
    # ONE shared fixture block serves chitin AND baldur AND game
    # (c434d80 pattern; the extents would overflow the block pool).  The
    # planted offsets never collide: 0x1032/0x1033 guards, 0x1C54 m_pGame.
    size = max(CASE['this_size'], ctx.get('our_end') or 0)
    this = blk_alloc(size)
    nmsgfrom = blk_alloc(4)
    pdata = blk_alloc(0x40)
    dwsize = blk_alloc(4)
    strb = blk_alloc(0x20)                  # fake CStringData target
    hub = blk_alloc(0x1100)
    chitin = baldur = game = hub
    data_ptr = strb + 12
    m = Machine(side, pe, addrs[side], 'thiscall', this, size,
                [('nMsgFrom', nmsgfrom, 4, 'val'),
                 ('pByteMessage', pdata, 0x40, 'ref'),
                 ('dwSize', dwsize, 4, 'val')])

    # -- image constants (asserted, never planted) ------------------------
    if side == 'orig':
        for nm, val in (('hdrlen_orig', 3), ('invalid_orig', -1)):
            assert m.uc.mem_read(addrs[nm], 4) == struct.pack('<i', val)

    # -- plants ------------------------------------------------------------
    m.set_arg('nMsgFrom', 0, struct.pack('<i', inp['msgFrom']))
    wire_len = 3 + 4 + 4 + 4 + 4 + 1 + la
    m.set_arg('dwSize', 0, struct.pack('<I', wire_len))
    m.uc.mem_write(pdata + 0, b'\x01\x02\x03')               # spec header
    m.uc.mem_write(pdata + 3, struct.pack('<i', inp['pid']))
    m.uc.mem_write(pdata + 7, struct.pack('<i', inp['oid']))
    m.uc.mem_write(pdata + 0xB, struct.pack('<i', inp['pid2']))
    m.uc.mem_write(pdata + 0xF, struct.pack('<i', inp['oid2']))
    m.uc.mem_write(pdata + 0x13, struct.pack('<B', la))
    m.uc.mem_write(pdata + 0x14, area_s)
    m.uc.mem_write(addrs['gchitin_' + side], struct.pack('<I', chitin))
    m.uc.mem_write(addrs['gbaldur_' + side], struct.pack('<I', baldur))
    # session guards: same bytes at the same addresses both sides (asserted)
    m.uc.mem_write(chitin + GUARD_OPEN_ORIG, struct.pack('<B', inp['open']))
    m.uc.mem_write(chitin + GUARD_HOST_ORIG, struct.pack('<B', inp['host']))
    # m_pGame back-pointer: the exe inlines [baldur+0x1C54]; ours never
    # reads it (GetObjectGame stub supplies the game pointer)
    m.uc.mem_write(baldur + 0x1C54, struct.pack('<I', game))

    # -- stubs -------------------------------------------------------------
    m.add_stub({'name': 'CNetwork::GetPlayerName', 'kind': 'code',
                'addr': addrs['getplayername_' + side], 'conv': 'thiscall',
                'nargs': 2, 'pop': 8,
                'arg_masks': [None, None, 0],   # &sPlayerName: per-side frame
                'default': {'ret': 1, 'writes': [(1, [data_ptr])]}})
    find_writes = [[(2, [inp['charId']])] for _ in inp.get('find_rets')
                   or (1,)]
    find_kwargs = ({} if 'find_rets' not in inp else
                   {'rets': list(inp['find_rets']),
                    'rets_writes': find_writes})
    m.add_stub(dict({'name': 'CGameRemoteObjectArray::Find', 'kind': 'code',
                     'addr': addrs['find_' + side], 'conv': 'thiscall',
                     'nargs': 3, 'pop': 12,
                     # receiver: exe's array embed game+0x375A vs ours
                     # game+0x3728 (accessor chain); &out: per-side frame
                     'arg_masks': [0, None, None, 0],
                     'default': {'ret': 1 if inp['findhit'] else 0,
                                 'writes': [(2, [inp['charId']])]}},
                    **find_kwargs))
    m.add_stub({'name': 'CBaldurChitin::GetObjectGame', 'kind': 'code',
                'addr': addrs['getgame_' + side], 'conv': 'thiscall',
                'nargs': 0, 'pop': 0, 'default': {'ret': game},
                # ours re-fires it per accessor chain and per sub_5C4AD0;
                # the exe loads [baldur+0x1C54] inline and never calls it
                'inline_ok': True})
    m.add_stub({'name': 'CInfGame::sub_5C4AD0(CString)', 'kind': 'code',
                'addr': addrs['trans_' + side], 'conv': 'thiscall',
                'nargs': 3, 'pop': 12,
                'arg_masks': [None, None, None, 0],  # by-value CString slot
                'default': {'ret': 0}})
    m.add_stub({'name': 'CString::CString(char*,int)', 'kind': 'code',
                'addr': addrs['ctorptrlen_' + side], 'conv': 'thiscall',
                'nargs': 2, 'pop': 8, 'default': {'ret': 0}})
    m.add_stub({'name': 'CString::CString(CString const&)', 'kind': 'code',
                'addr': addrs['ctorcopy_' + side], 'conv': 'thiscall',
                'nargs': 1, 'pop': 4, 'action': 'assign_ecx',
                'inline_ok': True})
    m.add_stub({'name': 'CString::~CString', 'kind': 'code',
                'addr': addrs['cstringdtor_' + side], 'conv': 'thiscall',
                'nargs': 0, 'pop': 0, 'default': {'ret': 0},
                'inline_ok': True})
    if side == 'ours':
        # exe inlines the empty-global init of the sPlayerName local
        m.add_stub({'name': 'CString::CString', 'kind': 'code',
                    'addr': addrs['ctordef_ours'], 'conv': 'thiscall',
                    'nargs': 0, 'pop': 0, 'arg_masks': [0],
                    'default': {'ret': 0}, 'inline_ok': True})
        # ours: GetObjectGame()->GetRemoteObjectArray() per Find; exe
        # loads the array out of its own embed inline
        if addrs['rroa_ours'] is not None:   # None: inlined at every use
            m.add_stub({'name': 'CInfGame accessor rroa_ours', 'kind': 'code',
                        'addr': addrs['rroa_ours'], 'conv': 'thiscall',
                        'nargs': 0, 'pop': 0, 'default': {'ret': game + rmt_off},
                        'inline_ok': True})
    return m


W = dict(open=1, host=0, pid=2, oid=0x30, pid2=4, oid2=0x32,
         area=b'AR1000', msgFrom=3, findhit=True, charId=7)

SETS = {
    # plain announce: both Finds hit, sub_5C4AD0 fires, TRUE
    'transition-normal': dict(W),
    # first Find misses -> nCharacterId INVALID, transition still fires
    'find1-miss': dict(W, find_rets=[0, 1]),
    # second Find misses -> nTriggerId INVALID
    'find2-miss': dict(W, find_rets=[1, 0]),
    # both miss: both ids INVALID
    'both-miss': dict(W, findhit=False),
    # guard bails: empty stream, FALSE
    'closed': dict(W, open=0),
    'not-host': dict(W, host=1),
    # edge wire: empty area string, negative ids, max id
    'wire-edge': dict(W, area=b'', pid=-2, oid=-3, pid2=-4, oid2=-5,
                      msgFrom=-6, charId=0x7FFFFFFF),
}
