"""0x5111F0 CMessageVisibilityMapMove::Run(void).

Deny wheel: GetDeny(m_targetId, THREAD_ASYNCH, &ppObj, -1) on the
shared CGameObjectArray (game+0x372C both sides), retrying on
SHARED/DENIED, bailing without any release on anything else (dispatch
head 0x51121D-0x511247).  On SUCCESS the target's virtual GetObjectType
(vcall [eax+4] 0x511255, compared against the TYPE_SPRITE byte -- exe
.data 0x84C507 vs ours' mapped global, asserted 0x31 both sides) gates
the whole body; non-sprite targets just ReleaseDeny (jne 0x5112E5).

The sprite arm dispatches on the m_moveOntoList byte (this+0xC, read
at 0x511264):

- set: sprite->m_pArea (+0x12, loaded 0x51126F) guards NULL, then
  pArea->m_visibility.AddCharacter(GetPos(), sprite->m_id,
  GetVisibleTerrainTable()) -- vcall [edx+0x9C] 0x51127B, vcall
  [eax+0x1C] 0x511289, receiver lea ecx,[edi+0x860] 0x51128D, call
  0x551840 0x511293 -- and m_posLastVisMapEntry (sprite+0x5372) is
  copied from a SECOND GetPos call (0x51129E, stores 0x5112A7/0x5112B4);
- clear: pArea->m_visibility.RemoveCharacter(same three args) -- call
  0x5533B0 0x5112E0 -- with no posLastVisMapEntry copy.

ReleaseDeny(m_targetId, THREAD_ASYNCH, -1) closes every SUCCESS arm
(call 0x511305).  (The UtilAssert at 0x511335 is the NEXT function's
prologue at 0x511310 -- 0x5111F0 ends at ret 0x51130E -- not ours.)

Shape-clone of c510FA0 (CMessageVerbalConstant::Run, 5/5 EQUAL): same
planted STUB_PAGE GetObjectType pocket (vtbl slot +4, identical
address both sides), same game_pad rebase so ours' real getters end at
receiver game+0x372C, same rc bytes read live per image.  Two more
planted pockets on the same fake vtable for the other two virtual
args: GetPos (slot +0x1C, returns a planted CPoint&) and
GetVisibleTerrainTable (slot +0x9C, returns a planted BYTE*).  The
visibility-map receiver diverges by offset (exe CGameArea::m_visibility
0x860 vs ours' PDB-resolved offset), so the planted m_pArea pointer is
re-based per side to land both AddCharacter/RemoveCharacter receivers
on one address; both are non-virtual direct calls, stubbed on both
sides (ours via map mangles) -- the recorded receiver/args in
--verbose ARE the forwarding proof.

Not driven: GetDeny returning SUCCESS with a NULL object -- both sides
deref the object vtable before any guard could help.

rc bytes read live per image (map symbols on ours, asserted literals
on the exe).
"""

import struct
from pathlib import Path

# exe-side frozen literals (decompile 0x5111F0 + callees)
EXE_CHITINB = 0x8CF6DC     # CBaldurChitin* g_pBaldurChitin (exe .data)
EXE_CHITIN_GAME = 0x1C54   # CBaldurChitin::m_pObjectGame (exe)
EXE_ARRAY_OFF = 0x372C     # CInfGame::m_cObjectArray (exe)
EXE_MSG_TARGET = 0x4       # CMessage::m_targetId (exe)
EXE_MSG_MOVEONTO = 0xC     # CMessageVisibilityMapMove::m_moveOntoList (exe)
EXE_OBJ_AREA = 0x12        # CGameObject::m_pArea (exe)
EXE_OBJ_ID = 0x5C          # CGameObject::m_id (exe)
EXE_SPRITE_LASTVIS = 0x5372  # CGameSprite::m_posLastVisMapEntry (exe)
EXE_AREA_VIS = 0x860       # CGameArea::m_visibility (exe)
EXE_ADDCHAR = 0x551840     # CVisibilityMap::AddCharacter (exe)
EXE_REMCHAR = 0x5533B0     # CVisibilityMap::RemoveCharacter (exe)
EXE_TYPE_SPRITE = 0x84C507  # CGameObject::TYPE_SPRITE storage (exe .data)

# STUB_PAGE pockets, identical address both sides (planted vtable)
OFF_GT = 0x110             # CGameObject::GetObjectType slot (+4)
OFF_GP = 0x120             # CGameObject::GetPos slot (+0x1C)
OFF_VTT = 0x130            # CGameSprite::GetVisibleTerrainTable slot (+0x9C)

CASE = {
    'name': 'CMessageVisibilityMapMove::Run',
    'short': 'VisibilityMapMove::Run',
    'exe': 0x5111F0,
    'ours': ('map', '?Run@CMessageVisibilityMapMove@@UAEXXZ'),
    'convention': 'thiscall',
    'this_class': 'CMessageVisibilityMapMove',
    'this_size': 0x10,
    'members': ('m_targetId', 'm_moveOntoList'),
    'field_mapped': False,   # offsets read live from the PDB
    'extra': {
        'gd_orig': 0x599C70,
        'gd_ours': ('map',
                    '?GetDeny@CGameObjectArray@@QAEEHEPAPAVCGameObject@@'
                    'I@Z'),
        'rd_orig': 0x59A010,
        'rd_ours': ('map', '?ReleaseDeny@CGameObjectArray@@QAEEHEI@Z'),
        'ac_orig': EXE_ADDCHAR,
        'ac_ours': ('map',
                    '?AddCharacter@CVisibilityMap@@QAEHABVCPoint@@HPBE@Z'),
        'rm_orig': EXE_REMCHAR,
        'rm_ours': ('map',
                    '?RemoveCharacter@CVisibilityMap@@QAEXABVCPoint@@'
                    'HPBE@Z'),
        'chitinb_orig': EXE_CHITINB,
        'chitinb_ours': ('map', '?g_pBaldurChitin@@3PAVCBaldurChitin@@A'),
        'rc_suc_orig': 0x85186C,
        'rc_suc_ours': ('map', '?SUCCESS@CGameObjectArray@@2EB'),
        'rc_sha_orig': 0x851870,
        'rc_sha_ours': ('map', '?SHARED@CGameObjectArray@@2EB'),
        'rc_den_orig': 0x851871,
        'rc_den_ours': ('map', '?DENIED@CGameObjectArray@@2EB'),
        'rc_asy_orig': 0x851873,
        'rc_asy_ours': ('map', '?THREAD_ASYNCH@CGameObjectArray@@2EB'),
        'typ_orig': EXE_TYPE_SPRITE,
        'typ_ours': ('map', '?TYPE_SPRITE@CGameObject@@2EB'),
    },
    'returns': 'void',
}


def build(side, inp, pe, addrs, ctx):
    from machine import (BLK_LO, BLK_PTR, STUB_PAGE, Machine, blk_alloc)
    BLK_PTR[0] = BLK_LO
    pack = struct.pack
    size = max(CASE['this_size'], ctx.get('our_end') or 0)
    this = blk_alloc(size)
    tgt = blk_alloc(0x5400)  # sprite: posLastVisMapEntry lives at +0x5372
    vt = blk_alloc(0xA0)     # planted vtable: slots +4, +0x1C, +0x9C
    pt = blk_alloc(8)        # GetPos() point
    vtt = blk_alloc(0x20)    # GetVisibleTerrainTable() bytes
    vis = blk_alloc(0x40)    # visibility-map receiver target
    game = blk_alloc(0x10)
    chb = blk_alloc(0x2000)

    m = Machine(side, pe, addrs[side], 'thiscall', this, size, [])

    # ours-side live offsets; the orig branch uses frozen literals only
    # (pe.path on the orig side is the vanilla exe, which has no PDB)
    if side == 'ours':
        import layout
        pdb = Path(pe.path).with_suffix('.pdb')
        msgo = layout.our_offsets(pdb, 'CMessageVisibilityMapMove')
        msg_tid = msgo['m_targetId'][0]
        msg_mov = msgo['m_moveOntoList'][0]
        ch_game = layout.our_offsets(
            pdb, 'CBaldurChitin')['m_pObjectGame'][0]
        game_pad = EXE_ARRAY_OFF - \
            layout.our_offsets(pdb, 'CInfGame')['m_cObjectArray'][0]
        objo = layout.our_offsets(pdb, 'CGameObject')
        obj_area = objo['m_pArea'][0]
        obj_id = objo['m_id'][0]
        lastvis = layout.our_offsets(
            pdb, 'CGameSprite')['m_posLastVisMapEntry'][0]
        vis_off = layout.nested_offset(pdb, 'CGameArea',
                                       ('m_visibility',))
        assert m.uc.mem_read(addrs['typ_ours'], 1)[0] == 0x31
    else:
        msg_tid = EXE_MSG_TARGET
        msg_mov = EXE_MSG_MOVEONTO
        ch_game = EXE_CHITIN_GAME
        game_pad = 0
        obj_area = EXE_OBJ_AREA
        obj_id = EXE_OBJ_ID
        lastvis = EXE_SPRITE_LASTVIS
        vis_off = EXE_AREA_VIS
        assert (EXE_MSG_TARGET, EXE_MSG_MOVEONTO) == (0x4, 0xC)
        assert (EXE_CHITIN_GAME, EXE_ARRAY_OFF) == (0x1C54, 0x372C)
        assert (EXE_OBJ_AREA, EXE_OBJ_ID) == (0x12, 0x5C)
        assert (EXE_SPRITE_LASTVIS, EXE_AREA_VIS) == (0x5372, 0x860)

    # message state: the two members Run reads
    m.uc.mem_write(this + msg_tid, pack('<I', inp['tid']))
    m.uc.mem_write(this + msg_mov, pack('<B', inp['moveonto']))

    # target object: vtable -> the three planted pockets, identical
    # addresses both sides (c510D50 pattern)
    m.uc.mem_write(vt + 4, pack('<I', STUB_PAGE + OFF_GT))
    m.uc.mem_write(vt + 0x1C, pack('<I', STUB_PAGE + OFF_GP))
    m.uc.mem_write(vt + 0x9C, pack('<I', STUB_PAGE + OFF_VTT))
    m.uc.mem_write(tgt, pack('<I', vt))
    m.uc.mem_write(tgt + obj_id, pack('<I', inp['sid']))
    # m_pArea re-based per side so &pArea->m_visibility lands on `vis`
    # on BOTH sides (exe offset 0x860 vs ours' PDB offset)
    area_ptr = (vis - vis_off) if inp['area'] else 0
    m.uc.mem_write(tgt + obj_area, pack('<I', area_ptr))

    # payloads behind the two arg vcalls
    m.uc.mem_write(pt, pack('<ii', inp['px'], inp['py']))
    m.uc.mem_write(vtt, bytes((0x41, 0x42, 0x43, 0x44)))

    # chitin -> game chain; ours' real GetObjectGame reads the same
    # 0x1C54 slot the exe inlines, and ours' real GetObjectArray returns
    # its own offset, so the planted pointer is re-based by game_pad to
    # make both sides end at the same receiver game+0x372C (c5109E0)
    m.uc.mem_write(addrs['chitinb_' + side], pack('<I', chb))
    if side == 'ours':
        m.uc.mem_write(chb + ch_game, pack('<I', game + game_pad))
    else:
        m.uc.mem_write(chb + EXE_CHITIN_GAME, pack('<I', game))

    # rc bytes live out of each image; TYPE_SPRITE byte asserted 0x31
    # (exe side is startup-initialized storage: mirror ours' value if
    # the file image has not got it yet)
    rc = {k: m.uc.mem_read(addrs['rc_' + sfx + '_' + side], 1)[0]
          for k, sfx in (('SUCCESS', 'suc'), ('SHARED', 'sha'),
                         ('DENIED', 'den'), ('THREAD_ASYNCH', 'asy'))}
    if side == 'orig':
        assert rc['SUCCESS'] == 0 and rc['SHARED'] == 4 \
            and rc['DENIED'] == 5 and rc['THREAD_ASYNCH'] == 0
        if m.uc.mem_read(addrs['typ_orig'], 1)[0] != 0x31:
            m.uc.mem_write(addrs['typ_orig'], bytes([0x31]))
    rets = [rc.get(r, r) if isinstance(r, str) else r for r in inp['dq']]
    rets_writes = [[(2, [tgt])] if r == rc['SUCCESS'] else []
                   for r in rets]

    # GetDeny: scripted status wheel; the target lands in the &ppObj
    # slot (stack index 2) on SUCCESS only.  Flag arg masked: ours'
    # `mov cl,[THREAD_ASYNCH]` leaves the upper ecx bytes garbage; the
    # exe's `xor edx,edx; mov dl,[...]` happens to be clean.  &ppObj
    # masked: a caller stack slot whose address differs per frame.
    m.add_stub({'name': 'CGameObjectArray::GetDeny', 'kind': 'code',
                'addr': addrs['gd_' + side], 'conv': 'thiscall',
                'nargs': 4, 'pop': 16,
                'arg_masks': [None, None, 0xFF, 0, None],
                'rets': rets, 'rets_writes': rets_writes})
    # flag arg masked for symmetry with GetDeny (both movzx-clean here)
    m.add_stub({'name': 'CGameObjectArray::ReleaseDeny',
                'kind': 'code', 'addr': addrs['rd_' + side],
                'conv': 'thiscall', 'nargs': 3, 'pop': 12,
                'arg_masks': [None, None, 0xFF, None],
                'default': {'ret': 0}})
    # the visibility-map callees: receiver raw (the re-based `vis`),
    # stack args = (CPoint& pos, LONG id, const BYTE* vtt) all forwarded
    # from the vcalls/planted members.  AddCharacter returns BOOL
    # (ignored by both sides), RemoveCharacter returns void.
    m.add_stub({'name': 'CVisibilityMap::AddCharacter', 'kind': 'code',
                'addr': addrs['ac_' + side], 'conv': 'thiscall',
                'nargs': 3, 'pop': 12,
                'arg_masks': [None, None, None, None],
                'default': {'ret': 1}})
    m.add_stub({'name': 'CVisibilityMap::RemoveCharacter', 'kind': 'code',
                'addr': addrs['rm_' + side], 'conv': 'thiscall',
                'nargs': 3, 'pop': 12,
                'arg_masks': [None, None, None, None],
                'default': {'ret': 0}})

    # target dispatch through the planted table; receiver raw (tgt)
    m.add_stub({'name': 'CGameObject::GetObjectType', 'kind': 'code',
                'addr': STUB_PAGE + OFF_GT, 'conv': 'thiscall',
                'nargs': 0, 'pop': 0, 'arg_masks': [None],
                'rets': [inp['typ'], inp['typ']]})
    # GetPos returns a reference to the planted CPoint (the add arm
    # copies its 8 bytes into m_posLastVisMapEntry, twice-called)
    m.add_stub({'name': 'CGameObject::GetPos', 'kind': 'code',
                'addr': STUB_PAGE + OFF_GP, 'conv': 'thiscall',
                'nargs': 0, 'pop': 0, 'arg_masks': [None],
                'default': {'ret': pt}})
    # GetVisibleTerrainTable returns the planted BYTE table
    m.add_stub({'name': 'CGameSprite::GetVisibleTerrainTable',
                'kind': 'code', 'addr': STUB_PAGE + OFF_VTT,
                'conv': 'thiscall', 'nargs': 0, 'pop': 0,
                'arg_masks': [None], 'default': {'ret': vtt}})
    return m


W = dict(tid=0x4001, moveonto=1, typ=0x31, sid=0x2A, area=1,
         px=-13, py=77, dq=('SUCCESS',))

SETS = {
    # add arm: AddCharacter(pos, id, vtt) + posLastVisMapEntry copy
    'add-hit': dict(W),
    # remove arm: moveonto clear -> RemoveCharacter, no posLast copy
    'remove-hit': dict(W, moveonto=0),
    # deny wheel spins twice (SHARED then DENIED) into the add arm
    'add-retry2': dict(W, dq=('SHARED', 'DENIED', 'SUCCESS')),
    # non-sprite target: SUCCESS, no visibility call, still ReleaseDeny
    'wrongtype': dict(W, typ=0x21),
    # deny returns neither retry code nor SUCCESS: bail with no release
    'deny-fail': dict(W, dq=(0x42,)),
    # NULL m_pArea: no visibility call, no GetPos copy, still ReleaseDeny
    'area-null': dict(W, area=0),
}
