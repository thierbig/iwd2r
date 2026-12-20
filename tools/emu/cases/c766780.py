"""0x766780 CObjectMarker::RemoveFromArea(), emulated against our port of
the same method (src/CObjectMarker.cpp CObjectMarker::RemoveFromArea).

Shape (exe 0x766780..0x7667CD, ours at
?RemoveFromArea@CObjectMarker@@UAEXXZ 0x6B1090): tear the base down via
CGameObject::RemoveFromArea, then unregister this marker with
CGameObjectArray::Delete(m_id, THREAD_ASYNCH, NULL, INFINITE) over the
chitin -> game -> array chain, and when the returned status byte equals
the SUCCESS byte static, kill this through the vtable slot-0 scalar
deleting dtor (flag 1).  void thiscall, callee pops no stack args
(plain ret both sides).

Waivers, all listing-verified (exe listing / ours-6b1090 listing):
1.  Accessor chain: the exe inlines both hops (mov eax,ds:0x8CF6DC at
    0x766788; mov eax,[eax+0x1C54] at 0x76678D; lea ecx,[eax+0x372C] at
    0x7667A4); ours makes two real out-of-line calls (CBaldurChitin::
    GetObjectGame 0x48D420 = `mov eax,[ecx+0x1C54]; ret`, CInfGame::
    GetObjectArray 0x639290 = `lea eax,[ecx+0x372C]; ret`, via ILTs
    0x40C8C9 / 0x409232) over planted memory.  The offsets are
    identical on both sides, so the planted chitin blob spans +0x1C54
    (exe frozen literal, ours live PDB offset) and the game token blob
    carries game_pad = 0x372C - live m_cObjectArray (computes 0),
    putting ours' real accessor chain on the same receiver
    game+0x372C the exe computes inline (c766730 waiver 1 class).
    No stub events on the accessor hops.
2.  Delete seam: stubbed name-matched both sides (exe 0x59A530, ours
    ?Delete@CGameObjectArray@@QAEEHEPAPAVCGameObject@@I@Z 0x59C340 via
    ILT 0x40AB1E), thiscall 4 stack args pop 16.  pnID is m_id at
    this+0x5C on BOTH sides (exe mov edx,[esi+0x5C] at 0x766793, ours
    push [esi+0x5C] at 0x6B10B7), ppObj is the NULL literal, ta is
    INFINITE.  The thread byte static (exe ds:0x851873 loaded through
    a zeroed ecx at 0x766796-0x76679E; ours ds:0xC58AFB loaded with
    mov dl over the entry-time edx at 0x6B10AA) is masked 0xFF in the
    compared call record per the c405a10 class - the byte value itself
    is seeded identically on both sides.  The stub returns the status
    byte: the default 0 lands on the SUCCESS static seeded 0 (exe
    ds:0x85186C, ours ds:0xC58AF4); the 'del-fail' set returns 5 to
    drive the skip arm.
3.  Deleting-dtor seam: the success tail is a virtual call through
    vtable slot 0 with flag 1 (exe mov edx,[esi]; push 0x1; call
    DWORD PTR [edx] at 0x7667C4-0x7667CA; ours mov eax,[esi]; push
    0x1; call DWORD PTR [eax] at 0x6B10C7-0x6B10CD).  The fixture
    plants a one-slot fake vtable at [this] holding the per-side
    scalar deleting dtor stub address (exe ??_ECObjectMarker@@UAEPAXI@Z
    0x766670, ours same symbol 0x6B0D80 via the map); the stub is a
    no-op compared on both sides (this + flag 1).  The real teardown
    bodies are row 0x766690's territory (verified there), so only the
    seam call is compared here.  The test esi,esi NULL guard
    (0x7667C0) is undriven by design - this is never NULL inside a
    method body.

Undriven: the two status arms are both driven (SUCCESS and the 5
skip); nothing else is reachable.

Fixture note: ours-side offsets (chitin m_pObjectGame, game
m_cObjectArray) are read live from the PDB via layout; nothing
hard-codes an ours-side offset.  The exe-side offsets are frozen
listing literals.
"""

import struct
from pathlib import Path

# exe-side seams, frozen listing literals (exe 0x766780 listing)
EXE_CHITIN_GAME = 0x1C54   # CBaldurChitin m_pObjectGame (exe inline literal)
EXE_ARRAY_OFF = 0x372C     # CInfGame m_cObjectArray (exe inline literal)
MARKER_ID = 0x1234

CASE = {
    'name': 'CObjectMarker::RemoveFromArea',
    'short': 'RemoveFromArea tears the base down then unregisters',
    'exe': 0x766780,
    'ours': ('map', '?RemoveFromArea@CObjectMarker@@UAEXXZ'),
    'convention': 'thiscall',
    'this_class': 'CObjectMarker',
    'this_size': 0x8A,
    'members': (),
    'field_mapped': False,
    'returns': 'void',
    'extra': {
        'base_orig': 0x4C7F60,
        'base_ours': ('map', '?RemoveFromArea@CGameObject@@UAEXXZ'),
        'del_orig': 0x59A530,
        'del_ours': ('map', '?Delete@CGameObjectArray@@QAEEHEPAPAVCGameObject@@I@Z'),
        'dtor_orig': 0x766670,
        'dtor_ours': ('map', '??_ECObjectMarker@@UAEPAXI@Z'),
        'chitinb_orig': 0x8CF6DC,
        'chitinb_ours': ('map', '?g_pBaldurChitin@@3PAVCBaldurChitin@@A'),
        'suc_orig': 0x85186C,
        'suc_ours': ('map', '?SUCCESS@CGameObjectArray@@2EB'),
        'ta_orig': 0x851873,
        'ta_ours': ('map', '?THREAD_ASYNCH@CGameObjectArray@@2EB'),
    },
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_PTR, BLK_LO, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO
    pack = struct.pack

    # deterministic blobs, identical addresses both sides
    size = max(CASE['this_size'], ctx.get('our_end') or 0)
    this = blk_alloc(size)
    game = blk_alloc(0x10)      # address-computed only (+0x372C receiver)
    chitin = blk_alloc(0x2000)  # spans chitin+0x1C54 (real deref in ours)
    vt = blk_alloc(0x10)        # one-slot fake vtable for the success tail
    m = Machine(side, pe, addrs[side], 'thiscall', this, size, ())

    if side == 'ours':
        import layout
        pdb = Path(pe.path).with_suffix('.pdb')
        ch_game = layout.our_offsets(pdb, 'CBaldurChitin')['m_pObjectGame'][0]
        game_pad = EXE_ARRAY_OFF - \
            layout.our_offsets(pdb, 'CInfGame')['m_cObjectArray'][0]
    else:
        ch_game = EXE_CHITIN_GAME
        game_pad = 0

    # chitin -> game chain; ours' real GetObjectGame/GetObjectArray land
    # on the exe's inlined game+0x372C receiver (waiver 1)
    m.uc.mem_write(addrs['chitinb_' + side], pack('<I', chitin))
    m.uc.mem_write(chitin + ch_game, pack('<I', game + game_pad))

    # fake vtable: slot 0 = per-side scalar deleting dtor stub (waiver 3);
    # m_id at this+0x5C both sides (waiver 2)
    m.uc.mem_write(vt, pack('<I', addrs['dtor_' + side]))
    m.uc.mem_write(this, pack('<I', vt))
    m.uc.mem_write(this + 0x5C, pack('<I', MARKER_ID))

    # status byte statics the caller reloads after the Delete call
    for nm, val in (('suc', 0), ('ta', 3)):
        m.uc.mem_write(addrs[nm + '_' + side], bytes([val]))

    # base teardown, void thiscall, no stack args
    m.add_stub({'name': 'CGameObject::RemoveFromArea', 'kind': 'code',
                'addr': addrs['base_' + side], 'conv': 'thiscall',
                'nargs': 0, 'pop': 0,
                'default': {'ret': 0}})

    # unregistration seam; the ta byte load is masked 0xFF (waiver 2)
    m.add_stub({'name': 'CGameObjectArray::Delete', 'kind': 'code',
                'addr': addrs['del_' + side], 'conv': 'thiscall',
                'nargs': 4, 'pop': 16,
                'arg_masks': [None, None, 0xFF, None, None],
                'default': {'ret': inp['del']}})

    # scalar deleting dtor stub compared, teardown out of scope (waiver 3)
    m.add_stub({'name': 'CObjectMarker::scalar deleting dtor', 'kind': 'code',
                'addr': addrs['dtor_' + side], 'conv': 'thiscall',
                'nargs': 1, 'pop': 4,
                'default': {'ret': 0}})
    return m


W = {'del': 0}

SETS = {
    # SUCCESS: base teardown, Delete(m_id, THREAD_ASYNCH, NULL, INFINITE),
    # then the vtable slot-0 deleting dtor with flag 1
    'del-ok': dict(W),
    # non-SUCCESS: unregistration fails, no delete-this
    'del-fail': {'del': 5},
}
