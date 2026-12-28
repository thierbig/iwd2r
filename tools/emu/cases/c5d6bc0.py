"""0x5D6BC0 CScreenCharacter::EngineDeactivated, in a made-up world (tools/emu/world.py).

4 sets: the search's three draws plus 'focused'.  Counter says 13/15,
missed 0x5D6C50 0x5D6C57 -- but both DO execute in every set: the seed
holds a non-NULL m_pFocusedControl, so both sides call KillFocus (trace)
and store this+0x44=0 / field_1B8 (+0x1b8) = 0 ('changed').  Those two
blocks are only entered by FALLTHROUGH (after the virtual call returns
at 0x5d6c49 and after the 0x1b8 store), and the counter fires only at
TB starts.  'focused' pins a controlled fake control (vtable block with
KillFocus at slot +0xC) so the arm does not depend on seed bytes.
"""
import struct

import world

CASE = world.case(0x5D6BC0, 153, 'CScreenCharacter', 'CScreenCharacter::EngineDeactivated')

PINS = {
    'static CChitin::byte_8FB950': 1,
    'chitin.cNetwork.m_bConnectionEstablished': 1,
    'chitin.cNetwork.m_bIsHost': 1,
    'chitin.m_pEngineWorld.m_bPaused': 0,
}

SETS = {
    'draw-0': {'seed': 0, 'set': dict(PINS)},
    'draw-1': {'seed': 10, 'set': dict(PINS)},
    'draw-2': {'seed': 12, 'set': dict(PINS)},
    'focused': {'seed': 0, 'set': dict(PINS), 'focused': 1},
}


def build(side, inp, pe, addrs, ctx):
    m = world.build(CASE, side, inp, pe, addrs, ctx)
    if not inp.get('focused'):
        return m
    from machine import blk_alloc

    # Fake focused control: vtable block with KillFocus at slot +0xC (same
    # slot both sides, c4d44b0 rule); the pointer itself is never
    # dereferenced beyond the vtable read.
    ctl = blk_alloc(0x20)
    vt = blk_alloc(0x40)
    killv = blk_alloc(0x10)
    m.uc.mem_write(ctl, struct.pack('<I', vt))
    m.uc.mem_write(vt + 0x0C, struct.pack('<I', killv))

    if side == 'ours':
        from pathlib import Path

        from layout import our_offsets
        pdb = Path(pe.path).with_suffix('.pdb')
        off = (our_offsets(pdb, 'CBaldurEngine')['m_cUIManager'][0]
               + our_offsets(pdb, 'CUIManager')['m_pFocusedControl'][0])
    else:
        off = 0x30 + 0x14                    # m_cUIManager + m_pFocusedControl
    m.uc.mem_write(m.this_addr + off, struct.pack('<I', ctl))

    m.add_stub({'name': 'CUIControlBase::KillFocus', 'kind': 'code', 'addr': killv,
                'conv': 'thiscall', 'nargs': 0, 'pop': 0, 'arg_masks': [0],
                'default': {'ret': 0}})
    return m
