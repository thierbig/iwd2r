"""0x40FEB0 CAIScriptFile::~CAIScriptFile, in a made-up world (tools/emu/world.py).

3 sets, found by the search in that module; they reach 19 of the 23
basic blocks of the original.
"""
import world

CASE = world.case(0x40FEB0, 231, 'CAIScriptFile', 'CAIScriptFile::~CAIScriptFile')

SETS = {
    'draw-0': {'seed': 0, 'set': {'this.m_file.0x4': -1, 'this.m_file.0x8': 0, 'this.m_file.0xc': 15732860}},
    'draw-1': {'seed': 1, 'set': {'this.m_file.0x4': -1, 'this.m_file.0x8': 0, 'this.m_file.0xc': 15732860}},
    'draw-2': {'seed': 2, 'set': {'this.m_file.0x4': -1, 'this.m_file.0x8': 0, 'this.m_file.0xc': 15732860}},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
