"""0x4E43E0 CUIControlLabel::Render, in a made-up world (tools/emu/world.py).

11 sets, found by the search in that module; they reach 49 of the 49
basic blocks of the original.
draw-10 pins a NULL active engine (the exe inlines CChitin::GetCurrentVideoMode,
0x4e43ee..0x4e4417: pActiveEngine [chitin+0x3c4] == 0 stores a NULL pVidInf)
together with a label that fails the !m_bActive && !m_bInactiveRender gate,
so Render returns FALSE at 0x4e4427 before BKLock would dereference the NULL.
"""
import world

CASE = world.case(0x4E43E0, 784, 'CUIControlLabel', 'CUIControlLabel::Render', skip=('m_delete', 'CVidFont::GetStringLength'))

SETS = {
    'draw-0': {'seed': 28, 'set': {
        'this.m_nTextFlags': 16,
        'this.m_size.0': 60,
        'this.m_size.4': 20,
        'this.m_nTextLines': 2,
        'GetFontHeight#0.ret': 12,
        'GetStringLength#0.ret': 30,
        'GetStringLength#1.ret': 30,
        'GetStringLength#2.ret': 30,
        'GetStringLength#3.ret': 30,
    }},
    'draw-1': {'seed': 23, 'set': {
        'this.m_nTextFlags': 4,
        'this.m_size.0': 8,
        'this.m_size.4': 20,
        'this.m_nTextLines': 2,
        'GetFontHeight#0.ret': 13,
        'GetStringLength#0.ret': 30,
        'GetStringLength#1.ret': 30,
        'GetStringLength#2.ret': 30,
        'GetStringLength#3.ret': 30,
    }},
    'draw-2': {'seed': 1, 'set': {
        'this.m_nTextFlags': 36,
        'this.m_size.0': 60,
        'this.m_size.4': 40,
        'this.m_nTextLines': 2,
        'GetFontHeight#0.ret': 12,
        'GetStringLength#0.ret': 30,
        'GetStringLength#1.ret': 30,
        'GetStringLength#2.ret': 30,
        'GetStringLength#3.ret': 30,
    }},
    'draw-3': {'seed': 20, 'set': {
        'this.m_nTextFlags': 136,
        'this.m_size.0': 60,
        'this.m_size.4': 40,
        'this.m_nTextLines': 0,
        'GetFontHeight#0.ret': 13,
        'GetStringLength#0.ret': 30,
        'GetStringLength#1.ret': 30,
        'GetStringLength#2.ret': 30,
        'GetStringLength#3.ret': 30,
    }},
    'draw-4': {'seed': 0, 'set': {
        'this.m_nTextFlags': 72,
        'this.m_size.0': 60,
        'this.m_size.4': 20,
        'this.m_nTextLines': 1,
        'GetFontHeight#0.ret': 9,
        'GetStringLength#0.ret': 30,
        'GetStringLength#1.ret': 30,
        'GetStringLength#2.ret': 30,
        'GetStringLength#3.ret': 30,
    }},
    'draw-5': {'seed': 4, 'set': {
        'this.m_nTextFlags': 144,
        'this.m_size.0': 60,
        'this.m_size.4': 40,
        'this.m_nTextLines': 1,
        'GetFontHeight#0.ret': 12,
        'GetStringLength#0.ret': 30,
        'GetStringLength#1.ret': 30,
        'GetStringLength#2.ret': 30,
        'GetStringLength#3.ret': 30,
    }},
    'draw-6': {'seed': 5, 'set': {
        'this.m_nTextFlags': 72,
        'this.m_size.0': 60,
        'this.m_size.4': 20,
        'this.m_nTextLines': 2,
        'GetFontHeight#0.ret': 13,
        'GetStringLength#0.ret': 30,
        'GetStringLength#1.ret': 30,
        'GetStringLength#2.ret': 30,
        'GetStringLength#3.ret': 30,
    }},
    'draw-7': {'seed': 16, 'set': {
        'this.m_nTextFlags': 16,
        'this.m_size.0': 8,
        'this.m_size.4': 40,
        'this.m_nTextLines': 1,
        'GetFontHeight#0.ret': 12,
        'GetStringLength#0.ret': 30,
        'GetStringLength#1.ret': 30,
        'GetStringLength#2.ret': 30,
        'GetStringLength#3.ret': 30,
    }},
    'draw-8': {'seed': 3, 'set': {
        'this.m_nTextFlags': 72,
        'this.m_size.0': 60,
        'this.m_size.4': 20,
        'this.m_nTextLines': 2,
        'GetFontHeight#0.ret': 12,
        'GetStringLength#0.ret': 30,
        'GetStringLength#1.ret': 30,
        'GetStringLength#2.ret': 30,
        'GetStringLength#3.ret': 30,
    }},
    'draw-9': {'seed': 8, 'set': {
        'this.m_nTextFlags': 8,
        'this.m_size.0': 8,
        'this.m_size.4': 40,
        'this.m_nTextLines': 2,
        'GetFontHeight#0.ret': 12,
        'GetStringLength#0.ret': 30,
        'GetStringLength#1.ret': 30,
        'GetStringLength#2.ret': 30,
        'GetStringLength#3.ret': 30,
    }},
    'draw-10': {'seed': 3, 'set': {
        'chitin.pActiveEngine': 0,
        'this.m_bActive': 0,
        'this.m_bInactiveRender': 0,
    }},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
