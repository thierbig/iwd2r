"""0x6975E0 CUIControlButtonWorldContainerIcon::Render, in a made-up world (tools/emu/world.py).

6 sets. The original search's 4 reach 22 of the 28 basic blocks.
res-null makes vcIcon.GetRes() NULL (GetResObject#0/#1 ret 0): assert
0x2C93 (__LINE__ 11443, src/CScreenWorld.cpp:6900) fires at 0x6976CA, and
the res==NULL inlined SequenceSet branch reaches 0x6976B8.
vidmode-null plants chitin.pActiveEngine = 0: the exe inlines
GetCurrentVideoMode (0x597E00), so a 'GetCurrentVideoMode#0.ret' pin is a
silent no-op -- the member path reaches assert 0x2C94 (__LINE__ 11444)
at 0x6976E7.
Still missed: ternary arm 0x69764A (je on [eax]==0 picked when the
res-ref compare is equal -- needs operator!= to differ from the == arm
in-world) and the dead add esp,0x10 tails 0x6976E0/0x6976FC after the
noreturn UtilAssert.
"""
import world

CASE = world.case(0x6975E0, 505, 'CUIControlButtonWorldContainerIcon', 'CUIControlButtonWorldContainerIcon::Render')

SETS = {
    'draw-0': {'seed': 0, 'set': {
        'this.m_bActive': 1,
        'this.m_nRenderCount': 0,
        'arg0': 1,
        'this.m_resRef': b'ICON',
    }},
    'draw-1': {'seed': 1, 'set': {
        'this.m_bActive': 0,
        'this.m_nRenderCount': 0,
        'arg0': 1,
        'this.m_resRef': b'',
    }},
    'draw-2': {'seed': 3, 'set': {
        'this.m_bActive': 1,
        'this.m_nRenderCount': 2,
        'arg0': 0,
        'this.m_resRef': b'ICON',
    }},
    'draw-3': {'seed': 8, 'set': {
        'this.m_bActive': 0,
        'this.m_nRenderCount': 1,
        'arg0': 1,
        'this.m_resRef': b'ICON',
    }},
    'res-null': {'seed': 20, 'set': {
        'GetResObject#0.ret': 0,
        'GetResObject#1.ret': 0,
        'this.m_bActive': 1,
        'this.m_nRenderCount': 1,
        'arg0': 1,
        'this.m_resRef': b'ICON',
    }},
    'vidmode-null': {'seed': 21, 'set': {
        'this.m_bActive': 1,
        'this.m_nRenderCount': 1,
        'arg0': 1,
        'this.m_resRef': b'ICON',
        'chitin.pActiveEngine': 0,
    }},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
