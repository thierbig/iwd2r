"""0x634390 CUIControlButton::~CUIControlButton -- the complete
destructor (the deleting wrapper 0x634370 tails here: call 0x634390,
test the caller's flags bit 0, conditional operator delete, eax = this).

Evidence (docs/evidence/634390.md) + exe disasm: SEH frame (push -1 /
handler 0x82cc21 / fs:[0] chain, state var at [esp+0x10]); store the
CUIControlButton vtable 0x84C984 at +0; the explicit body -- if
*(this+0x13A) (m_pText) non-null, the VC6 array-delete sequence: read
the cookie at [ptr-4], array_destruct(ptr, 4, cookie, 0x7FCC1A)
(0x7E78DE, STDCALL -- callee pops the 16 arg bytes, disasm shows no
caller add esp), then operator delete(ptr-4) cdecl; then the compiler's
member teardown in reverse declaration order: CVidFont::~CVidFont
(0x792D10) on the m_cVidFont subobject this+0x13E, CVidCell::~CVidCell
(0x7AD0F0) on m_cVidCell this+0x52; then the INLINED CUIControlBase
base tail: store the base vtable 0x84C8A0 at +0 and CString::~CString
(0x7FCC1A) on the inherited m_sKey this+0x4E -- nothing after (bare
ret; the trailing scalar members are POD).

Ours is ??1CUIControlButton@@UAE@XZ (src/CUIControlButton.cpp:101:
`delete[] m_pText;` the only explicit statement, members torn down
implicitly, base dtor last).  Our CString is ALSO 4 bytes, so the
delete[] element stride matches the exe's exactly -- the array fixture
(cookie + elements) is seeded identically both sides.

Offsets: OUR COMPILED LAYOUT IS THE EXE LAYOUT for this class --
disassembly of our built ??1CUIControlButton@@UAE@XZ reads m_pText at
0x13a, tears down m_cVidFont at 0x13e and m_cVidCell at 0x52, and our
??1CUIControlBase@@UAE@XZ is literally `movl $vtable,(%ecx); add
$0x4e,%ecx; jmp ??1CString` -- m_sKey at 0x4E, the exe offset exactly.
(The PDB carries a second CUIControlButton type record at +2/+6 --
0x50/0x54/0x140/0x144 -- a stale duplicate our layout lookup wrongly
resolves, so this case does NOT trust ctx['off']: the seed uses the
hardcoded compiled constant 0x13A and 'members' is left empty -- the
c57ead0 shape -- so the comparison leans only on the this-region
byte compare, where the m_pText seed cell sits at the same offset on
both sides.)

Stub layout, ALL under the same names both sides: CVidFont::~CVidFont
(exe 0x792D10 / ours ??1CVidFont@@QAE@XZ -- non-virtual dtor in both,
QAE form verified in our map), CVidCell::~CVidCell (exe 0x7AD0F0 /
ours ??1CVidCell@@QAE@XZ, the c5783e0 verbatim pair) and
CString::~CString (exe 0x7FCC1A / ours ??1CString@@QAE@XZ, the c51e9b0
verbatim pair) all with arg_masks[0] (the c536fc0 precedent: interior
member subobjects at drifted offsets; the array-element calls share
the CString stub and pass identical block addresses, so the mask is
harmless there).  Operator delete: exe 0x7FC984 cdecl; ours hooks BOTH
MSVCRT forms ??_V@YAXPAXI@Z and ??_V@YAXPAX@Z (whichever the delete[]
machinery picks) under the same label, 'free' action (c4c0830
precedent: the stub name is a chosen label, exe unsized and ours
sized/unsized forms share it; blk_alloc'd fake block, a real CRT free
would crash the emulator) -- all NOT inline_ok, the free IS part of
the compared sequence for the live-array sets.

The array machinery runs REAL and unstubbed on each side, exactly like
ours' real base dtor in c51e9b0: the exe walks array_destruct 0x7E78DE
(no per-element writes; its dtor fn-pointer argument is the stubbed
0x7FCC1A, so each element's CString call is recorded by the hook);
ours' delete[] compiles (verified in our built binary) to a real
MSVCRT __ehvec_dtor through ILT 0x416991 with (ptr, 4, cookie,
??1CString-thunk) -- the same reverse-order element walk recording the
stubbed CString symbol -- followed by SIZED operator delete[] via ILT
0x41e2d1 with (cookie_ptr, 4 + count*4): all operator delete stubs are
recorded at nargs 1 (the c4c0830 verbatim approach -- only the pointer
is captured, the sized form's byte-count arg is C++14 deallocation
mechanics, not the observable), the exe's 0x7FC984 and ours' unsized ??_V@YAXPAX@Z are
the nargs-1 form.  Neither machinery issues writes of its own, so the
call logs align: n CString dtor calls (last element first on both
sides) + one operator delete.  Ours' CUIControlBase base dtor (empty
braces, src/CUIControlBase.cpp:58 -- m_sKey CString member teardown
only) runs real out-of-line wherever the compiler put it, mirroring
the exe's inlined tail: observable = one masked CString call + a
zapped vtable store on both sides; the unstubbed base-dtor CALL itself
is never recorded (only stubbed callees are).

vptr_norm (exe stores 0x84C984 then 0x84C8A0, ours our own pair).
Verdict shape: both sides have SEH frames (ours' EH handler is in our
map too) whose esp/fs-relative writes are outside the compared state,
and the only in-region write difference is the exe/ours vtable pair
(zapped symmetric), so the final this-region state is all zeros plus
the untouched seed on both sides -- EQUAL or EQUAL(state) with the
compared calls proving the aligned teardown order.  Ours offsets come
from ctx['off'] at run time.  Three sets: m_pText null (the `test
eax,eax; je` skip arm on the exe, the null-guard skip on ours), one
element, two elements (stride + reverse order proven).  Complete dtor:
no flags arg, returns 'void'.
"""

import struct

CASE = {
    'name': 'CUIControlButton::~CUIControlButton',
    'short': 'CUIControlButton::dtor',
    'exe': 0x634390,
    'ours': '??1CUIControlButton@@UAE@XZ',
    'convention': 'thiscall',
    'this_class': 'CUIControlButton',
    'this_size': 0x800,
    'members': (),
    'field_mapped': False,
    'vptr_norm': True,
    'extra': {'vidfont_orig': 0x792D10,
              'vidfont_ours': ('map', '??1CVidFont@@QAE@XZ'),
              'vidcell_orig': 0x7AD0F0,
              'vidcell_ours': ('map', '??1CVidCell@@QAE@XZ'),
              'cstr_orig': 0x7FCC1A,
              'cstr_ours': ('map', '??1CString@@QAE@XZ'),
              'opdel_orig': 0x7FC984,
              'opdel_ours': ['??_V@YAXPAXI@Z', '??_V@YAXPAX@Z']},
    'returns': 'void',
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO
    n = inp['elements']
    this = blk_alloc(CASE['this_size'])
    m = Machine(side, pe, addrs[side], 'thiscall', this, CASE['this_size'], [])
    if n:                                   # cookie + n CString elements
        block = blk_alloc(4 + n * 4)
        m.uc.mem_write(block, struct.pack('<I', n))   # VC6/MSVC cookie
        m.set_this(0x13A, struct.pack('<I', block + 4))   # m_pText, both sides
    m.add_stub({'name': 'CVidFont::~CVidFont', 'kind': 'code',
                'addr': addrs['vidfont_' + side], 'conv': 'thiscall',
                'nargs': 0, 'pop': 0, 'arg_masks': [0]})
    m.add_stub({'name': 'CVidCell::~CVidCell', 'kind': 'code',
                'addr': addrs['vidcell_' + side], 'conv': 'thiscall',
                'nargs': 0, 'pop': 0, 'arg_masks': [0]})
    m.add_stub({'name': 'CString::~CString', 'kind': 'code',
                'addr': addrs['cstr_' + side], 'conv': 'thiscall',
                'nargs': 0, 'pop': 0, 'arg_masks': [0]})
    dels = addrs['opdel_' + side]
    if not isinstance(dels, list):
        dels = [dels]
    for a in dels:          # exe 0x7FC984 / ours ??_V sized + unsized
        # nargs 1 on every form (c4c0830 verbatim): only the pointer is
        # captured, the sized form's byte-count arg is not the observable.
        m.add_stub({'name': 'operator delete', 'kind': 'code', 'addr': a,
                    'conv': 'cdecl', 'nargs': 1, 'pop': 0, 'action': 'free'})
    return m


SETS = {
    'set1-null-array': dict(elements=0),
    'set2-one-element': dict(elements=1),
    'set3-two-elements': dict(elements=2),
}
