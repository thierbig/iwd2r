"""0x558310 CSnowStorm::Render, in a made-up world (tools/emu/world.py).

5 sets: four found by the search in that module, null-fail hand-written;
they reach all 16 of the 16 basic blocks of the original (re-measured
2026-12-29 with --start case --seeds 5 --rounds 0: 'blocks 16/16 missed';
the row list's 15/16 was stale). Every decision is driven both ways:
je 0x5583d8 (m_pSnowFlakes) taken by null-fail (short-circuit, trace
shows no BKLock call) and not taken by the seed sets; jne 0x5583e6
(BKLock ret) not taken by draw-1 (stub drew 0, fail branch by
fallthrough) and taken by the rest; jb 0x558431 loop-back taken by
draw-2/draw-3 (>=2 iterations), not taken by draw-0 (exactly 1).
Both fail routes converge on jmp 0x5583f5 into the shared exit tail
0x55844d, where the exe calls CSingleLock::Unlock a SECOND time; its
guard (cmp [esi+8],0 at 0x7e6cfa) makes the second call a no-op, ours
unlocks once (m_locked guard) and the dtor skips -- one
CCriticalSection::Unlock per side in every trace. The ctor difference is
the same equivalence: exe builds CSingleLock(NULL lock) at 0x558358 then
Lock(INFINITE) at 0x5583d0, ours locks in the ctor. Not tested: jbe
0x5583fd taken at zero iterations (density 0 -- same target block and
the same n<density comparison as draw-0's taken-after-1); BKRender's
drawing itself is a stub on both sides (the sets compare its args).
"""
import world

CASE = world.case(0x558310, 347, 'CSnowStorm', 'CSnowStorm::Render', clean=True)

SETS = {
    'draw-0': {'seed': 1},
    'draw-1': {'seed': 13},
    'draw-2': {'seed': 8},
    'draw-3': {'seed': 0, 'set': {'this.m_nCurrentDensity': 256, 'BKUnlock#0.ret': 1}},
    'null-fail': {'seed': 13, 'set': {'this.m_pSnowFlakes': 0}},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
