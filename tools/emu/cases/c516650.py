"""0x516650 CMessageEndGame::Run -- forward the termination fields to
CInfGame.

Evidence docs/evidence/516650.md; read from the vanilla disassembly
(0x516650-0x5165E0's sibling).  NO asserts: the exe reads chitin ->
game (inlined accessor chain, game at chitin+0x1C54) and tail-calls
CInfGame::ReadyCharacterTerminationSequence 0x5C2570(field_C
[this+0xC], field_10 [this+0x10]) -- void(int, int), thiscall.  ours
matches shape-for-shape (g_pBaldurChitin->GetObjectGame()->
ReadyCharacterTerminationSequence(m_?, m_?)); the callee is stubbed on
BOTH sides with NO arg masks -- receiver, both int args and the void
return all compared.

Fixture: chitin seam of c5160E0 (chitin block carved at the side's own
m_pObjectGame offset; the game pointer value is our choice -- nothing
dereferences it, the callee is a stub).  No UtilAssert stub: Run must
not assert on either side.

MEASURED (build 0bcfe3327, 2026-12-22): 2/2 EQUAL.
"""

import struct
from pathlib import Path

CHITIN_GAME_ORIG = 0x1C54   # -> CInfGame* (exe inline accessor offset)

CASE = {
    'name': 'CMessageEndGame::Run',
    'short': 'CMessageEndGame::Run',
    'exe': 0x516650,
    'ours': 'CMessageEndGame::Run',
    'convention': 'thiscall',
    'this_class': 'CMessageEndGame',
    'this_size': 0x14,
    'members': ('field_C', 'field_10'),
    'field_mapped': True,
    'extra': {'chitin_orig': 0x8CF6DC,
              'chitin_ours': ('map', '?g_pBaldurChitin@@3PAVCBaldurChitin@@A'),
              'ready_orig': 0x5C2570,
              'ready_ours': ('map',
                             '?ReadyCharacterTerminationSequence@CInfGame@@QAEXHH@Z')},
    'returns': 'void',
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    if side == 'ours':
        import layout
        pdb = Path(pe.path).with_suffix('.pdb')
        chitin_game = layout.our_offsets(
            pdb, 'CBaldurChitin')['m_pObjectGame'][0]
    else:
        chitin_game = CHITIN_GAME_ORIG
    BLK_PTR[0] = BLK_LO
    this = blk_alloc(0x14)
    chitin = blk_alloc(0x1C58)
    game = blk_alloc(0x100)
    m = Machine(side, pe, addrs[side], 'thiscall', this, 0x14, [])
    m.set_this(0, b'\x66' * 0x14)
    m.set_this(ctx['off'][side]['field_C'], struct.pack('<i', inp['fieldC']))
    m.set_this(ctx['off'][side]['field_10'],
               struct.pack('<I', inp['field10']))
    m.uc.mem_write(chitin + chitin_game, struct.pack('<I', game))
    m.uc.mem_write(addrs['chitin_' + side], struct.pack('<I', chitin))
    # Receiver + both args compared (no masks): the call must carry
    # game as ECX and the two wire fields as stack args, on both sides.
    m.add_stub({'name': 'CInfGame::ReadyCharacterTerminationSequence',
                'kind': 'code', 'addr': addrs['ready_' + side],
                'conv': 'thiscall', 'nargs': 2, 'pop': 8,
                'arg_masks': [None, None, None],
                'default': {'ret': 0}})
    return m


SETS = {
    'r1-plain': dict(fieldC=1, field10=2),
    'r2-wide': dict(fieldC=-1, field10=0x7FFFFFFF),
}
