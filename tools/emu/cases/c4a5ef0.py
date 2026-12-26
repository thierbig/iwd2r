"""0x4A5EF0 CGameEffectSlipperyMind::OnRemove, in a made-up world (tools/emu/world.py).

The three flags the data files give, each with a made and a failed save.
"""
import world

CASE = world.case(0x4A5EF0, 769, 'CGameEffectSlipperyMind', 'CGameEffectSlipperyMind::OnRemove', clean=True)

SETS = {
    'flags-0-seed-0-save-1': {'seed': 0, 'set': {'this.m_dwFlags': 0, 'CGameEffectSlipperyMind->CheckSave#0.ret': 1}},
    'flags-0-seed-3-save-0': {'seed': 3, 'set': {'this.m_dwFlags': 0, 'CGameEffectSlipperyMind->CheckSave#0.ret': 0}},
    'flags-0-seed-3-save-1': {'seed': 3, 'set': {'this.m_dwFlags': 0, 'CGameEffectSlipperyMind->CheckSave#0.ret': 1}},
    'flags-0-seed-5-save-1': {'seed': 5, 'set': {'this.m_dwFlags': 0, 'CGameEffectSlipperyMind->CheckSave#0.ret': 1}},
    'flags-0-seed-12-save-1': {'seed': 12, 'set': {'this.m_dwFlags': 0, 'CGameEffectSlipperyMind->CheckSave#0.ret': 1}},
    'flags-1-seed-0-save-0': {'seed': 0, 'set': {'this.m_dwFlags': 1, 'CGameEffectSlipperyMind->CheckSave#0.ret': 0}},
    'flags-1-seed-0-save-1': {'seed': 0, 'set': {'this.m_dwFlags': 1, 'CGameEffectSlipperyMind->CheckSave#0.ret': 1}},
    'flags-1-seed-3-save-1': {'seed': 3, 'set': {'this.m_dwFlags': 1, 'CGameEffectSlipperyMind->CheckSave#0.ret': 1}},
    'flags-1-seed-5-save-0': {'seed': 5, 'set': {'this.m_dwFlags': 1, 'CGameEffectSlipperyMind->CheckSave#0.ret': 0}},
    'flags-1-seed-5-save-1': {'seed': 5, 'set': {'this.m_dwFlags': 1, 'CGameEffectSlipperyMind->CheckSave#0.ret': 1}},
    'flags-1-seed-12-save-0': {'seed': 12, 'set': {'this.m_dwFlags': 1, 'CGameEffectSlipperyMind->CheckSave#0.ret': 0}},
    'flags-1-seed-12-save-1': {'seed': 12, 'set': {'this.m_dwFlags': 1, 'CGameEffectSlipperyMind->CheckSave#0.ret': 1}},
    'flags-2-seed-0-save-0': {'seed': 0, 'set': {'this.m_dwFlags': 2, 'CGameEffectSlipperyMind->CheckSave#0.ret': 0}},
    'flags-2-seed-0-save-1': {'seed': 0, 'set': {'this.m_dwFlags': 2, 'CGameEffectSlipperyMind->CheckSave#0.ret': 1}},
    'flags-2-seed-3-save-1': {'seed': 3, 'set': {'this.m_dwFlags': 2, 'CGameEffectSlipperyMind->CheckSave#0.ret': 1}},
    'flags-2-seed-5-save-0': {'seed': 5, 'set': {'this.m_dwFlags': 2, 'CGameEffectSlipperyMind->CheckSave#0.ret': 0}},
    'flags-2-seed-5-save-1': {'seed': 5, 'set': {'this.m_dwFlags': 2, 'CGameEffectSlipperyMind->CheckSave#0.ret': 1}},
    'flags-2-seed-12-save-0': {'seed': 12, 'set': {'this.m_dwFlags': 2, 'CGameEffectSlipperyMind->CheckSave#0.ret': 0}},
    'flags-2-seed-12-save-1': {'seed': 12, 'set': {'this.m_dwFlags': 2, 'CGameEffectSlipperyMind->CheckSave#0.ret': 1}},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
