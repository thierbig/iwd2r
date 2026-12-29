"""0x691D10 CScreenWorld::HandleAmbiance, in a made-up world (tools/emu/world.py).

6 sets: 5 found by the search in that module (23 of the 24 basic blocks
of the original) + 'retry', which reaches the last one.
0x691E0E is the GetShare do-while retry head (the call at 0x691E2F, the
SHARED test je 0x691E3C, the DENIED test je 0x691E44).  Every run enters
it by mid-TB fallthrough from the 0x691E08 store (m_lastAmbiance = id),
so it executes every time but only STARTS ITS OWN TB -- and thus counts
-- when a retry je is taken, i.e. when GetShare returns SHARED (4) or
DENIED (5).  GetShare is an ERROR_CODES callee: an unpinned call draws
its result 0 or 1 (both SUCCESS-family; CGameObjectArray::SUCCESS = 0,
SHARED = 4, DENIED = 5, src/CGameObjectArray.cpp:14/26/29), so the five
search sets exit the loop on the first call.  'retry' pins
GetShare#0.ret = 4 (SHARED) -- call #1 stays unpinned = 0 = SUCCESS --
which both sides' do-while loops take (two GetShare calls, then
ReleaseShare), and the block counts on both sides.
The rest of the body matches arm for arm: m_boredCount gate
[edi+0x122], world-timer m_active byte [pGame+0x1B7C], m_gameTime % 600
unsigned (div 0x258) OR m_ambianceForce [edi+0x10D6], rand() % 100 <= 15
SIGNED (idiv 0x64 / cmp edx,0xf / jle), force reset, m_pEngineWorld
boredom reset ([eax+0x126] m_bored then [eax+0x122] m_boredCount),
m_nCharacters WORD [pGame+0x3846] with SIGNED jl guard into the id slot
array [pGame+0x382E] (else INVALID_INDEX ds:0x851878), m_lastAmbiance
[edi+0x11C2] compare + 1-in-10 rand() % 10, GetShare(id,
THREAD_ASYNCH ds:0x851873, &sprite, INFINITE) on the array embedded at
pGame+0x372C, retry while rc == SHARED || rc == DENIED, ReleaseShare on
SUCCESS (the exe has no NOTE; ours marks it "left over from earlier
games", a deliberate difference kept, src/CScreenWorld.cpp:4397).
"""
import world

CASE = world.case(0x691D10, 356, 'CScreenWorld', 'CScreenWorld::HandleAmbiance')

SETS = {
    'draw-0': {'seed': 672},
    'draw-1': {'seed': 15},
    'draw-2': {'seed': 0, 'set': {'this.m_boredCount': 3}},
    'draw-3': {'seed': 3},
    'draw-4': {'seed': 5},
    'retry': {'seed': 672, 'set': {'GetShare#0.ret': 4}},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
