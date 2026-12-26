"""0x4D42B0 CUIManager::OnLButtonUp(CPoint) - differential emu case.

Exe shape (objdump 0x4D42B0-0x4D4305):
  push esi; esi = ecx
  ecx = [esi+0x14]                ; m_pFocusedControl
  test ecx, ecx ; je exit         ; no focus -> nothing
  cmp byte [esi+0x2C], 0 ; jne exit ; capture type must be MOUSELBUTTON (0)
  eax = [ecx+6]                   ; control->m_pPanel (unaligned dword at +6)
  edx = [eax+0x24]; ebx = [eax+0x28]  ; panel m_ptOrigin x/y
  pt.x at [esp+0xC], pt.y at [esp+0x10] (after push esi/push ebx)
  push pt.y-oy; push pt.x-ox; edi = ecx
  call [ecx vt+0x1C]              ; CUIControlBase::OnLButtonUp(thiscall, 8 bytes)
  re-read [esi+0x14]; cmp edi, ecx ; jne exit  ; focus changed -> done
  re-check capture type; test ecx, ecx ; je exit
  call [ecx vt+0xC]               ; inlined KillCapture: KillFocus + clear
  [esi+0x14] = 0
  pop esi; ret 8

Ours runs the same shape with an OUT-OF-LINE KillCapture (NOTE: Uninline)
- its KillFocus virtual lands on the same shared vstub, so the compared
call sequences match the exe's inlined form.

Fixture: the focused control gets a fake vtable on STUB_PAGE with
KillFocus (+0xC) and OnLButtonUp (+0x1C) slots; the OnLButtonUp vstub's
recorded args prove the pt - m_ptOrigin arithmetic; the focus-changed set
uses a stub flips entry to move m_pFocusedControl behind the call.
"""

import struct
from pathlib import Path

CASE = {
    'name': 'CUIManager::OnLButtonUp(CPoint)',
    'short': 'CUIManager::OnLButtonUp',
    'exe': 0x4D42B0,
    'ours': ('map', '?OnLButtonUp@CUIManager@@QAEXVCPoint@@@Z'),
    'convention': 'thiscall',
    'this_class': 'CUIManager',
    'this_size': 0xCA,
    'members': (),
    'field_mapped': False,
    'extra': {},
    'returns': 'void',
}

KILLV = 0x61000100  # CUIControlBase::KillFocus vstub (vtable slot +0xC)
ONV = 0x61000120    # CUIControlBase::OnLButtonUp vstub (vtable slot +0x1C)


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc

    BLK_PTR[0] = BLK_LO
    script = blk_alloc(CASE['this_size'])
    ctl = blk_alloc(0x20)
    panel = blk_alloc(0x40)
    vx = blk_alloc(4)
    vy = blk_alloc(4)
    m = Machine(side, pe, addrs[side], 'thiscall', script, CASE['this_size'],
                [('pt.x', vx, 4, 'val'), ('pt.y', vy, 4, 'val')])

    # 'val' arg blocks are zeroed by Machine.__init__ - fill after creation.
    m.uc.mem_write(vx, struct.pack('<i', inp.get('pt_x', 15)))
    m.uc.mem_write(vy, struct.pack('<i', inp.get('pt_y', 27)))

    if side == 'ours':
        from layout import our_offsets
        pdb = Path(pe.path).with_suffix('.pdb')
        off_pf = our_offsets(pdb, 'CUIManager')['m_pFocusedControl'][0]
        off_cap = our_offsets(pdb, 'CUIManager')['m_nCaptureType'][0]
        off_pp = our_offsets(pdb, 'CUIControlBase')['m_pPanel'][0]
        off_org = our_offsets(pdb, 'CUIPanel')['m_ptOrigin'][0]
    else:
        off_pf, off_cap = 0x14, 0x2C
        off_pp, off_org = 0x6, 0x24

    m.set_this(0, b'\xAA' * CASE['this_size'])
    cap = inp.get('cap', 0)  # MOUSELBUTTON
    m.uc.mem_write(script + off_cap, bytes([cap]))
    # Seed bytes are live state: plant an explicit 0 when the set wants no
    # focus, else the guard would deref the 0xAAAAAAAA seed.
    m.uc.mem_write(script + off_pf, struct.pack('<I', 0 if inp.get('no_focus') else ctl))
    m.this_init = bytes(m.uc.mem_read(m.this_addr, m.this_size))

    m.uc.mem_write(panel + off_org,
                   struct.pack('<ii', inp.get('ox', 10), inp.get('oy', 20)))
    vt = blk_alloc(0x40)
    m.uc.mem_write(ctl, struct.pack('<I', vt))
    m.uc.mem_write(ctl + off_pp, struct.pack('<I', panel))
    m.uc.mem_write(vt + 0x0C, struct.pack('<I', KILLV))
    m.uc.mem_write(vt + 0x1C, struct.pack('<I', ONV))

    onv = {'name': 'CUIControlBase::OnLButtonUp', 'kind': 'code', 'addr': ONV,
           'conv': 'thiscall', 'nargs': 2, 'pop': 8, 'default': {'ret': 0}}
    if inp.get('flip'):
        # Move m_pFocusedControl behind the virtual call (byte write at the
        # dword's low byte); never dereferenced - both sides exit on the
        # pPrevFocusedControl != m_pFocusedControl check.
        onv['flips'] = [{'nth': 1, 'addr': script + off_pf,
                         'val': (ctl & 0xFF) ^ 1}]
    stubs = [
        {'name': 'CUIControlBase::KillFocus', 'kind': 'code', 'addr': KILLV,
         'conv': 'thiscall', 'nargs': 0, 'pop': 0, 'arg_masks': [0],
         'default': {'ret': 0}},
        onv,
    ]
    for st in stubs:
        m.add_stub(st)
    return m


SETS = {
    'capture-ok': dict(cap=0),
    'wrong-capture': dict(cap=1),
    'no-focus': dict(no_focus=True),
    'focus-changed': dict(cap=0, flip=True),
}
