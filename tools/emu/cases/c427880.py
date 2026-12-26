"""0x427880 CBaldurEngine::InvalidateCursorRect(const CRect&) -- copy the
caller's rect and forward it to the embedded UI manager's cursor-rect
update (docs/survey row: evidence kind new).

Exe listing (0x427880..0x4278a7): sub esp,0x16 makes a stack-local CRect
copy; user32!CopyRect(&local, &rect) through the IAT slot 0x8474D8
(import table: USER32.dll CopyRect, stdcall, pops 8 -- the same slot
c4765c0 stubs); then `lea ecx,[esi+0x30]; push &local; call 0x4D4620`
-- the manager is EMBEDDED at CBaldurEngine+0x30 (CBaldurEngine.h pins
it, static_assert at src/CBaldurEngine.h:214) and 0x4D4620 is
CUIManager::InvalidateCursorRect, already traced ZERO-stub by c4d4620
(pure member arithmetic, no callees).  Ours (src/CBaldurEngine.cpp:487)
does `CRect copy; copy.CopyRect(rect);
m_cUIManager.InvalidateCursorRect(copy);` -- compat ::CopyRect is an
inline (compat/win_types.h:356, `*dst = *src`), so ours emits NO
CopyRect call; the exe-only IAT stub does the 16-byte copy for the exe
and inline_ok drops the one-sided record (c4765c0 precedent).

this_size 0x100 covers the embedded manager (0x30 + 0xCA = 0xFA): the
callee's field_7A/8A/9A stores land inside the compared `this` region,
so the case compares the WHOLE forward path -- rect bytes that reach
the manager, the fold result -- with the manager run REAL on both
sides.  vptr_norm zaps the engine's +0 vptr (CWarp derivative;
unplanted here, nothing else in 0x04..0x30 is written).  Exe offsets
0x30/0x7A/0x8A/0x9A are listing/header literals; ours are ALL live from
the build PDB (layout.our_offsets, no ours-side hard-coding).

Sets reuse c4d4620's fold-arm matrix through the copy: signed-min arms,
signed-max arms, all-equal fold, all-negative pair.
"""

import struct
from pathlib import Path

import layout

# exe-side listing literals (frozen; evidence 427880.md)
EXE_MANAGER_OFF = 0x30     # CBaldurEngine::m_cUIManager (embedded)
EXE_FIELD_OLD = 0x7A       # CUIManager::field_7A (prev cursor rect)
EXE_FIELD_CUR = 0x8A       # CUIManager::field_8A (current cursor rect)
EXE_FIELD_FOLD = 0x9A      # CUIManager::field_9A (folded dirty rect)
EXE_COPYRECT_IAT = 0x8474D8  # USER32.dll CopyRect IAT slot

CASE = {
    'name': 'CBaldurEngine::InvalidateCursorRect',
    'short': 'BaldurEngine::InvalidateCursorRect',
    'exe': 0x427880,
    'ours': ('map', '?InvalidateCursorRect@CBaldurEngine@@UAEXABVCRect@@@Z'),
    'convention': 'thiscall',
    'this_class': 'CBaldurEngine',
    'this_size': 0x100,
    'members': (),
    'field_mapped': False,
    'vptr_norm': True,
    'returns': 'void',
    'extra': {'cr_iat': EXE_COPYRECT_IAT},
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO
    pdb = Path(pe.path).with_suffix('.pdb')

    this = blk_alloc(0x100)
    rect = blk_alloc(16)
    m = Machine(side, pe, addrs[side], 'thiscall', this, 0x100,
                [('rect', rect, 16, 'ref')])
    m.set_arg('rect', 0, struct.pack('<4i', *inp['rect']))

    if side == 'orig':
        mgr = EXE_MANAGER_OFF
        f_old, f_cur = EXE_FIELD_OLD, EXE_FIELD_CUR
    else:
        mgr = layout.our_offsets(pdb, 'CBaldurEngine')['m_cUIManager'][0]
        cman = layout.our_offsets(pdb, 'CUIManager')
        f_old = cman['field_7A'][0]
        f_cur = cman['field_8A'][0]
    m.uc.mem_write(this + mgr + f_old, struct.pack('<4i', *inp['old']))
    m.uc.mem_write(this + mgr + f_cur, struct.pack('<4i', *inp['cur']))

    if side == 'orig':
        # exe-only: user32!CopyRect(&local, &rect) via the IAT slot;
        # ours inlines the CRect copy (compat/win_types.h:356), so
        # inline_ok drops the one-sided record.  Both args are per-side
        # addresses (exe stack local / this-frame block) -> masked; the
        # 16-byte copy itself runs so the manager call sees the bytes.
        m.add_stub({
            'name': 'user32!CopyRect',
            'kind': 'iat', 'addr': addrs['cr_iat'],
            'conv': 'stdcall', 'nargs': 2, 'pop': 8,
            'arg_masks': [0, 0],
            'action': 'copy_n', 'n': 16,
            'inline_ok': True,
        })
    return m


SETS = {
    # min arms win on left/top (rect smaller), max arms win on right/bottom
    'min-from-rect-max-from-old':
        dict(old=(10, 10, 50, 50), cur=(3, 3, 40, 44), rect=(0, 0, 40, 60)),
    # max arms win on right/bottom (rect larger)
    'max-from-rect':
        dict(old=(0, 0, 10, 10), cur=(5, 5, 30, 30), rect=(5, 5, 80, 90)),
    # equal everywhere
    'equal':
        dict(old=(7, 8, 9, 10), cur=(1, 2, 3, 4), rect=(1, 2, 3, 4)),
    # all-negative pair: the callee compares SIGNED, not unsigned
    'negative':
        dict(old=(-100, -50, 0, 20), cur=(-20, -10, 5, 6),
             rect=(-30, -80, 10, -5)),
}
