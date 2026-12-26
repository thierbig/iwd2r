"""0x4BDCD0 CGameEffectResistanceToMagic::ApplyEffect, in a made-up world (tools/emu/world.py).

Every branch: adding and setting, permanent or not, and both limits (0 and 50).
"""
import world

CASE = world.case(0x4BDCD0, 267, 'CGameEffectResistanceToMagic', 'CGameEffectResistanceToMagic::ApplyEffect', clean=True)

SETS = {
    'flags-0-duration-0-amount--60': {'seed': 1, 'set': {'this.m_dwFlags': 0, 'this.m_durationType': 0, 'this.m_effectAmount': -60}},
    'flags-0-duration-0-amount-0': {'seed': 1, 'set': {'this.m_dwFlags': 0, 'this.m_durationType': 0, 'this.m_effectAmount': 0}},
    'flags-0-duration-0-amount-5': {'seed': 1, 'set': {'this.m_dwFlags': 0, 'this.m_durationType': 0, 'this.m_effectAmount': 5}},
    'flags-0-duration-0-amount-45': {'seed': 1, 'set': {'this.m_dwFlags': 0, 'this.m_durationType': 0, 'this.m_effectAmount': 45}},
    'flags-0-duration-0-amount-100': {'seed': 1, 'set': {'this.m_dwFlags': 0, 'this.m_durationType': 0, 'this.m_effectAmount': 100}},
    'flags-0-duration-1-amount--60': {'seed': 1, 'set': {'this.m_dwFlags': 0, 'this.m_durationType': 1, 'this.m_effectAmount': -60}},
    'flags-0-duration-1-amount-0': {'seed': 1, 'set': {'this.m_dwFlags': 0, 'this.m_durationType': 1, 'this.m_effectAmount': 0}},
    'flags-0-duration-1-amount-5': {'seed': 1, 'set': {'this.m_dwFlags': 0, 'this.m_durationType': 1, 'this.m_effectAmount': 5}},
    'flags-0-duration-1-amount-45': {'seed': 1, 'set': {'this.m_dwFlags': 0, 'this.m_durationType': 1, 'this.m_effectAmount': 45}},
    'flags-0-duration-1-amount-100': {'seed': 1, 'set': {'this.m_dwFlags': 0, 'this.m_durationType': 1, 'this.m_effectAmount': 100}},
    'flags-1-duration-0-amount--60': {'seed': 1, 'set': {'this.m_dwFlags': 1, 'this.m_durationType': 0, 'this.m_effectAmount': -60}},
    'flags-1-duration-0-amount-0': {'seed': 1, 'set': {'this.m_dwFlags': 1, 'this.m_durationType': 0, 'this.m_effectAmount': 0}},
    'flags-1-duration-0-amount-5': {'seed': 1, 'set': {'this.m_dwFlags': 1, 'this.m_durationType': 0, 'this.m_effectAmount': 5}},
    'flags-1-duration-0-amount-45': {'seed': 1, 'set': {'this.m_dwFlags': 1, 'this.m_durationType': 0, 'this.m_effectAmount': 45}},
    'flags-1-duration-0-amount-100': {'seed': 1, 'set': {'this.m_dwFlags': 1, 'this.m_durationType': 0, 'this.m_effectAmount': 100}},
    'flags-1-duration-1-amount--60': {'seed': 1, 'set': {'this.m_dwFlags': 1, 'this.m_durationType': 1, 'this.m_effectAmount': -60}},
    'flags-1-duration-1-amount-0': {'seed': 1, 'set': {'this.m_dwFlags': 1, 'this.m_durationType': 1, 'this.m_effectAmount': 0}},
    'flags-1-duration-1-amount-5': {'seed': 1, 'set': {'this.m_dwFlags': 1, 'this.m_durationType': 1, 'this.m_effectAmount': 5}},
    'flags-1-duration-1-amount-45': {'seed': 1, 'set': {'this.m_dwFlags': 1, 'this.m_durationType': 1, 'this.m_effectAmount': 45}},
    'flags-1-duration-1-amount-100': {'seed': 1, 'set': {'this.m_dwFlags': 1, 'this.m_durationType': 1, 'this.m_effectAmount': 100}},
    'flags-2-duration-0-amount--60': {'seed': 1, 'set': {'this.m_dwFlags': 2, 'this.m_durationType': 0, 'this.m_effectAmount': -60}},
    'flags-2-duration-0-amount-0': {'seed': 1, 'set': {'this.m_dwFlags': 2, 'this.m_durationType': 0, 'this.m_effectAmount': 0}},
    'flags-2-duration-0-amount-5': {'seed': 1, 'set': {'this.m_dwFlags': 2, 'this.m_durationType': 0, 'this.m_effectAmount': 5}},
    'flags-2-duration-0-amount-45': {'seed': 1, 'set': {'this.m_dwFlags': 2, 'this.m_durationType': 0, 'this.m_effectAmount': 45}},
    'flags-2-duration-0-amount-100': {'seed': 1, 'set': {'this.m_dwFlags': 2, 'this.m_durationType': 0, 'this.m_effectAmount': 100}},
    'flags-2-duration-1-amount--60': {'seed': 1, 'set': {'this.m_dwFlags': 2, 'this.m_durationType': 1, 'this.m_effectAmount': -60}},
    'flags-2-duration-1-amount-0': {'seed': 1, 'set': {'this.m_dwFlags': 2, 'this.m_durationType': 1, 'this.m_effectAmount': 0}},
    'flags-2-duration-1-amount-5': {'seed': 1, 'set': {'this.m_dwFlags': 2, 'this.m_durationType': 1, 'this.m_effectAmount': 5}},
    'flags-2-duration-1-amount-45': {'seed': 1, 'set': {'this.m_dwFlags': 2, 'this.m_durationType': 1, 'this.m_effectAmount': 45}},
    'flags-2-duration-1-amount-100': {'seed': 1, 'set': {'this.m_dwFlags': 2, 'this.m_durationType': 1, 'this.m_effectAmount': 100}},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
