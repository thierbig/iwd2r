"""0x547900 CSearchBitmap::CSearchBitmap(void) -> this -- the ctor.

Vanilla (0x547900-0x547979): CVidBitmap ctor 0x7B2A40 on m_resSearch
(0x54791F), CSyncObject ctor 0x7E6C5E at this+0xC6 (0x547933: vptr
0x85FC44 into +0xC6, `and [eax+4],0` zeroes +0xC6+4 = m_pDynamicCost),
CCriticalSection vptr 0x848218 overwrites +0xC6 (0x547938),
InitializeCriticalSection on this+0xCE via IAT 0x8472D4 (0x547941F),
then five stores byte+0xF3 / dword+0xC2 / dword+0xBE / dword+0xBA /
byte+0xF2 = 0 and `mov eax,esi; ret`.
Ours (src/CSearchBitmap.cpp:77, compiled at map ??0CSearchBitmap@@QAE@XZ):
CVidBitmap ctor via thunk 0x408882, CCriticalSection vptr into +0xC6,
operator new(0x30) impl pointer into +0xCA with a NULL arm
(`test eax,eax; je` at ours 0x7CFA3B keeps +0xCA=0), dword+0xE6 /
dword+0xEA (m_GridSquareDimensions CSize default ctor), word+0xF2,
dword+0xC2 / +0xBE / +0xBA = 0, `mov eax,esi; ret`.

Compat divergence (disclosed): the exe keeps a live Win32
CRITICAL_SECTION inside the object at +0xCE..0xE1 behind the CCriticalSection
vptr; our compat CCriticalSection keeps {vptr, heap impl*} at +0xC6/+0xCA and
the 0x30-byte impl lives on the heap.  Both lock representations are kept out
of the comparison: the exe's CSyncObject ctor is watched inline_ok (real body
runs -- its +0xC6 vptr write is normalized by vptr_norm, its +0xCA zero
matches ours), the exe's InitializeCriticalSection IAT call is stubbed no-op
inline_ok (real OS lock state is not emulatable), and ours' operator new is
stubbed NULL one-sided (c4102b0 precedent) so the NULL arm runs and no heap
impl is planted; nothing leaks (nothing was allocated).  Ours additionally
zero-stores m_GridSquareDimensions (+0xE6/+0xEA) where the exe leaves cx/cy
uninitialized -- the deterministic UB-avoiding init we keep; the emu this
block starts zeroed, so both final states agree.  The paired CVidBitmap ctor
stub (ours resolves through its incremental-link thunk to the map symbol)
records identically on both sides.  thiscall, returns 'ptr'; vptr_norm.
"""

CASE = {
    'name': 'CSearchBitmap::CSearchBitmap',
    'short': 'SearchBitmap::ctor',
    'exe': 0x547900,
    'ours': ('map', '??0CSearchBitmap@@QAE@XZ'),
    'convention': 'thiscall',
    'this_class': 'CSearchBitmap',
    'this_size': 0xF4,
    'members': (),
    'field_mapped': False,
    'vptr_norm': True,
    'extra': {
        'vb_orig': 0x7B2A40,
        'vb_ours': ('map', '??0CVidBitmap@@QAE@XZ'),
        'csync_orig': 0x7E6C5E,
        'ics_orig': 0x8472D4,
        'opnew_ours': ('map', '??2@YAPAXI@Z'),
    },
    'returns': 'ptr',
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO
    this = blk_alloc(CASE['this_size'])
    m = Machine(side, pe, addrs[side], 'thiscall', this, CASE['this_size'], [])
    m.add_stub({'name': 'CVidBitmap::CVidBitmap', 'kind': 'code',
                'addr': addrs['vb_' + side], 'conv': 'thiscall',
                'nargs': 1, 'pop': 0, 'ret': 'ecx',
                'arg_masks': [0, 0]})  # raw[0]=ecx slot, raw[1]=[esp+4] prologue scratch both sides
    if side == 'orig':
        m.add_watch({'name': 'CSyncObject::CSyncObject',
                     'addr': addrs['csync_orig'], 'conv': 'thiscall',
                     'nargs': 2, 'inline_ok': True})
        m.add_stub({'name': 'InitializeCriticalSection', 'kind': 'iat',
                    'addr': addrs['ics_orig'], 'conv': 'stdcall',
                    'nargs': 1, 'pop': 4, 'inline_ok': True})
    else:
        m.add_stub({'name': 'operator new', 'kind': 'code',
                    'addr': addrs['opnew_ours'], 'conv': 'cdecl',
                    'nargs': 1, 'pop': 0, 'arg_masks': [0],
                    'default': {'ret': 0}, 'inline_ok': True})
    return m


SETS = {
    'ctor': {},
}
