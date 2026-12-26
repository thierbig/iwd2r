"""c4281b0.py -- CBaldurEngine::PlayGUISound(const CResRef&) 0x4281B0.

exe (VC6, staticcdecl, ret 4, one stack arg = &CResRef):
  0x4281B0 SEH frame (scope 0x808318) + sub 0x64; 0x4281C8 eax=[esp+0x74]
  (&cResRef); 0x4281CC/CF ecx=[rr+4], edx=[rr+0]; pushes 0, 0x7fffffff
  (INT_MAX), 0, 0, 0, ecx, edx -> stack_args[0]=[rr+0], [1]=[rr+4]
  (CResRef is trivially copyable -> by-value two-dword push), then
  0x4281E4 call CSound::CSound 0x7A8C90 (this=lea ecx,[esp+0x1c]);
  0x4281F7 SetFireForget 0x7A8F60 (TRUE); 0x428204 SetChannel 0x7AA4B0
  (5, 0); 0x42820F Play 0x7A9B10 (FALSE); 0x428220 CSound::~CSound
  0x7A8E20; 0x428233 ret 4.

ours (CBaldurEngine.cpp:734, thiscall QAEXABVCResRef@@@Z): constructs
CSound(cResRef, 0, 0, 0, INT_MAX, FALSE), SetFireForget(TRUE),
SetChannel(5, 0), Play(FALSE) -- same five calls, same constants. The
exe side ignores ECX (static); thiscall CASE serves both (fake this).

Fixture: one arg ('resref', cell, 4, 'ref') pushes the cell ADDRESS;
the cell holds the 8 planted CResRef bytes. Five COMPARED thiscall
stubs (ctor / SetFireForget / SetChannel / Play / dtor) route through
ours' ILT thunks to the map bodies; sec @__security_check_cookie@4 is
ours-only inline_ok (exe is pre-GS VC6). SETS vary the planted CResRef
bytes (ok / alt / ff); all three sets must come out EQUAL.
"""

from pathlib import Path

CASE = {
    'name': 'CBaldurEngine::PlayGUISound',
    'short': 'PlayGUISound',
    'exe': 0x4281B0,
    'ours': ('map', '?PlayGUISound@CBaldurEngine@@QAEXABVCResRef@@@Z'),
    'convention': 'thiscall',
    'this_class': 'CBaldurEngine',
    'this_size': 0x2000,
    'members': (),
    'field_mapped': False,
    'returns': 'void',
    'extra': {
        'ctor': 0x7A8C90,   # exe CSound::CSound(CResRef, int, int, int, int, BOOL)
        'ctor_ours': ('map', '??0CSound@@QAE@VCResRef@@HHHHH@Z'),
        'sff': 0x7A8F60,    # exe CSound::SetFireForget
        'sff_ours': ('map', '?SetFireForget@CSound@@QAEHH@Z'),
        'sc': 0x7AA4B0,     # exe CSound::SetChannel
        'sc_ours': ('map', '?SetChannel@CSound@@QAEHHI@Z'),
        'play': 0x7A9B10,   # exe CSound::Play
        'play_ours': ('map', '?Play@CSound@@QAEHH@Z'),
        'dtor': 0x7A8E20,   # exe CSound::~CSound
        'dtor_ours': ('map', '??1CSound@@UAE@XZ'),
        'sec': 0x0,         # exe-only none (VC6 pre-GS)
        'sec_ours': ('map', '@__security_check_cookie@4'),
    },
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    a = lambda n: addrs[n if side == 'orig' else n + '_ours']
    pdb = Path(pe.path).with_suffix('.pdb')

    BLK_PTR[0] = BLK_LO
    size = max(CASE['this_size'], ctx.get('our_end') or 0)
    this = blk_alloc(size)
    rr = blk_alloc(16)
    m = Machine(side, pe, addrs['orig' if side == 'orig' else 'ours'],
                CASE['convention'], this, size,
                [('resref', rr, 4, 'ref')])
    m.uc.mem_write(rr, inp['rr'])

    # -- stubs -------------------------------------------------------------
    # CSound object lives on each side's stack (this -> STACK*); the two
    # CResRef halves flow through compared ctor stack_args[0]/[1].
    m.add_stub({'name': 'CSound::CSound', 'kind': 'code',
                'addr': a('ctor'), 'conv': 'thiscall', 'nargs': 7,
                'pop': 28, 'arg_masks': [0] + [None] * 7})
    m.add_stub({'name': 'CSound::SetFireForget', 'kind': 'code',
                'addr': a('sff'), 'conv': 'thiscall', 'nargs': 1,
                'pop': 4, 'arg_masks': [0, None], 'default': {'ret': 0}})
    m.add_stub({'name': 'CSound::SetChannel', 'kind': 'code',
                'addr': a('sc'), 'conv': 'thiscall', 'nargs': 2,
                'pop': 8, 'arg_masks': [0, None, None],
                'default': {'ret': 0}})
    m.add_stub({'name': 'CSound::Play', 'kind': 'code',
                'addr': a('play'), 'conv': 'thiscall', 'nargs': 1,
                'pop': 4, 'arg_masks': [0, None], 'default': {'ret': 0}})
    m.add_stub({'name': 'CSound::~CSound', 'kind': 'code',
                'addr': a('dtor'), 'conv': 'thiscall', 'nargs': 0,
                'pop': 0, 'arg_masks': [0]})
    m.add_stub({'name': '@__security_check_cookie@4', 'kind': 'code',
                'addr': a('sec'), 'conv': 'cdecl', 'nargs': 0,
                'pop': 0, 'arg_masks': [], 'inline_ok': True})
    return m


SETS = {
    'ok': dict(rr=b'GAM00001'),
    'alt': dict(rr=b'AMBOUT10'),
    'ff': dict(rr=b'\xff' * 8),
}
