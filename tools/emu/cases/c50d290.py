"""0x50D290 CMessageSpriteUpdate::UnmarshalMessage(BYTE*, DWORD).

    UTIL_ASSERT(pData != NULL);                        (never fires here)
    playerId = *(int*)(pData + 3);  objectId = *(int*)(pData + 7);
    if (game->remoteObjectArray.Find(playerId, objectId, &local) != 1)
        return FALSE;                                  (members stay poison/zero)
    m_targetId = local;                                (this +4)
    field_108 = *(DWORD*)(pData + 0xB);                (this +0x108, the group
                                                        decode mask)
    cnt = 0xF;                                         (17 optional groups in
                                                        the fixed exe order:)
    0x400   area name     len BYTE at cnt, then len bytes;
            exe: UNBOUNDED rep movs into a 9-byte stack scratch then
            CString(scratch, len); ours: CString(pData + cnt, len) direct
            (identical bytes, the len arg pins the cursor)
    0x100   m_nSequence  WORD                    (this +0x20)
    0x2     m_ptPosition dd, dd                   (this +0x22, +0x26)
    0x200   m_nFacing    WORD                    (this +0x2A)
    0x4     m_dwState    DWORD                   (this +0x2C)
    0x8000  m_spellStates 32 bytes as one blob  (this +0x30, rep movsd x8;
            ours: 256 bitset-proxy RMW dwords converging to the same bytes)
    0x10000 m_baseSkills 0x40                    (this +0x86)
            m_skills     0x40                    (this +0xC6)
            field_106    BYTE                    (this +0x106)
    0x1000  m_nFadeSpeed BYTE                    (this +0x54)
    0x4000  m_nTranslucent BYTE                  (this +0x5A)
    0x2000  m_visualEffects DWORD                (this +0x50; ours: 32 RMWs)
    0x8     m_nHitPoints/m_nMaxHitPoints WORDx2  (this +0x5C, +0x5E)
    0x800   field_60     DWORD                   (this +0x60)
    0x10    AC block     WORDx8                  (this +0x64..+0x72)
    0x40    m_nEnemyAlly..m_bMoralFailure BYTEx4 (this +0x7A..+0x7D)
    0x80    m_bLevelUp BYTE THEN m_nHPCONBonusTotalOld DWORD (this +0x84,
            +0x80)
    0x20    field_74 WORD count; if count > 0: field_76 = new LONG[count]
            + count dwords                              (this +0x74, +0x76)
    0x1     m_nPath WORD; if m_nPath >= 1: m_pPath = new LONG[n] + n dwords
            else m_pPath = NULL; then m_currPath WORD (this +0x12),
            m_ptDest dd dd (+0x14/+0x18), m_nMoveScale BYTE (+0x7E)
    (unconditional)  field_85 BYTE at cnt          (this +0x85)
    return TRUE;                                       (mov eax,1; NO dwSize
                                                        check anywhere)

exe spellStates is ONE 32-byte blob at +0x30..+0x4F (rep movsd @0x50d415),
but the exe comment table also carries field_38..field_4E at +0x38..+0x4E
-- stale PDB records (the port already treats them as ours-only storage at
ours 0x058..0x06F; the exe decode touches nothing there as shorts).  The
byte-granular field_map resolves the overlap in the shorts' favour, which
would misroute the blob's dword writes at +0x38..+0x4C into ours
field_38..field_4E.  build() forces the bitset view for exe 0x30..0x4F ->
+8 so the blob routes into ours spellStates; no other exe write starts in
that span, so nothing else changes.

The CString family is stubbed; the ctor's source-pointer arg is masked to
zero on BOTH sides -- the exe passes its stack scratch ('STACK*') and ours
passes the wire cursor ('arg:pData'), pure compiler traffic with identical
bytes (the len arg pins the wire cursor).  The bitset groups pin the wire
layout through the merged state, and ours' extra memcpy calls (skills /
portrait / path copies; vanilla inlines movs loops) are traffic-only.

Returns 'u32' -- `virtual BOOL UnmarshalMessage(BYTE*, DWORD)`
(src/CMessage.h): FALSE only on the Find miss.
"""

import struct
from pathlib import Path

# exe side: the frozen binary's own offsets.  ours side: resolved live from
# the build's PDB in build() (c467a80 pattern).  The hand pins this case
# carried before (m_pObjectGame 0x17EC, m_cRemoteObjectArray 0x36D4) were
# right for the 2026-12-03 build but rotted when main landed the CChitin
# pack(2) (532e51c32) and MFC-order CList (ae989a6df) fixes: ours' real
# offsets moved (m_pObjectGame to 0x1C54 -- now IDENTICAL to the exe's --
# m_cRemoteObjectArray to 0x370C) and the stale seeds zeroed ours' game
# pointer, so the Find arg came out the bare immediate.  layout.our_offsets
# with the max-index-wins PDB pick (c552f532a) returns exactly the linked
# codegen's immediates and self-heals future layout work.
CHITIN_GAME_ORIG = 0x1C54   # -> CInfGame*
GAME_RARRAY_ORIG = 0x375A   # embedded remote array (exe constant)

CASE = {
    'name': 'CMessageSpriteUpdate::UnmarshalMessage',
    'short': 'SpriteUpdate::Unmarshal',
    'exe': 0x50D290,
    'ours': 'CMessageSpriteUpdate::UnmarshalMessage',
    'convention': 'thiscall',
    'this_class': 'CMessageSpriteUpdate',
    'this_size': 0x140,                     # vptr + ids + path block + area +
                                            # state groups + skills + mask,
                                            # ours sizeof 0x134
    'members': ('m_targetId', 'm_pPath', 'm_nPath', 'm_currPath', 'm_ptDest',
                'm_sAreaString', 'm_nSequence', 'm_ptPosition', 'm_nFacing',
                'm_dwState', 'm_spellStates', 'm_visualEffects',
                'm_nFadeSpeed', 'm_nTranslucent', 'm_nHitPoints',
                'm_nMaxHitPoints', 'field_60', 'field_64',
                'm_nACSlashingMod', 'm_nEnemyAlly', 'm_bMoralFailure',
                'field_74', 'field_76', 'm_nMoveScale', 'm_bLevelUp',
                'field_85', 'm_baseSkills', 'm_skills', 'field_106',
                'field_108'),
    'field_mapped': True,
    'extra': {'chitin_orig': 0x8CF6DC,
              'chitin_ours': ('map', '?g_pBaldurChitin@@3PAVCBaldurChitin@@A'),
              'find_orig': 0x59B300,
              'find_ours': ('map',
                            '?Find@CGameRemoteObjectArray@@QAEHIHAAH@Z'),
              'ctorptrlen_orig': 0x7FA7F5,
              'ctorptrlen_ours': ('map', '??0CString@@QAE@PBDH@Z'),
              'cstringassign_orig': 0x7FCD07,
              'cstringassign_ours': ('map', '??4CString@@QAEAAV0@ABV0@@Z'),
              'cstringdtor_orig': 0x7FCC1A,
              'cstringdtor_ours': ('map', '??1CString@@QAE@XZ'),
              'new_orig': 0x7FC95B,
              'new_ours': ('map', '??2@YAPAXI@Z'),
              'assert_orig': 0x780C00,
              'assert_ours': ('map', '?UtilAssert@CUtil@@SAXHPBD00@Z'),
              # our rebuild may import memcpy for the 0x40/4n-byte copies;
              # vanilla inlines movs loops.  Defensive -- unused (and no
              # recorded call) if ours inlines them too.
              'memcpyiat_ours': ('import', 'memcpy')},
    'returns': 'u32',
}


def _wire(mask, inp):
    """Encode the optional groups in the exe's fixed decode order."""
    out = bytearray()
    if mask & 0x400:
        nm = inp['area']
        out += bytes([len(nm)]) + nm
    if mask & 0x100:
        out += struct.pack('<h', inp['seq'])
    if mask & 0x2:
        out += struct.pack('<ii', inp['posx'], inp['posy'])
    if mask & 0x200:
        out += struct.pack('<h', inp['facing'])
    if mask & 0x4:
        out += struct.pack('<I', inp['dwState'] & 0xFFFFFFFF)
    if mask & 0x8000:
        out += inp['spells']                      # 32 bytes
    if mask & 0x10000:
        out += inp['baseSkills'] + inp['skills']  # 64 + 64 bytes
        out += struct.pack('<B', inp['f106'])
    if mask & 0x1000:
        out += struct.pack('<B', inp['fade'])
    if mask & 0x4000:
        out += struct.pack('<B', inp['trans'])
    if mask & 0x2000:
        out += struct.pack('<I', inp['visfx'] & 0xFFFFFFFF)
    if mask & 0x8:
        out += struct.pack('<hh', inp['hp'], inp['maxhp'])
    if mask & 0x800:
        out += struct.pack('<i', inp['f60'])
    if mask & 0x10:
        out += struct.pack('<8h', *inp['ac'])
    if mask & 0x40:
        out += struct.pack('<4B', *inp['ea'])
    if mask & 0x80:
        out += struct.pack('<B', inp['lvlup'])
        out += struct.pack('<i', inp['hpcon'])
    if mask & 0x20:
        out += struct.pack('<h', inp['pcount'])
        if inp['pcount'] > 0:
            for v in inp['ports']:
                out += struct.pack('<I', v & 0xFFFFFFFF)
    if mask & 0x1:
        out += struct.pack('<h', inp['nPath'])
        if inp['nPath'] >= 1:
            for v in inp['path']:
                out += struct.pack('<I', v & 0xFFFFFFFF)
        out += struct.pack('<h', inp['currPath'])
        out += struct.pack('<ii', inp['destx'], inp['desty'])
        out += struct.pack('<B', inp['moveScale'])
    out += struct.pack('<B', inp['f85'])          # unconditional tail byte
    return bytes(out)


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    if side == 'ours':
        import layout
        pdb = Path(pe.path).with_suffix('.pdb')
        chitin_game = layout.our_offsets(
            pdb, 'CBaldurChitin')['m_pObjectGame'][0]
        game_rarray = layout.our_offsets(
            pdb, 'CInfGame')['m_cRemoteObjectArray'][0]
    else:
        chitin_game, game_rarray = CHITIN_GAME_ORIG, GAME_RARRAY_ORIG
    BLK_PTR[0] = BLK_LO
    # exe spellStates is one 32-byte blob at +0x30..+0x4F (rep movsd x8
    # @0x50d415); the stale-PDB field_38..field_4E comment aliases (ours-only
    # storage at ours 0x058..0x06F) would steal the byte map for exe
    # 0x38..0x4F and misroute the blob's dword writes.  Force the bitset
    # view -- the only exe writes starting in that span are the blob's.
    for o in range(0x30, 0x50):
        ctx['field_map'][o] = o + 8
    mask = inp['mask'] & 0xFFFFFFFF
    payload = _wire(mask, inp)
    wire_len = 0xF + len(payload)          # no dwSize check; set it honestly
    this = blk_alloc(0x140)
    pdata = blk_alloc(0x200)               # header at +0..2, mask at +0xB,
                                           # wire from +0xF
    dwsize = blk_alloc(4)
    chitin = blk_alloc(0x1C58)
    game = blk_alloc(0x3900)               # one base, carved per side
    rarray = game + 0x3800                 # fixed both sides
    game_side = rarray - game_rarray
    m = Machine(side, pe, addrs[side], 'thiscall', this, 0x140,
                [('pData', pdata, 0x200, 'ref'),
                 ('dwSize', dwsize, 4, 'val')])
    m.set_arg('dwSize', 0, struct.pack('<I', wire_len))
    off = ctx['off'][side]
    m.set_this(off['m_targetId'], struct.pack('<I', 0xDEADBEEF))
    # the CString assign target: operator= is stubbed, so the member keeps
    # its poison on both sides on every arm that skips the group (and the
    # stub stores nothing even on the hit arms)
    m.uc.mem_write(this + off['m_sAreaString'], b'\x99' * 4)
    m.uc.mem_write(pdata + 0, b'\xC7\xC6\xC5')            # spec header, skipped
    m.uc.mem_write(pdata + 0xB, struct.pack('<I', mask))
    m.uc.mem_write(pdata + 0xF, payload)
    m.uc.mem_write(chitin + chitin_game, struct.pack('<I', game_side))
    m.uc.mem_write(addrs['chitin_' + side], struct.pack('<I', chitin))

    m.add_stub({'name': 'CGameRemoteObjectArray::Find', 'kind': 'code',
                'addr': addrs['find_' + side], 'conv': 'thiscall',
                'nargs': 3, 'pop': 12,
                'default': {'writes': [(2, [inp['localId']])],
                            'ret': inp['findRet']}})
    # ret 'ecx': ours pushes the ctor retval as the operator= SOURCE arg
    # (same codegen verified at c5073c0); the exe recomputes the temp via
    # lea and ignores the retval -- a real ctor returns `this` either way.
    # arg_masks: the exe passes its stack scratch ('STACK*', the inlined
    # unbounded copy), ours passes the wire cursor ('arg:pData') -- same
    # bytes, pure compiler traffic; mask the POINTER, keep len full-width.
    m.add_stub({'name': 'CString::CString(char*,int)', 'kind': 'code',
                'addr': addrs['ctorptrlen_' + side], 'conv': 'thiscall',
                'nargs': 2, 'pop': 8, 'ret': 'ecx',
                'arg_masks': [None, 0, None]})
    m.add_stub({'name': 'CString::operator=', 'kind': 'code',
                'addr': addrs['cstringassign_' + side], 'conv': 'thiscall',
                'nargs': 1, 'pop': 4, 'default': {'ret': 0}})
    m.add_stub({'name': 'CString::~CString', 'kind': 'code',
                'addr': addrs['cstringdtor_' + side], 'conv': 'thiscall',
                'nargs': 0, 'pop': 0, 'default': {'ret': 0},
                'inline_ok': True})       # temp dtor count may differ per side
    m.add_stub({'name': 'operator new', 'kind': 'code',
                'addr': addrs['new_' + side], 'conv': 'cdecl',
                'nargs': 1, 'pop': 0, 'action': 'bump_new',
                'ret': 0, 'inline_ok': True})
    m.add_stub({'name': 'CUtil::UtilAssert', 'kind': 'code',
                'addr': addrs['assert_' + side], 'conv': 'cdecl',
                'nargs': 4, 'pop': 0, 'noreturn': True})
    if side == 'ours':
        m.add_stub({'name': 'memcpy', 'kind': 'iat',
                    'addr': addrs['memcpyiat_ours'], 'conv': 'cdecl',
                    'nargs': 3, 'pop': 0, 'action': 'copy',
                    'inline_ok': True})
    return m


_BSK = bytes(((i * 3 + 1) & 0xFF) for i in range(64))
_SKL = bytes(((i * 7 + 5) & 0xFF) for i in range(64))
_SPL = bytes((0xA5 if i < 16 else 0x5A) for i in range(32))

SETS = {
    # Find hit + every group: full decode, all-arms mask 0x1FFFF, both
    # heap allocations taken (portraits count 2, path 3)
    'set1-all-groups-hit': dict(
        mask=0x1FFFF, findRet=1, localId=0x777, area=b'AR1000', seq=-2,
        posx=0x1234, posy=-5, facing=359, dwState=0x2A0C, spells=_SPL,
        baseSkills=_BSK, skills=_SKL, f106=0x99, fade=7, trans=3,
        visfx=0xDEADBEEF, hp=77, maxhp=-1, f60=-123456,
        ac=(-8, -4, 0, 2, -1, 0x7FFF, -32768, 9), ea=(1, 2, 0xFF, 0),
        lvlup=1, hpcon=0x7FFFFFFF, pcount=2, ports=(0x11111111, 0x22222222),
        nPath=3, path=(100, 0x7FFFFFFF, -1), currPath=2, destx=0x55AA,
        desty=-777, moveScale=0xFE, f85=0x5A),
    # Find miss: FALSE before the mask is even read -- every member keeps
    # its preset (m_targetId) / poison (m_sAreaString) / zero
    'set2-find-miss': dict(
        mask=0x1FFFF, findRet=0, localId=0x777, area=b'AR1000', seq=-2,
        posx=0x1234, posy=-5, facing=359, dwState=0x2A0C, spells=_SPL,
        baseSkills=_BSK, skills=_SKL, f106=0x99, fade=7, trans=3,
        visfx=0xDEADBEEF, hp=77, maxhp=-1, f60=-123456,
        ac=(-8, -4, 0, 2, -1, 0x7FFF, -32768, 9), ea=(1, 2, 0xFF, 0),
        lvlup=1, hpcon=0x7FFFFFFF, pcount=2, ports=(0x11111111, 0x22222222),
        nPath=3, path=(100, 0x7FFFFFFF, -1), currPath=2, destx=0x55AA,
        desty=-777, moveScale=0xFE, f85=0x5A),
    # mask 0: no group at all -- only m_targetId, field_108 and the
    # unconditional field_85 tail byte
    'set3-no-groups': dict(
        mask=0, findRet=1, localId=0x777, area=b'', seq=0, posx=0, posy=0,
        facing=0, dwState=0, spells=b'', baseSkills=b'', skills=b'',
        f106=0, fade=0, trans=0, visfx=0, hp=0, maxhp=0, f60=0, ac=(0,) * 8,
        ea=(0, 0, 0, 0), lvlup=0, hpcon=0, pcount=0, ports=(),
        nPath=0, path=(), currPath=0, destx=0, desty=0, moveScale=0,
        f85=0xFF),
    # sparse mask exercising the m_pPath NULL arm (nPath 0 -> store NULL,
    # no allocation) with full-width levelUp fields
    'set4-path-null-arm': dict(
        mask=0x281, findRet=1, localId=-2, area=b'', seq=0, posx=0, posy=0,
        facing=-32768, dwState=0, spells=b'', baseSkills=b'', skills=b'',
        f106=0, fade=0, trans=0, visfx=0, hp=0, maxhp=0, f60=0, ac=(0,) * 8,
        ea=(0, 0, 0, 0), lvlup=0, hpcon=-0x80000000, pcount=0, ports=(),
        nPath=0, path=(), currPath=-32768, destx=0x7FFFFFFF, desty=-0x80000000,
        moveScale=0, f85=0),
    # empty name (len BYTE 0) + negative portrait count (no allocation, no
    # copy) with full-width position dwords
    'set5-empty-name-neg-portraits': dict(
        mask=0x422, findRet=1, localId=0, area=b'', seq=0, posx=0x7FFFFFFF,
        posy=-0x80000000, facing=0, dwState=0, spells=b'', baseSkills=b'',
        skills=b'', f106=0, fade=0, trans=0, visfx=0, hp=0, maxhp=0, f60=0,
        ac=(0,) * 8, ea=(0, 0, 0, 0), lvlup=0, hpcon=0, pcount=-1, ports=(),
        nPath=0, path=(), currPath=0, destx=0, desty=0, moveScale=0,
        f85=0x80),
}
