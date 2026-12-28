"""0x4E52B0 CUIControlScrollBar::Render, in a made-up world (tools/emu/world.py).

5 sets, found by the search in that module; they reach 61 of the 62
basic blocks of the original. 0x4E5315 and 0x4E563C were listed as
unreached by an older docstring but are reached by the current sets.
The one miss, 0x4E52EA, is GetCurrentVideoMode's pActiveEngine == NULL
arm (inlined: 0x4e52ca mov eax,[chitin+0x3c4]; 0x4e52db test eax,eax;
0x4e52df je 0x4e52ea -> [esp+0xc] = 0), which feeds CVidInf::BKLock
(0x79DD50) a NULL this at 0x4e53e4. Ours NULL-guards identically
(src/CChitin.cpp:2505, called at src/CUIControlScrollBar.cpp:370).
Pinning chitin.pActiveEngine to 0 provably runs the arm on both sides
(a --one trace showed BKLock receiver 0x0 on both sides with matching
records through BKUnlock and ret 1), but the block counter never
credits the block even in that clean run, and on most runs the orig
side dies at the BKLock call under this pin ("instruction budget
exhausted" -> the NULL no-contract verdict), so the pin cannot ship
as a stable case set and the honest count stays 61/62.

Without the fix (0x4E5376, 0x4E558C: the track's transparent pixels and its
bottom) the sets draw-0, draw-1, draw-3, draw-4 differ.
"""
import world

CASE = world.case(0x4E52B0, 1454, 'CUIControlScrollBar', 'CUIControlScrollBar::Render')

SETS = {
    'draw-0': {'seed': 1, 'set': {
        'this.m_bActive': 0,
        'arg0': 0,
        'BKLock#0.ret': 1,
        'this.field_140': 40,
        'this.m_size.0': 20,
        'this.m_size.4': 100,
        'this.m_pScrollUpButton.m_size.0': 18,
        'this.m_pScrollUpButton.m_size.4': 16,
        'this.m_pScrollDownButton.m_size.0': 18,
        'this.m_pScrollDownButton.m_size.4': 16,
        'GetFrameSize#0.out2.0': 16,
        'GetFrameSize#0.out2.4': 25,
        'GetFrameSize#1.out2.0': 16,
        'GetFrameSize#1.out2.4': 20,
        'this.m_ptOrigin.0': 10,
        'this.m_ptOrigin.4': 10,
        'this.m_rDirty.0': 0,
        'this.m_rDirty.4': 0,
        'this.m_rDirty.8': 600,
        'this.m_rDirty.12': 400,
        'this.m_pPanel.m_ptOrigin.0': 0,
        'this.m_pPanel.m_ptOrigin.4': 0,
    }},
    'draw-1': {'seed': 185, 'set': {
        'this.field_140': 40,
        'this.m_size.0': 20,
        'this.m_size.4': 100,
        'GetFrameSize#0.out2.4': 25,
        'this.m_rDirty.0': 0,
        'this.m_pPanel.m_ptOrigin.4': 0,
        'this.m_bActive': 1,
        'arg0': 1,
        'BKLock#0.ret': 1,
        'this.m_pScrollUpButton.m_size.0': 18,
        'this.m_pScrollUpButton.m_size.4': 16,
        'this.m_pScrollDownButton.m_size.0': 18,
        'this.m_pScrollDownButton.m_size.4': 16,
        'GetFrameSize#0.out2.0': 16,
        'GetFrameSize#1.out2.0': 16,
        'GetFrameSize#1.out2.4': 20,
        'this.m_ptOrigin.0': 10,
        'this.m_ptOrigin.4': 10,
        'this.m_rDirty.4': 0,
        'this.m_rDirty.8': 600,
        'this.m_rDirty.12': 400,
        'this.m_pPanel.m_ptOrigin.0': 0,
    }},
    'draw-2': {'seed': 9, 'set': {
        'this.m_bActive': 0,
        'arg0': 0,
        'BKLock#0.ret': 1,
        'this.field_140': 40,
        'this.m_size.0': 20,
        'this.m_size.4': 100,
        'this.m_pScrollUpButton.m_size.0': 18,
        'this.m_pScrollUpButton.m_size.4': 16,
        'this.m_pScrollDownButton.m_size.0': 18,
        'this.m_pScrollDownButton.m_size.4': 16,
        'GetFrameSize#0.out2.0': 16,
        'GetFrameSize#0.out2.4': 25,
        'GetFrameSize#1.out2.0': 16,
        'GetFrameSize#1.out2.4': 20,
        'this.m_ptOrigin.0': 10,
        'this.m_ptOrigin.4': 10,
        'this.m_rDirty.0': 0,
        'this.m_rDirty.4': 0,
        'this.m_rDirty.8': 600,
        'this.m_rDirty.12': 400,
        'this.m_pPanel.m_ptOrigin.0': 0,
        'this.m_pPanel.m_ptOrigin.4': 0,
    }},
    'draw-3': {'seed': 5, 'set': {
        'this.m_bActive': 1,
        'arg0': 1,
        'BKLock#0.ret': 1,
        'this.field_140': 70,
        'this.m_size.0': 20,
        'this.m_size.4': 100,
        'this.m_pScrollUpButton.m_size.0': 18,
        'this.m_pScrollUpButton.m_size.4': 16,
        'this.m_pScrollDownButton.m_size.0': 18,
        'this.m_pScrollDownButton.m_size.4': 16,
        'GetFrameSize#0.out2.0': 16,
        'GetFrameSize#0.out2.4': 25,
        'GetFrameSize#1.out2.0': 16,
        'GetFrameSize#1.out2.4': 20,
        'this.m_ptOrigin.0': 10,
        'this.m_ptOrigin.4': 10,
        'this.m_rDirty.0': 0,
        'this.m_rDirty.4': 0,
        'this.m_rDirty.8': 600,
        'this.m_rDirty.12': 400,
        'this.m_pPanel.m_ptOrigin.0': 0,
        'this.m_pPanel.m_ptOrigin.4': 0,
    }},
    'draw-4': {'seed': 22, 'set': {
        'this.m_bActive': 0,
        'arg0': 1,
        'BKLock#0.ret': 1,
        'this.field_140': 70,
        'this.m_size.0': 20,
        'this.m_size.4': 100,
        'this.m_pScrollUpButton.m_size.0': 18,
        'this.m_pScrollUpButton.m_size.4': 16,
        'this.m_pScrollDownButton.m_size.0': 18,
        'this.m_pScrollDownButton.m_size.4': 16,
        'GetFrameSize#0.out2.0': 16,
        'GetFrameSize#0.out2.4': 25,
        'GetFrameSize#1.out2.0': 16,
        'GetFrameSize#1.out2.4': 20,
        'this.m_ptOrigin.0': 10,
        'this.m_ptOrigin.4': 10,
        'this.m_rDirty.0': 0,
        'this.m_rDirty.4': 0,
        'this.m_rDirty.8': 600,
        'this.m_rDirty.12': 400,
        'this.m_pPanel.m_ptOrigin.0': 0,
        'this.m_pPanel.m_ptOrigin.4': 0,
    }},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
