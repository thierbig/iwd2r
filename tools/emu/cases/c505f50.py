"""0x505F50 CMessageSetDialogResRef::Run -- emulator case.

Shape (exe 0x505F50..0x506050, evidence 505F50.md; ours
CMessageSetDialogResRef::Run src/CMessage.cpp ~23017): the c505660 Run
shape with a CResRef copy instead of an integer store.

    do { do { rc = GetDeny(m_targetId, THREAD_ASYNCH, &pSprite,
              INFINITE); } while (rc == SHARED); } while (rc == DENIED);
    if (rc == SUCCESS) {
        if (pSprite->GetObjectType() == TYPE_SPRITE)   -- vtable +4, '1'
            pSprite->m_dialog = m_cResRefDialog;       -- 8 bytes
        ReleaseDeny(m_targetId, THREAD_ASYNCH, INFINITE);
    }

Destination proven from the image, not the decompiler: Ghidra renders the
assignment as CResRef::operator=(dead stack local, this+0xC) -- an
artifact.  The hidden arg is the SRET slot of the by-value
`CResRef operator=(const CResRef&)`; asm 0x505fbc..0x505fcb:

    lea ecx,[esi+0xc]; push ecx     ; src = this->m_cResRefDialog
    lea edx,[esp+0xc]; push edx     ; arg1 = hidden sret slot (dead)
    lea ecx,[eax+0x56dc]; call 0x78ac30   ; ecx = DEST = sprite->m_dialog

and 0x78AC30 copies 8 bytes from [esp+8] to [ecx] then mirrors them into
the sret slot -- the copy 0x505F50.md shows the port never makes is a
ghost; the real dest matches ours (`pSprite->m_dialog = ...`, CGameSprite
m_dialog at +0x56DC).

CResRef::operator= runs FOR REAL on both sides (no stub): exe 0x78AC30 is
a pure 8-byte copy; ours is the out-of-line memcpy-based CResRef.cpp:150
(c505dc0's ('import','memcpy') iat stub covers the CRT import).  The
verdict therefore compares the actual copy into sprite->m_dialog, exe
offset 0x56DC asserted, ours its live layout offset.

Ours runs CBaldurChitin::GetObjectGame + CInfGame::GetObjectArray for
real; game blob is pointer-only (GetDeny/GetObjectType/ReleaseDeny
stubbed).  c5058e0/c505b60 pattern.

SETS cover:
  success      GetDeny SUCCESS first try, type 0x31: 8-byte resref lands
               at sprite->m_dialog, ReleaseDeny runs.
  not-sprite   type 0x20: poison preserved (no copy), ReleaseDeny runs.
  retry        SHARED(4) -> DENIED(5) -> SUCCESS: copy happens after the
               dance (the --verbose flip set).
  deny-fail    DELETED(2): no copy, NO ReleaseDeny.
  zero-resref  8 zero bytes still copied.
  fullwidth    id -1, 0xAA/0x55 pattern bytes.
"""
import struct
from pathlib import Path

CHITIN_GAME_ORIG = 0x1C54     # exe [chitin+0x1c54] = CInfGame*
DIALOG_ORIG = 0x56DC          # exe CGameSprite m_dialog (asm 0x505fc5)

CASE = {
    'name': 'CMessageSetDialogResRef::Run',
    'short': 'SetDialogResRef::Run',
    'exe': 0x505F50,
    'ours': 'CMessageSetDialogResRef::Run',
    'convention': 'thiscall',
    'this_class': 'CMessageSetDialogResRef',
    'this_size': 0x14,
    'members': ('m_targetId', 'm_cResRefDialog'),
    'field_mapped': True,
    'extra': {'chitin_orig': 0x8CF6DC,
              'chitin_ours': ('map', '?g_pBaldurChitin@@3PAVCBaldurChitin@@A'),
              'getdeny_orig': 0x599C70,
              'getdeny_ours': ('map',
                               '?GetDeny@CGameObjectArray@@QAEEHEPAPAVCGame'
                               'Object@@I@Z'),
              'releasedeny_orig': 0x59A010,
              'releasedeny_ours': ('map',
                                   '?ReleaseDeny@CGameObjectArray@@QAEEHEI@'
                                   'Z'),
              # vtable slot +4 type check: exe anchor mapped-but-never-run
              # (c509b80 pattern); ours hooks its real virtual.
              'objtype_orig': 0x599A50,
              'objtype_ours': ('map', '?GetObjectType@CGameObject@@UAEEXZ'),
              # ours' out-of-line CResRef::operator= calls CRT memcpy
              'memcpyiat_ours': ('import', 'memcpy')},
    'returns': 'void',
}

W = dict(id=0x1234, sprite_type=0x31, share=(),
         resref=b'AR3000\x00\x00')

SETS = {
    'success': dict(W),
    # type 0x20 != TYPE_SPRITE(0x31): m_dialog keeps its poison
    'not-sprite': dict(W, sprite_type=0x20),
    # SHARED(4) -> DENIED(5) -> default SUCCESS: three GetDeny calls
    'retry': dict(W, share=(4, 5)),
    # DELETED(2): epilogue only -- no copy, NO ReleaseDeny
    'deny-fail': dict(W, share=(2,)),
    # boundary: all-zero resref still copied byte for byte
    'zero-resref': dict(W, resref=b'\x00' * 8),
    # negative id, distinctive pattern bytes
    'fullwidth': dict(W, id=-1, resref=b'\xAA\x55\xAA\x55\x11\x22\x33\x44'),
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    if side == 'ours':
        import layout
        pdb = Path(pe.path).with_suffix('.pdb')
        chitin_game = layout.our_offsets(
            pdb, 'CBaldurChitin')['m_pObjectGame'][0]
        dialog = layout.our_offsets(pdb, 'CGameSprite')['m_dialog'][0]
    else:
        chitin_game = CHITIN_GAME_ORIG
        dialog = DIALOG_ORIG
        assert DIALOG_ORIG == 0x56DC
    BLK_PTR[0] = BLK_LO
    this = blk_alloc(0x14)
    sprite = blk_alloc(0x56F0)        # vptr at +0, m_dialog +0x56DC
    vtbl = blk_alloc(0x10)            # slot +4 only
    chitin = blk_alloc(0x1C58)
    game = blk_alloc(0x100)   # pointer-only: GetDeny/GetObjectType stubbed,
                              # nothing dereferences into the CInfGame blob
                              # (c5058e0 precedent: the full 0x3900 blob
                              # would blow the 0x8000 bump area)

    m = Machine(side, pe, addrs[side], 'thiscall', this, 0x14, [])
    off = ctx['off'][side]
    if side == 'orig':
        assert off['m_targetId'] == 4
        assert off['m_cResRefDialog'] == 0xC
    m.set_this(off['m_targetId'], struct.pack('<i', inp['id']))
    m.set_this(off['m_cResRefDialog'], inp['resref'])
    m.uc.mem_write(vtbl + 4, struct.pack('<I', addrs['objtype_' + side]))
    m.uc.mem_write(sprite + 0, struct.pack('<I', vtbl))
    m.uc.mem_write(chitin + chitin_game, struct.pack('<I', game))
    m.uc.mem_write(addrs['chitin_' + side], struct.pack('<I', chitin))
    m.uc.mem_write(sprite + dialog, b'\x99' * 8)   # poisoned pre-state

    hit = {'writes': [(2, [sprite])], 'ret': 0}
    gs = {'name': 'CGameObjectArray::GetDeny', 'kind': 'code',
          'addr': addrs['getdeny_' + side], 'conv': 'thiscall',
          'nargs': 4, 'pop': 16,
          'arg_masks': [0, None, 0xFF, None, None],
          'default': hit}
    if inp['share']:
        gs['rets'] = list(inp['share'])
    m.add_stub(gs)
    m.add_stub({'name': 'CGameObjectArray::ReleaseDeny', 'kind': 'code',
                'addr': addrs['releasedeny_' + side], 'conv': 'thiscall',
                'nargs': 3, 'pop': 12,
                'arg_masks': [0, None, 0xFF, None],
                'default': {'ret': 0}})
    m.add_stub({'name': 'CGameObject::GetObjectType', 'kind': 'code',
                'addr': addrs['objtype_' + side], 'conv': 'thiscall',
                'nargs': 0, 'pop': 0,
                'default': {'ret': inp['sprite_type']}})
    if side == 'ours':
        # ours' CResRef::operator= (memcpy-based, CResRef.cpp:150); the
        # exe's 0x78AC30 is pure inline copy and needs no import
        m.add_stub({'name': 'memcpy', 'kind': 'iat',
                    'addr': addrs['memcpyiat_ours'], 'conv': 'cdecl',
                    'nargs': 3, 'pop': 0, 'action': 'copy',
                    'inline_ok': True})
    return m
