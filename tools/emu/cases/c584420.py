"""Emu case 0x584420 CLUAConsole::CountArgs.

130-byte field-arithmetic helper (0x584420..0x5844A1): nId = field_0 - 12;
nId <= 0x1b indexes the exe's byte shape table at 0x5844C4 (28 entries,
byte-verified == ours' bArgShape in build()) and jumps through the 8-entry
table at 0x5844A4; out-of-range and shape 7 both run the unknown-command
arm: field_0 = -3, call CommandNotFound 0x584320, return 0.  Ours
(src/CLUAConsole.cpp:119) ports the same dispatch as a switch over the
identical static table; both sides read field_0/field_8/field_C at the
same offsets (0/8/0xC -- live-PDB-asserted) and write only field_0.

Stub plan: CommandNotFound is the one printing arm -- stubbed BOTH sides
under the same name, RECORDED (not inline_ok) so the cnf sets compare the
[field_0=-3 write, CN call, ret 0] stream end to end.  No other calls on
either side; sets with a shape arm produce an empty call stream.

Plants: field_0 = id + 12, field_8, field_C from the set dict; the
compared this-window is 0x10 (field_0..field_C).
"""
import struct

EXE_SHAPE = 0x5844C4        # exe's 28-byte shape table (inside the function)
OURS_TABLE = [
    0, 0, 0, 7, 1, 2, 3, 7, 7, 2, 7, 7, 1, 0, 4,
    7, 1, 5, 7, 7, 7, 7, 7, 7, 7, 6, 0, 0,
]

CASE = {
    'name': 'c584420',
    'short': 'CountArgs',
    'exe': 0x584420,
    'ours': ('map', '?CountArgs@CLUAConsole@@QAEHXZ'),
    'convention': 'thiscall',
    'this_class': 'CLUAConsole',
    'this_size': 0x10,
    'members': ('field_0', 'field_8', 'field_C'),
    'field_mapped': True,
    'returns': 'u32',
    'extra': {
        'cnf_orig': 0x584320,  # CLUAConsole::CommandNotFound (exe)
        'cnf_ours': ('map', '?CommandNotFound@CLUAConsole@@QAEXXZ'),
    },
}

SETS = {
    'set1-shape0': dict(id=0, f8=5, fc=2),
    'set2-arm1-hit': dict(id=4, f8=1, fc=2),
    'set3-arm1-miss': dict(id=4, f8=7, fc=2),
    'set4-arm2-hit': dict(id=5, f8=9, fc=1),
    'set5-arm5-hit': dict(id=17, f8=1, fc=2),
    'set6-arm6': dict(id=25, f8=4, fc=2),
    'set7-cnf': dict(id=3, f8=2, fc=1),
    'set8-range': dict(id=42, f8=1, fc=2),
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc

    BLK_PTR[0] = BLK_LO
    this = blk_alloc(CASE['this_size'])
    m = Machine(side, pe, addrs[side], 'thiscall', this,
                CASE['this_size'], [])

    # exe's in-image shape table must equal ours' static table (port check).
    if side == 'orig':
        raw = m.uc.mem_read(EXE_SHAPE, len(OURS_TABLE))
        assert list(raw) == OURS_TABLE, list(raw)

    # live-PDB field offsets: both sides' fields at the exe offsets.
    if side == 'ours':
        import layout
        from pathlib import Path
        pdb = Path(pe.path).with_suffix('.pdb')
        off = layout.our_offsets(pdb, 'CLUAConsole')
        assert off['field_0'][0] == 0x0
        assert off['field_8'][0] == 0x8
        assert off['field_C'][0] == 0xC

    m.uc.mem_write(this + 0x0, struct.pack('<I', inp['id'] + 12))
    m.uc.mem_write(this + 0x8, struct.pack('<I', inp['f8']))
    m.uc.mem_write(this + 0xC, struct.pack('<I', inp['fc']))

    # the printing arm -- RECORDED both sides so the cnf sets compare it.
    m.add_stub({'name': 'cnf', 'kind': 'code', 'addr': addrs['cnf_' + side],
                'conv': 'thiscall', 'nargs': 0, 'pop': 0,
                'default': {'ret': 0}})
    return m
