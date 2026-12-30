"""0x4BEDF0 CGameEffectSetLocalVariable::ApplyEffect, in a made-up world (tools/emu/world.py).

3 seed sets from the search cover the straight-line body (the var is a stack
temp, invisible to final_state -- which replays this/arg/heap only).  The
AddKey record carries the pointed-to CVariable's float dwords via CASE
dwords={'CVariableHash->AddKey': {0: [0x2C, 0x30]}} (param 0 = the CVariable&;
this is separate in answer(), unlike machine.py's arg_dwords where idx0=this).  'float-hi' pins m_effectAmount3=0x20000001
(> 2**24) so the float round trip in ours (static_cast<float>, CVTDQ2PS)
diverges from the exe's direct FILD int->double at 0x4beea8/0x4beeb6:
exe stack->00800000,41c00000 vs ours 00000000,41c00000.
"""
import world

CASE = world.case(0x4BEDF0, 450, 'CGameEffectSetLocalVariable', 'CGameEffectSetLocalVariable::ApplyEffect',
                  clean=True,
                  dwords={'CVariableHash->AddKey': {0: [0x2C, 0x30]}})

SETS = {
    'draw-0': {'seed': 0},
    'draw-1': {'seed': 1},
    'draw-2': {'seed': 2},
    # m_effectAmount3=0x20000001 exceeds float's 24-bit mantissa: exe keeps
    # the exact int (fild dword -> double), ours loses bit 0 via float.
    'float-hi': {'seed': 0, 'set': {'this.m_effectAmount3': 0x20000001}},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
