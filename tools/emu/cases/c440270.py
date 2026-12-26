"""emu case 0x440270 CCacheStatus::~CCacheStatus (our CCacheStatus dtor).

Differences handled as compat seams (both documented, no exe behavior
fabricated):

1. Member dtors are stubbed no-op on BOTH sides (CVidMosaic 0x7b0b20 /
   CVidFont 0x792d10 / CVidCell 0x7ad0f0 vs ours' ??1CVidMosaic@@QAE@XZ
   family from the RelWithDebInfo map).  The eh vector destructor
   iterator runs REAL on both sides (exe 0x7e78de, ours' own helper
   behind ILT 0x416743) and loops over the 0xb4-element array at +0x20,
   calling the stubbed element dtor each time - the compared traffic is
   the 0xb4 element-dtor calls plus the iterator call itself, symmetric.

2. Critical-section teardown seam (Task-138c ruling, same as the
   0x4400D0 ctor case): the exe tears the crit down as
   DeleteCriticalSection(this+0x1bf6) via IAT [0x8472d0] at 0x4402a6
   followed by ~CSyncObject(this+0x1bee) 0x7e6c89, while ours INLINES
   the compat-shim CCriticalSection dtor: vtable re-store at +0x1bee
   (0x4976ad) then sized operator delete([this+0x1bf2], 0x30) via ILT
   0x404b33 (0x4976a5-bc) - ours frees its own shim heap block, the exe
   has none.  Both leaves are stubbed inline_ok no-action (DeleteCritical-
   Section IAT + ~CSyncObject on the exe side, ??3@YAXPAXI@Z on ours), so
   no poison pointer is ever dereferenced.  The ctor case (c4400d0.py)
   drives ours' own compiled NULL guard; here the dtor only READS the
   block pointer, so nothing needs the poison exclusion: +0x1bf2 is
   never written by either side.
"""

CASE = {
    'name': 'CCacheStatus::~CCacheStatus',
    'short': 'CCacheStatus dtor',
    'exe': 0x440270,
    'ours': ('map', '??1CCacheStatus@@QAE@XZ'),
    'convention': 'thiscall',
    'this_class': None,
    'this_size': 0x1C1E,
    'members': (),
    'field_mapped': False,
    'strings': [],
    'returns': 'void',
    'vptr_norm': True,
    'extra': {
        'mos_dtor_ours': ('map', '??1CVidMosaic@@QAE@XZ'),
        'font_dtor_ours': ('map', '??1CVidFont@@QAE@XZ'),
        'cell_dtor_ours': ('map', '??1CVidCell@@QAE@XZ'),
        'szdel_ours': ('map', '??3@YAXPAXI@Z'),
    },
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc

    BLK_PTR[0] = BLK_LO
    this = blk_alloc(0x1C1E)
    m = Machine(side, pe, addrs[side], 'thiscall', this, 0x1C1E, [])
    # member dtors: no-op both sides (see header waiver 1); the vector
    # destructor iterator runs REAL on both sides over the +0x20 array.
    if side == 'ours':
        for nm, key in (('CVidMosaic::dtor', 'mos_dtor_ours'),
                        ('CVidFont::dtor', 'font_dtor_ours'),
                        ('CVidCell::dtor', 'cell_dtor_ours')):
            m.add_stub({'name': nm, 'kind': 'code', 'addr': addrs[key],
                        'conv': 'thiscall', 'nargs': 0, 'pop': 0,
                        'arg_masks': [0], 'default': {'ret': 0},
                        'inline_ok': True})
        # ours' compat-shim CCriticalSection dtor is INLINED into this
        # dtor (vtable re-store 0x4976ad, sized delete of its own 0x30
        # block via ILT 0x404b33 at 0x4976a5-bc).  The exe has no such
        # block - it runs DeleteCriticalSection + ~CSyncObject instead.
        # No-action inline_ok keeps the block free one-sided (Task-138c
        # seam 2); the dtor only reads [this+0x1bf2], never writes it.
        m.add_stub({'name': 'sized_delete', 'kind': 'code',
                    'addr': addrs['szdel_ours'], 'conv': 'cdecl',
                    'nargs': 2, 'pop': 0, 'arg_masks': [None, None],
                    'default': {'ret': 0}, 'inline_ok': True})
    else:
        for nm, addr in (('CVidMosaic::dtor', 0x7B0B20),
                         ('CVidFont::dtor', 0x792D10),
                         ('CVidCell::dtor', 0x7AD0F0),
                         ('CSyncObject::dtor', 0x7E6C89)):
            m.add_stub({'name': nm, 'kind': 'code', 'addr': addr,
                        'conv': 'thiscall', 'nargs': 0, 'pop': 0,
                        'arg_masks': [0], 'default': {'ret': 0},
                        'inline_ok': True})
        # exe DeleteCriticalSection via IAT slot [0x8472d0] (0x4402a6)
        m.add_stub({'name': 'DeleteCriticalSection', 'kind': 'iat',
                    'addr': 0x8472D0, 'conv': 'stdcall', 'nargs': 1,
                    'pop': 4, 'default': {'ret': 0}, 'inline_ok': True})
    if inp.get('poison'):
        fill = bytes([inp['poison']]) * 0x1C1E
        m.uc.mem_write(this, fill)
    return m


SETS = {'clean': {}, 'dirty': {'poison': 0xAA}}
