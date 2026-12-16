"""emu case 0x4FDD30 CMessageContinueDialog::UnmarshalMessage.

All-EQUAL row: ours' body is fully implemented (src/CMessage.cpp marker
0x4FDD30, asserts 9976 / 10068) and matches the exe listing semantics
recorded in docs/evidence/4FDD30.md.

exe body (evidence 4FDD30.md, listing 0x4FDD30-0x4FDF7C, ret 8):

  - guards pData NULL -> UtilAssert 0x780C00 (line 0x26F8 = 9976).
    Undriven: the fixture always hands a real buffer.
  - cnt = SPEC_MSG_HEADER_LENGTH ([0x85E670] exe image value 3 = ours'
    out-of-line static const in its own .data -- both sides read their
    own image's initialized 3, no plant).
  - four (PLAYER_ID, LONG) remote pairs decoded off the wire and mapped
    through CGameRemoteObjectArray::Find 0x59B300 (push order out/player/
    object, return == TRUE) -- the four miss semantics ARE the row:

      member          hit        miss + exact sentinel pair      miss, else
      m_targetId      localId    INVALID_INDEX                   INVALID_INDEX (no sentinel test)
      m_sourceSpriteId localId   INVALID_INDEX                   member left UNCHANGED
      m_talkerIndex   localId    INVALID_INDEX                   return FALSE (0x4FDF65 xor eax,eax)
      m_characterIndex localId   INVALID_INDEX                   INVALID_INDEX (no sentinel test)

    The sentinel pair is remoteObjectID == INVALID_INDEX (image dword
    [0x851878] = -1, both sides' image constants) && remotePlayerID == 0.
  - two length-prefixed strings (SHORT movsx lengths at payload +0x08 /
    +0x1E+nameLen) assigned into m_name [ebx+0xC] / m_nextDialog
    [ebx+0x20] through the ConstructWithLength 0x7FA7F5 / operator=
    0x7FCD07 / Destruct 0x7FCC1A temp triplet: the exe copies the wire
    bytes to a stack scratch inline (rep movs) and ours' codegen copies
    through its imported memcpy before the same ctor call -- both call
    sites record (STACK*, len) so the wire layout is pinned by the
    compared CALL args and the member keeps its planted poison (the
    assigns are stubbed, c511f40 shape).
  - scalars m_entryIndex/m_marker/m_nameColor/m_nextEntryIndex and the
    m_flag byte, then cnt == dwSize -> UtilAssert (line 0x2754 = 10068),
    skipped by je when equal.  Driven by the 'bad-size' set: dwSize one
    short stops the run at the assert (noreturn both sides, c7122e0
    shape -- arg_masks [0,0] drop the compiled-in __LINE__/__FILE__,
    arg_cstr compares the stringized condition).  After a fired assert
    the exe still returns TRUE, ours never returns -- the termination
    compare is the honest one (only the talker-miss arm returns FALSE).

Fixture: g_pBaldurChitin -> CChitin -> CInfGame chain (exe literals
0x8CF6DC/+0x1C54, ours the live PDB offsets, which the build's layout
work has made equal), remote array embedded at a fixed game+0x3800 on
both sides (exe +0x375A / ours live m_cRemoteObjectArray, c511f40
pattern), members poisoned per-slot so 'left unchanged' really means
unchanged (0xFEEDFACE for m_sourceSpriteId).  Find is stubbed with
rets/rets_writes sequences (out-param is stack arg slot 2); the string
family is stubbed on both sides.

Sets: 'all-hit', 'target-miss' (non-sentinel pair, proves no sentinel
test), 'source-sentinel' / 'source-unchanged' (the two source arms),
'talker-false' (the only FALSE exit) / 'talker-sentinel',
'character-miss' (non-sentinel pair), 'empty-strings' (zero lengths,
full-width edge ids), and 'bad-size' (drives the tail assert).
"""

import struct
from pathlib import Path

CHITIN_GLOBAL = 0x8CF6DC    # exe g_pBaldurChitin (.data)
CHITIN_GAME = 0x1C54        # exe CChitin+0x1C54 -> CInfGame
GAME_RARRAY = 0x375A        # exe CInfGame embedded CGameRemoteObjectArray

CASE = {
    'name': 'CMessageContinueDialog::UnmarshalMessage',
    'short': 'MP wire unmarshal: four Find dances with per-member miss '
             'semantics (INVALID / unchanged / return FALSE); ours fully '
             'implemented -> all-EQUAL',
    'exe': 0x4FDD30,
    'ours': ('map', '?UnmarshalMessage@CMessageContinueDialog@@UAEHPAEI@Z'),
    'convention': 'thiscall',
    'this_class': 'CMessageContinueDialog',
    'this_size': 0x34,
    'members': ('m_targetId', 'm_name', 'm_entryIndex', 'm_marker',
                'm_nameColor', 'm_sourceSpriteId', 'm_nextDialog',
                'm_talkerIndex', 'm_characterIndex', 'm_nextEntryIndex',
                'm_flag'),
    'field_mapped': False,
    'returns': 'u32',
    'extra': {
        'chitin_orig': CHITIN_GLOBAL,
        'chitin_ours': ('map', '?g_pBaldurChitin@@3PAVCBaldurChitin@@A'),
        'find_orig': 0x59B300,
        'find_ours': ('map', '?Find@CGameRemoteObjectArray@@QAEHIHAAH@Z'),
        'ctorptrlen_orig': 0x7FA7F5,
        'ctorptrlen_ours': ('map', '??0CString@@QAE@PBDH@Z'),
        'cstringassign_orig': 0x7FCD07,
        'cstringassign_ours': ('map', '??4CString@@QAEAAV0@ABV0@@Z'),
        'cstringdtor_orig': 0x7FCC1A,
        'cstringdtor_ours': ('map', '??1CString@@QAE@XZ'),
        'ctor0arg_ours': ('map', '??0CString@@QAE@XZ'),
        'memcpyiat_ours': ('import', 'memcpy'),
        'assert_orig': 0x780C00,
        'assert_ours': ('map', '?UtilAssert@CUtil@@SAXHPBD00@Z'),
    },
}

_POISON = {'m_targetId': 0xDEADBEEF, 'm_entryIndex': 0x11111111,
           'm_marker': 0x22222222, 'm_nameColor': 0x33333333,
           'm_sourceSpriteId': 0xFEEDFACE, 'm_talkerIndex': 0x44444444,
           'm_characterIndex': 0x55555555, 'm_nextEntryIndex': 0x66666666,
           'm_flag': 0xAA}

# (player, object) remote pair and the localObjectID a hit hands back,
# per dance: target / source / talker / character.
_BASE = dict(name=b'Sala', next=b'Hello', size_delta=0,
             t=(0x101, 0x201), s=(0x102, 0x202),
             k=(0x103, 0x203), c=(0x104, 0x204),
             localIds=[0x777, 0x888, 0x999, 0xAAA],
             hits=[1, 1, 1, 1], entry=0x55, marker=0x66, color=0x77,
             nextEntry=0x88, flag=1)

SETS = {
    'all-hit': dict(_BASE),
    'target-miss': dict(_BASE, t=(0x7FFFFFFF, 0x12345678),
                        hits=[0, 1, 1, 1]),
    'source-sentinel': dict(_BASE, s=(0, -1), hits=[1, 0, 1, 1]),
    'source-unchanged': dict(_BASE, s=(5, 7), hits=[1, 0, 1, 1]),
    'talker-false': dict(_BASE, k=(5, 7), hits=[1, 1, 0]),
    'talker-sentinel': dict(_BASE, k=(0, -1), hits=[1, 1, 0, 1]),
    'character-miss': dict(_BASE, c=(7, 9), hits=[1, 1, 1, 0]),
    'empty-strings': dict(_BASE, name=b'', next=b'',
                          t=(-5, 0x7FFFFFFF), c=(-0x80000000, 0)),
    'bad-size': dict(_BASE, size_delta=-1),
}


def _wire(inp):
    n1, n2 = len(inp['name']), len(inp['next'])
    w = struct.pack('<3x')                       # spec header, skipped
    w += struct.pack('<ii', *inp['t'])           # target pair
    w += struct.pack('<h', n1) + inp['name']     # name
    w += struct.pack('<iii', inp['entry'], inp['marker'], inp['color'])
    w += struct.pack('<ii', *inp['s'])           # source-sprite pair
    w += struct.pack('<h', n2) + inp['next']     # nextDialog
    w += struct.pack('<ii', *inp['k'])           # talker pair
    w += struct.pack('<ii', *inp['c'])           # character pair
    w += struct.pack('<iB', inp['nextEntry'], inp['flag'])
    return w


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
        chitin_game, game_rarray = CHITIN_GAME, GAME_RARRAY
    BLK_PTR[0] = BLK_LO
    wire = _wire(inp)
    wire_len = len(wire) + inp['size_delta']
    this = blk_alloc(0x34)
    pdata = blk_alloc(len(wire))
    dwsize = blk_alloc(4)
    chitin = blk_alloc(0x1C58)
    game = blk_alloc(0x3900)                    # one base, carved per side
    rarray = game + 0x3800                      # fixed both sides
    game_side = rarray - game_rarray
    m = Machine(side, pe, addrs[side], 'thiscall', this, 0x34,
                [('pData', pdata, len(wire), 'ref'),
                 ('dwSize', dwsize, 4, 'val')])
    m.set_arg('dwSize', 0, struct.pack('<I', wire_len))
    off = ctx['off'][side]
    m.set_this(off['m_targetId'], struct.pack('<I', _POISON['m_targetId']))
    for name, poison in _POISON.items():
        m.set_this(off[name], struct.pack('<I', poison))
    m.set_this(off['m_name'], struct.pack('<I', 0xC0DEC0DE))
    m.set_this(off['m_nextDialog'], struct.pack('<I', 0xBEEFCAFE))
    m.uc.mem_write(pdata, wire)
    m.uc.mem_write(chitin + chitin_game, struct.pack('<I', game_side))
    m.uc.mem_write(addrs['chitin_' + side], struct.pack('<I', chitin))

    # out-param is stack arg slot 2 (playerId, objectId, &localObjectID);
    # a miss leaves the caller's local untouched, like the exe.
    m.add_stub({'name': 'CGameRemoteObjectArray::Find', 'kind': 'code',
                'addr': addrs['find_' + side], 'conv': 'thiscall',
                'nargs': 3, 'pop': 12,
                'rets': list(inp['hits']),
                'rets_writes': [[(2, [lid])] if hit else []
                                for hit, lid
                                in zip(inp['hits'], inp['localIds'])]})
    m.add_stub({'name': 'CString::CString(char*,int)', 'kind': 'code',
                'addr': addrs['ctorptrlen_' + side], 'conv': 'thiscall',
                'nargs': 2, 'pop': 8, 'default': {'ret': 0}})
    m.add_stub({'name': 'CString::operator=', 'kind': 'code',
                'addr': addrs['cstringassign_' + side], 'conv': 'thiscall',
                'nargs': 1, 'pop': 4, 'default': {'ret': 0}})
    m.add_stub({'name': 'CString::~CString', 'kind': 'code',
                'addr': addrs['cstringdtor_' + side], 'conv': 'thiscall',
                'nargs': 0, 'pop': 0, 'default': {'ret': 0},
                'inline_ok': True})
    m.add_stub({'name': 'CUtil::UtilAssert', 'kind': 'code',
                'addr': addrs['assert_' + side], 'conv': 'cdecl',
                'nargs': 4, 'pop': 0, 'noreturn': True,
                'arg_masks': [0, 0, None, None],
                'arg_cstr': [False, False, True, False]})
    if side == 'ours':
        # ours' codegen default-constructs its own temp CString(s) and
        # copies the wire through its imported memcpy where the exe
        # inlines rep movs -- count asymmetries, not behavior.
        m.add_stub({'name': 'CString::CString', 'kind': 'code',
                    'addr': addrs['ctor0arg_ours'], 'conv': 'thiscall',
                    'nargs': 0, 'pop': 0, 'default': {'ret': 0},
                    'inline_ok': True})
        m.add_stub({'name': 'memcpy', 'kind': 'iat',
                    'addr': addrs['memcpyiat_ours'], 'conv': 'cdecl',
                    'nargs': 3, 'pop': 0, 'action': 'copy',
                    'inline_ok': True})
    return m
