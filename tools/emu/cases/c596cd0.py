"""0x596CD0 CInfCursor::~CInfCursor() -> void.

Destructor: a pure SEH member teardown, no reads of any member field and
no branch except the unwind frame -- content-independent.  exe decode
(annotate.py 0x596CD0-0x596DA9, this=esi, plain `ret`, no arg pop):
SEH frame (push -1; push handler 0x821591; fs:[0] swap; state byte
[esp+0x18]); `lea edi,[esi+0x396]` (m_vcToolTip) then destroys, in
order: CSound::~CSound 0x7A8E20 on ecx=edi+0x5F4 = this+0x98A @0x596d0d
(state 7); array-destructor helper 0x7E78DE @0x596d27 with pushes
(funclet 0x7FCC1A, n=2, size=4, ptr=edi+0x5EC = this+0x982 -- the
CString field_5EC[2] of the inlined ~CInfToolTip, each 4-byte COW
`char*` whose element dtor 0x7FCC1A frees [element] through exe IAT
[0x847140] unless it holds the static empty-StringData at
[[0x8C175C]]); CVidFont::~CVidFont 0x792D10 on edi+0xDA = this+0x470
@0x596d37 (state 5); CVidCell::~CVidCell 0x7AD0F0 on edi = this+0x396,
then this+0x2BC, this+0x1E2, this+0x108 (state 4..1); CResCell
dtor 0x77F450 on this+0x86, this+0x4 (state 0/-1); tail restores
fs:[0], ret.

The +0x396 member is CInfToolTip m_vcToolTip (src/CInfCursor.h:70), so
the exe's ~CInfCursor has ~CInfToolTip FULLY INLINED: its CVidCell
base (+0x396), CVidFont m_font (+0x470), CString field_5EC[2]
(+0x982), CSound field_5F4 (+0x98A) go in reverse declaration order
before the four real CVidCells and the two CResCells.  Ours' source
dtor body is EMPTY (src/CInfCursor.cpp:22) -- correct C++: implicit
member destruction.  The compiled ours dtor (objdump 0x6289E0-0x628A87,
map `??1CInfCursor@@QAE@XZ`, ebp frame + /GS cookie + SEH handler
0xC04980) performs the IDENTICAL teardown through ILT thunks in the
IDENTICAL order at the IDENTICAL offsets: 0x40de90->CSound 0x7D4B00 on
+0x98A @0x628a13; 0x416743->??_M ehvec-dtor 0xB9C07E on +0x982 with
its own funclet 0x420266(->0x900940) @0x628a28; 0x418c91->CVidFont
0x82A050 on +0x470 @0x628a33; 0x4035b7->CVidCell 0x81C600 on
+0x396/+0x2BC/+0x1E2/+0x108 @0x628a3e-5f; 0x41a1f9->CResCell 0x6ECFF0
on +0x86/+0x4 @0x628a6a-72.

Stubbed no-action, COMPARED (nargs=0 thiscall; the recorded normalized
`this` per fire is exactly what the verdict compares, so the case
gates ours to the same member sequence in the same order at the same
offsets): the four member dtors -- CSound (exe 0x7A8E20 / ours
0x7D4B00), CVidFont (0x792D10 / 0x82A050), CVidCell (0x7AD0F0 /
0x81C600), CResCell (0x77F450 / 0x6ECFF0).  Left un-stubbed they each
pull in un-plantable system state: exe CSound derefs the sound-mixer
singleton [0x9060EC] and calls CSoundMixer::TransferBuffer 0x7AB130,
exe CVidFont derefs [[0x8CF6D8]+0x2E8], exe CResCell calls
CResCell::ResRefChange 0x77F860 then CDimm::Dump 0x785C10 on the
CResourceManager at chitin+0x542, exe CVidCell walks guarded
operator_delete calls over surface pointers.  The array-teardown
helper (exe 0x7E78DE / ours ??_M 0xB9C07E) is inline_ok because its
4th argument is each side's OWN CString element-dtor funclet pointer
(exe 0x7FCC1A vs ours 0x420266->0x900940) -- pointer tokens can never
compare across images; it still fires visibly in the verbose lane on
both sides with the same ptr/size/n = (+0x982, 4, 2).  REAL both
sides: the whole top-level dtor body (SEH frames are proven-OK for
emu -- Task 124 ~CVidInf precedent; ours' /GS cookie check reads the
initialized .data cookie and passes).  Since the body reads no member
field, the sets only vary the planted fill: 0x99 junk, zeroed, and a
dirty tail with explicit scalar plants -- all three must produce the
same 8-fire compared sequence.  No field map: CInfCursor is pack(2)
with source-annotated offsets (src/CInfCursor.h).
"""

import struct

CASE = {
    'name': 'CInfCursor::~CInfCursor',
    'short': 'InfCursor dtor: compared 8-fire member teardown sequence',
    'exe': 0x596CD0,
    'ours': ('map', '??1CInfCursor@@QAE@XZ'),
    'convention': 'thiscall',
    'this_class': 'CInfCursor',
    'this_size': 0xA10,
    'members': (),
    'field_mapped': False,
    'returns': 'void',
    'extra': {
        # exe member-dtor literals (annotate.py 0x596CD0-0x596DA9) and
        # ours' map symbols (ILT targets 0x40de90/0x418c91/0x4035b7/
        # 0x41a1f9 resolved in the build map).
        'csound_orig': 0x7A8E20,
        'csound_ours': ('map', '??1CSound@@UAE@XZ'),
        'cvidfont_orig': 0x792D10,
        'cvidfont_ours': ('map', '??1CVidFont@@QAE@XZ'),
        'cvidcell_orig': 0x7AD0F0,
        'cvidcell_ours': ('map', '??1CVidCell@@QAE@XZ'),
        'crescell_orig': 0x77F450,
        'crescell_ours': ('map', '??1CResCell@@UAE@XZ'),
        'ehvecdtr_orig': 0x7E78DE,
        'ehvecdtr_ours': ('map', '??_M@YGXPAXIIP6EX0@Z@Z'),
    },
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_PTR, BLK_LO, Machine, blk_alloc

    p = lambda fmt, *v: struct.pack(fmt, *v)
    BLK_PTR[0] = BLK_LO
    size = max(CASE['this_size'], ctx.get('our_end') or 0)
    this = blk_alloc(size)
    m = Machine(side, pe, addrs[side], 'thiscall', this, size, [])

    # -- plants ------------------------------------------------------------
    # The dtor reads no member field; the fill mode is the only variable.
    m.uc.mem_write(this, bytes([inp['fill']]) * size)
    if inp['dirty']:
        # explicit tail plants: scalars + the CString slots + tooltip junk
        m.set_this(0x9EE, p('<I', 0x11223344))          # field_9EE
        m.set_this(0x9F6, p('<I', 3))                   # m_nCurrentCursor
        m.set_this(0x9FA, p('<I', 5))                   # m_nDirection
        m.set_this(0x9FE, p('<I', 1))                   # m_nState
        m.set_this(0xA02, p('<I', 0xBEEF0000))          # field_A02
        m.set_this(0xA06, p('<B', 1))                   # bAnimatingCustom
        m.set_this(0x982, p('<I', 0xDDDD0000))          # field_5EC[0] data
        m.set_this(0x986, p('<I', 0xEEEE0000))          # field_5EC[1] data

    # -- stubs -------------------------------------------------------------
    # COMPARED no-action member dtors: the recorded normalized `this`
    # sequence (+0x98A, +0x470, +0x396, +0x2BC, +0x1E2, +0x108, +0x86,
    # +0x4) is the verdict surface.
    for nm, key in (('CSound::~CSound', 'csound'),
                    ('CVidFont::~CVidFont', 'cvidfont'),
                    ('CVidCell::~CVidCell', 'cvidcell'),
                    ('CResCell::~CResCell', 'crescell')):
        m.add_stub({'name': nm, 'kind': 'code', 'addr': addrs[key + '_' + side],
                    'conv': 'thiscall', 'nargs': 0, 'pop': 0,
                    'default': {'ret': 0}})
    # Array-teardown helper: inline_ok -- arg4 is each side's own CString
    # element-dtor funclet pointer; args 1-3 still print (+0x982, 4, 2).
    m.add_stub({'name': 'eh vector destructor helper ??_M', 'kind': 'code',
                'addr': addrs['ehvecdtr_' + side], 'conv': 'stdcall',
                'nargs': 4, 'pop': 16, 'inline_ok': True,
                'default': {'ret': 0}})
    return m


def _s(**kw):
    base = dict(fill=0x99, dirty=0)
    base.update(kw)
    return base


SETS = {
    'default': _s(),
    'zeroed': _s(fill=0x00),
    'tail-dirty': _s(dirty=1),
}
