"""CMarker::CMarker() -- exe 0x7668D0 (end 0x766920), ours
??0CMarker@@QAE@XZ (src/CMarker.cpp).

exe walk (annotate.py 0x7668D0): pure field-initializer constructor, no
base-ctor call, no vtable (CMarker has no virtuals; m_type is at +0).
Stores: dword [this+6]=0 (m_rgbColor), word [this+2]=0
(m_nRecticleCounter), byte [this+4]=0 / [this+5]=0 (m_nRecticleForceRender
/ m_nRecticleForceRenderTarget), byte [this]=1 (m_type = ELLIPSE as an
immediate), rep stosd x6 over [this+0xA..this+0x21] (the 0x18-byte
m_recticleDesc memset), byte [this+0x22]=0 (m_bTalking).  Returns this in
eax.

ours: identical field list (CMarker::CMarker, src/CMarker.cpp:55);
ELLIPSE is our own static (= 1, CMarker.cpp:13, exe comment 0x85C17B) --
the exe folded it to an immediate, ours may read the static, so the
ours-side static is planted 1 as input only.  Layout parity is pinned by
the static_asserts in src/CMarker.h (+0/+2/+4/+5/+6/+0xA/+0x22, size
0x24); no ours-side offset is written as a literal here.

fixture: this block 0x24 poisoned 0xCC before the call on both sides so
every byte of the object must be overwritten for the sets to compare.
No stubs: neither side calls anything (the ours-side memset compiles
inline; if a CRT call ever appears the run fails loudly rather than
comparing silently).  One set -- the ctor has no inputs.
"""

CASE = {
    'name': 'CMarker::CMarker',
    'short': 'ctor zeroes counters/color/talking, clears m_recticleDesc, '
             'm_type=ELLIPSE',
    'exe': 0x7668D0,
    'ours': ('map', '??0CMarker@@QAE@XZ'),
    'convention': 'thiscall',
    'this_class': 'CMarker',
    'this_size': 0x24,
    'members': (),
    'field_mapped': False,
    'vptr_norm': True,
    'returns': 'ptr',       # returns this
    'extra': {
        'ell_ours': ('map', '?ELLIPSE@CMarker@@2EB'),
    },
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO

    size = max(CASE['this_size'], ctx.get('our_end') or 0)
    this = blk_alloc(size)
    m = Machine(side, pe, addrs[side], 'thiscall', this, size, [])

    # poison the whole object so every initializer store is proven
    m.uc.mem_write(this, b'\xcc' * size)
    # ELLIPSE source byte (exe folds it to an immediate; ours reads the
    # static -- input only, not compared)
    if side == 'ours':
        m.uc.mem_write(addrs['ell_ours'], bytes([1]))

    return m


SETS = {
    'plain': {},
}
