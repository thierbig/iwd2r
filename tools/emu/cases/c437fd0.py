"""0x437FD0 CBaldurMessage::OnLeaveAreaLuaAnnounce(INT nMsgFrom,
BYTE* pByteMessage, DWORD dwSize) -> BOOLEAN.

The host's LEAVE_AREA_LUA announce to the other machines (survey 122;
sibling of 0x43B4E0 ResolveDeleteAreaPoll, port src/CMessage.cpp:7438).
Listing 0x437fd0..0x438188:

    if (!chitin [+0x8cf6d8]->m_bConnectionEstablished [+0x1032]) bail 0;
    if (chitin->m_bIsHost [+0x1033] == TRUE)                     bail 0;
        (the exe default-constructs sPlayerName [F+0x10] BEFORE the
        guards -- inlined, no call -- so the bail path dtors it at
        0x438175; ours declares it after the guards, hence no dtor)
    cNetwork [chitin+0x952].GetPlayerName(nMsgFrom, &sPlayerName)
        (0x7a7240 at 0x43802f; the name is discarded -- no reply)
    len = SPEC_MSG_HEADER_LENGTH [0x85e670] = 3
    pid  = *(DWORD*)(p + 3)      (0x43803e)
    oid  = *(DWORD*)(p + 7)      (0x438041)
    game = [g_pBaldurChitin 0x8cf6dc]->m_pGame [+0x1c54]  (DEREF,
        inlined GetObjectGame, 0x43804a)
    charId = 0 (0x43804d)
    if (game->remoteObjects [exe +0x375a / ours +0x3728 -- both sides
        INLINE GetRemoteObjectArray as lea: exe lea [eax+0x375a] 0x43805a,
        ours lea ecx,[eax+0x3728] 0x688775 after call GetObjectGame
        0x688770].Find(pid, oid, &charId) 0x59b300 at 0x438063 != 1)
        charId = INVALID_INDEX [0x851878] (0x438077)
    nX = *(LONG*)(p + 0xb); nY = *(LONG*)(p + 0xf)   (0x438086..)
    dir = *(WORD*)(p + 0x13) -> stored as dword [F+0x20] with a stale
        high half (mov word, 0x4380b0)
    parchLen = p[0x15] & 0xff (0x43809d); sParchment [F+0x18] =
        CString(p + 0x16, parchLen)  (0x7fa7f5 at 0x4380ba)
    areaLen = p[0x16 + parchLen]; sAreaName [F+0x14] =
        CString(p + 0x17 + parchLen, areaLen)  (0x7fa7f5 at 0x4380e0)
    tempA = CString(sParchment), tempB = CString(sAreaName)
        (copy ctors 0x7fc98f at 0x4380f6/0x43810c -- LeaveAreaLUA's
        by-value CString params)
    g_pBaldurChitin->GetObjectGame() 0x40cb10 (0x43812c)
    game->LeaveAreaLUA(charId, nX, nY, dir, sAreaName, sParchment)
        (0x5c3b20 at 0x438133, ret 0x18)
    dtors sAreaName/sParchment/sPlayerName (0x7fcc1a at 0x438141/0x43814f
        /0x438160); return 1

Comparison surface = stub stream + u8 ret.  The function never derefs
`this` (ecx is dead until the first lea) and writes no image memory, so
there is no image watch; the wire bytes ride in a dedicated blk and every
effect is visible through the stubbed callees.  this_size 0x9C follows
c43b4e0 (exe's CBaldurMessage this extent, pack(2)).

Masks (width/frame only):
* Find this (slot 0): per-side CInfGame embed offset -- the exe's
  m_cRemoteObjectArray sits at game+0x375A, ours' at game+0x3728 (PDB
  verified).  That is a 0x32 layout drift in CInfGame -- a Bart-lane
  class, so it is a KEPT DIVERGENCE here, not a fix; ours-side offset is
  pinned by a live layout assert in build() so a relayout fails loud and
  this mask gets re-examined.  Find's pid/oid/&out args and ret still
  compare.
* GetPlayerName &out (slot 2): per-side frame slot; never read afterwards.
* Find &out (slot 3): written by the stub on the hit arm (rets_writes,
  stack index 2), masked in the arg compare.
* LeaveAreaLUA direction (slot 4): 0xFFFF -- the exe's dword arg carries
  a stale high half above the 16-bit store; ours sign-extends the SHORT
  param.  sAreaName/sParchment temps (slots 5/6): per-side frame slots.
* ctd this: per-side CString slots; inline_ok because the bail arm
  dtors sPlayerName on the exe (constructed before the guards) and not
  on ours (declared after them).
* GetObjectGame: exe 1 call (derived once, reused) vs ours 2 (src calls
  it for Find and for LeaveAreaLUA) -- inline_ok, ret = game both.
* ctorptrlen/ctorcopy are kept COMPARABLE (2v2 each, args identical
  wire/frame 'STACK*' pointers) -- only the ctor ret and per-side frame
  slots are normalized.
* ours-only stubs (inline_ok, one-sided): CString() default ctor (exe
  inlines it; ours calls it for sPlayerName).  GetRemoteObjectArray needs
  no stub: BOTH sides inline it as a lea (exe 0x43805a, ours 0x688775)
  -- there is no call to intercept.

Layout: chitin embed at chitin+0x952 and guards +0x1032/+0x1033 asserted
against ours' PDB layout per side (c43b4e0 rule).  exe derives game by
DEREF [baldur+0x1c54] (planted); ours gets it from the GetObjectGame
stub ret -- the same blk either way, so LeaveAreaLUA's this compares
equal; Find's receiver is masked per-side (CInfGame drift, see Masks).

Image constants asserted live, never planted, BOTH sides: dword
[0x85e670] = 3 (SPEC_MSG_HEADER_LENGTH; ours'
?SPEC_MSG_HEADER_LENGTH@CNetwork@@2HB) and dword [0x851878] = 0xFFFFFFFF
(INVALID_INDEX; ours' ?INVALID_INDEX@CGameObjectArray@@2HB) -- both are
out-of-line const definitions on ours, so ours really loads them too.

Expected verdicts: the three guard bails land EQUAL (empty stub streams);
every reaching set lands EQUAL -- same calls, same scalar args (charId
written by the Find stub on hit / INVALID_INDEX read on miss), same u8
ret.
"""

import struct
from pathlib import Path

# exe side: frozen offsets.  ours side: asserted live in build().
NET_REL = 0x952          # CChitin::cNetwork
GUARD_OPEN = 0x1032      # + CNetwork::m_bConnectionEstablished
GUARD_HOST = 0x1033      # + CNetwork::m_bIsHost
GAME_PTR = 0x1C54        # CBaldurChitin::m_pGame (exe DEREF)
ROA_REL = 0x375A         # CInfGame::m_cRemoteObjectArray (exe)
ROA_REL_OURS = 0x3728    # ours (PDB) -- Bart-lane drift, see Masks; pinned

CASE = {
    'name': 'CBaldurMessage::OnLeaveAreaLuaAnnounce',
    'short': 'OnLeaveAreaLuaAnnounce',
    'exe': 0x437FD0,
    'ours': ('map', '?OnLeaveAreaLuaAnnounce@CBaldurMessage@@QAEEHPAEI@Z'),
    'convention': 'thiscall',
    'this_class': 'CBaldurMessage',
    'this_size': 0x9C,
    'members': (),
    'field_mapped': False,
    'returns': 'u8',
    'extra': {
        'gchitin': 0x8CF6D8,
        'gchitin_ours': ('map', '?g_pChitin@@3PAVCChitin@@A'),
        'gbaldur': 0x8CF6DC,
        'gbaldur_ours': ('map', '?g_pBaldurChitin@@3PAVCBaldurChitin@@A'),
        'gpn': 0x7A7240,
        'gpn_ours': ('map', '?GetPlayerName@CNetwork@@QAEXHAAVCString@@@Z'),
        'find': 0x59B300,
        'find_ours': ('map', '?Find@CGameRemoteObjectArray@@QAEHIHAAH@Z'),
        'getgame': 0x40CB10,
        'getgame_ours': ('map', '?GetObjectGame@CBaldurChitin@@QAEPAVCInfGame@@XZ'),
        'llua': 0x5C3B20,
        'llua_ours': ('map', '?LeaveAreaLUA@CInfGame@@QAEXHHHFVCString@@0@Z'),
        'ctorpl': 0x7FA7F5,
        'ctorpl_ours': ('map', '??0CString@@QAE@PBDH@Z'),
        'ctorcp': 0x7FC98F,
        'ctorcp_ours': ('map', '??0CString@@QAE@ABV0@@Z'),
        'ctd': 0x7FCC1A,
        'ctd_ours': ('map', '??1CString@@QAE@XZ'),
        # ours-only: see Masks
        'ctordef_ours': ('map', '??0CString@@QAE@XZ'),
        # image constants: asserted live on both sides, never planted
        'hdrlen': 0x85E670,
        'hdrlen_ours': ('map', '?SPEC_MSG_HEADER_LENGTH@CNetwork@@2HB'),
        'invalid': 0x851878,
        'invalid_ours': ('map', '?INVALID_INDEX@CGameObjectArray@@2HB'),
    },
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    a = lambda n: addrs[n if side == 'orig' else n + '_ours']
    pdb = Path(pe.path).with_suffix('.pdb')

    # session-guard bytes agree per side (asserted; drift = loud)
    if side == 'ours':
        import layout
        net_rel = layout.our_offsets(pdb, 'CChitin')['cNetwork'][0]
        assert net_rel == NET_REL
        net = layout.our_offsets(pdb, 'CNetwork')
        assert net_rel + net['m_bConnectionEstablished'][0] == GUARD_OPEN
        assert net_rel + net['m_bIsHost'][0] == GUARD_HOST
        # Bart-lane CInfGame drift pinned loud: ours' embed is 0x3728
        # while the exe's is 0x375A (see Masks).  If this assert fires a
        # CInfGame relayout landed -- re-examine the Find this-mask.
        roa = layout.our_offsets(pdb, 'CInfGame')['m_cRemoteObjectArray'][0]
        assert roa == ROA_REL_OURS

    parch, area = inp['parch'], inp['area']
    la, ln = len(parch), len(area)
    wire_len = 3 + 4 + 4 + 4 + 4 + 2 + 1 + la + 1 + ln
    BLK_PTR[0] = BLK_LO
    size = max(CASE['this_size'], ctx.get('our_end') or 0)
    this = blk_alloc(size)
    chitin = blk_alloc(0x1100)
    baldur = blk_alloc(0x1D00)
    game = blk_alloc(0x3800)
    wire = blk_alloc(wire_len)
    nmsg = blk_alloc(4)
    pw = blk_alloc(4)
    dsz = blk_alloc(4)
    m = Machine(side, pe, addrs['orig' if side == 'orig' else 'ours'],
                CASE['convention'], this, size,
                [('nMsgFrom', nmsg, 4, 'val'),
                 ('pByteMessage', pw, 4, 'val'),
                 ('dwSize', dsz, 4, 'val')])

    # -- image constants (asserted, never planted, both sides) ------------
    for nm, val in (('hdrlen', 3), ('invalid', 0xFFFFFFFF)):
        assert struct.unpack('<I', m.uc.mem_read(a(nm), 4))[0] == val

    # -- plants ------------------------------------------------------------
    m.set_arg('nMsgFrom', 0, struct.pack('<I', inp['msgfrom']))
    m.set_arg('pByteMessage', 0, struct.pack('<I', wire))
    m.set_arg('dwSize', 0, struct.pack('<I', wire_len))
    m.uc.mem_write(a('gchitin'), struct.pack('<I', chitin))
    m.uc.mem_write(a('gbaldur'), struct.pack('<I', baldur))
    # exe derives game by DEREF (0x43804a); ours gets it from the stub ret
    m.uc.mem_write(baldur + GAME_PTR, struct.pack('<I', game))
    # session guards: same bytes at the same addresses both sides (asserted)
    m.uc.mem_write(chitin + GUARD_OPEN, struct.pack('<B', inp['open']))
    m.uc.mem_write(chitin + GUARD_HOST, struct.pack('<B', inp['host']))
    # wire: 3-byte header (ignored), pid/oid/x/y/dir, len-prefixed strings
    w = bytearray(wire_len)
    struct.pack_into('<I', w, 3, inp['pid'])
    struct.pack_into('<I', w, 7, inp['oid'])
    struct.pack_into('<i', w, 0xB, inp['x'])
    struct.pack_into('<i', w, 0xF, inp['y'])
    struct.pack_into('<H', w, 0x13, inp['dir'])
    w[0x15] = la
    w[0x16:0x16 + la] = parch
    w[0x16 + la] = ln
    w[0x17 + la:0x17 + la + ln] = area
    m.uc.mem_write(wire, bytes(w))

    # -- stubs -------------------------------------------------------------
    m.add_stub({'name': 'CNetwork::GetPlayerName', 'kind': 'code',
                'addr': a('gpn'), 'conv': 'thiscall', 'nargs': 2, 'pop': 8,
                # &out CString: per-side frame slot, never read afterwards
                'arg_masks': [None, None, 0],
                'default': {'ret': 0}})
    # Find: scripted hit/miss per set; the hit arm writes charId through
    # &out (rets_writes stack index 2).  this masked per-side: exe embed
    # +0x375A vs ours +0x3728 (CInfGame Bart-lane drift, see Masks)
    find = {'name': 'CGameRemoteObjectArray::Find', 'kind': 'code',
            'addr': a('find'), 'conv': 'thiscall', 'nargs': 3, 'pop': 12,
            'arg_masks': [0, None, None, 0],
            'rets': [inp['findhit']]}
    if inp['findhit']:
        find['rets_writes'] = [[(2, [inp['charid']])]]
    m.add_stub(find)
    # exe derives GetObjectGame once vs ours' two calls -- one-sided count
    m.add_stub({'name': 'CBaldurChitin::GetObjectGame', 'kind': 'code',
                'addr': a('getgame'), 'conv': 'thiscall', 'nargs': 0,
                'pop': 0, 'ret': game, 'inline_ok': True})
    if side == 'ours':
        # exe inlines CString() before the guards; ours calls it (see Masks)
        m.add_stub({'name': 'CString::CString()', 'kind': 'code',
                    'addr': addrs['ctordef_ours'], 'conv': 'thiscall',
                    'nargs': 0, 'pop': 0, 'arg_masks': [0],
                    'default': {'ret': 0}, 'inline_ok': True})
    m.add_stub({'name': 'CInfGame::LeaveAreaLUA', 'kind': 'code',
                'addr': a('llua'), 'conv': 'thiscall', 'nargs': 6, 'pop': 24,
                # direction: stale high half (0x4380b0); the two CString
                # temps: per-side frame slots
                'arg_masks': [None, None, None, None, 0xFFFF, 0, 0],
                'default': {'ret': 0}})
    m.add_stub({'name': 'CString::CString(char*, int)', 'kind': 'code',
                'addr': a('ctorpl'), 'conv': 'thiscall', 'nargs': 2,
                'pop': 8, 'arg_masks': [None, None, None],
                'default': {'ret': 0}})
    m.add_stub({'name': 'CString::CString(const CString&)', 'kind': 'code',
                'addr': a('ctorcp'), 'conv': 'thiscall', 'nargs': 1,
                'pop': 4, 'arg_masks': [None, None],
                'default': {'ret': 0}})
    m.add_stub({'name': 'CString::~CString', 'kind': 'code',
                'addr': a('ctd'), 'conv': 'thiscall', 'nargs': 0, 'pop': 0,
                'arg_masks': [0], 'default': {'ret': 0}, 'inline_ok': True})
    return m


W = dict(open=1, host=0, msgfrom=2, pid=3, oid=0x1234, x=1024, y=768,
         dir=5, parch=b'PF', area=b'AR2000', charid=0x7F, findhit=1)

SETS = {
    # connected client, Find hit -> LeaveAreaLUA with the found character
    'transition-normal': dict(W),
    # Find miss -> nCharacterId = INVALID_INDEX
    'find-miss': dict(W, findhit=0),
    # session closed -> FALSE, no calls at all
    'closed': dict(W, open=0),
    # we ARE the host -> the announce is not ours to act on -> FALSE
    'is-host': dict(W, host=1),
    # degenerate wire: empty strings, zero ids, sentinel character id,
    # negative coordinates, direction 0
    'wire-edge': dict(W, msgfrom=0, pid=0, oid=0, x=-1, y=-2, dir=0,
                      parch=b'', area=b'', charid=0x7FFFFFFF),
    # maximum masked lengths: 255-byte parchment and area names
    'long-names': dict(W, parch=b'A' * 255, area=b'B' * 255),
}
