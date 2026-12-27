"""0x613EF0 CScreenCreateChar::OnPlayButtonClick, in a made-up world (tools/emu/world.py).

7 sets: the 5 found by the search in that module plus two steered ones;
together they reach 77 of the 80 basic blocks of the original (79 counting
the case's build(), which the stock search's corpus pass bypasses).
- ff-hit: FindFirstFileA#0 returns a handle and plants chorus1.wav into the
  WIN32_FIND_DATAA the exe keeps at esp+0x12c, so the hit branch
  0x614187..0x614228 runs its real CString chain (MakeUpper, SpanExcluding
  ".", Left(GetLength()-2)) on the planted name.
- ff-hit-play: the same hit, and the loop ctor 0x7A8C90 plants m_pRes
  (receiver+8) via store_this, so the caller's inline GetRes read at
  0x6142fa takes the non-NULL branch and cSound.Play(FALSE) at 0x61434d
  runs.  This one needs the case's build(): the stock search's corpus pass
  bypasses build(), so its tally does not credit 0x614347/0x614352.
- The one block not reached is the GetDeny retry head 0x613f48: real
  CGameObjectArray::GetDeny (0x599C70) returns SHARED (mov al,4 at
  0x599e34) only when the requested entry's share bytes are nonzero, and
  the emu world plants that entries buffer unlabeled with all share bytes
  zero -- there is no fix path to one byte of it.  Pure share-contention
  state, reached only with a second reader of the same game object.
"""
import world

CASE = world.case(0x613EF0, 1366, 'CScreenCreateChar', 'CScreenCreateChar::OnPlayButtonClick')

# 0x7A8C90 CSound::CSound(CResRef, int, int, int, int, BOOL) -- the ctor the
# loop builds its probe sound with (0x6142e2); ours' map has the same
# signature (CResRef by value + five ints, thiscall, pop 28).
CASE['extra']['snd_orig'] = 0x7A8C90
CASE['extra']['snd_ours'] = ('map', '??0CSound@@QAE@VCResRef@@HHHHH@Z')

SETS = {
    'draw-0': {'seed': 10, 'set': {'GetShare#0.ret': 0}},
    'draw-1': {'seed': 2, 'set': {'GetShare#0.ret': 0}},
    'draw-2': {'seed': 0, 'set': {'GetShare#0.ret': 0}},
    'draw-3': {'seed': 15, 'set': {'GetShare#0.ret': 0}},
    'draw-4': {'seed': 19, 'set': {'GetShare#0.ret': 0}},
    # FindFirstFileA#0 returns a handle and fills the WIN32_FIND_DATAA the
    # exe keeps at esp+0x12c: a file (attr 0x20, not the directory bit
    # 0x10) called chorus1.wav.  The hit branch 0x614187..0x614228 then
    # runs its real CString chain (MakeUpper, SpanExcluding ".", Left of
    # GetLength()-2) on both sides over the same planted name.
    'ff-hit': {'seed': 10, 'set': {'GetShare#0.ret': 0,
                                   'FindFirstFileA#0': 0x13000400,
                                   'FindFirstFileA#0.attr': 0x20,
                                   'FindFirstFileA#0.data': 'chorus1.wav'}},
    # Same hit, plus the loop ctor plants m_pRes (receiver+8, never
    # dereferenced: Play and ~CSound are stubbed) so the inline GetRes read
    # at 0x6142fa (mov eax,[esp+0x68]; jne 0x614347) takes the non-NULL
    # branch and cSound.Play(FALSE) at 0x61434d runs.
    'ff-hit-play': {'seed': 10, 'set': {'GetShare#0.ret': 0,
                                        'FindFirstFileA#0': 0x13000400,
                                        'FindFirstFileA#0.attr': 0x20,
                                        'FindFirstFileA#0.data': 'chorus1.wav',
                                        'snd-res': 1}},
}


def build(side, inp, pe, addrs, ctx):
    m = world.build(CASE, side, inp, pe, addrs, ctx)
    if not (inp.get('set') or {}).get('snd-res'):
        return m
    # machine.py store_this: write (offset, nbytes, value) through ECX, the
    # ctor's `this`.  The stubbed ctor writes nothing, so the caller's
    # inlined GetRes read (m_pRes at this+0x8) always saw NULL and blocks
    # 0x614347/0x614352 were unreachable; the planted pointer drives the
    # identical control flow on both sides (c2darray store_this pattern).
    # 0x11070000 is outside the image, so no side can ever dereference it.
    m.add_stub({'name': 'CSound::CSound', 'kind': 'code',
                'addr': addrs['snd_' + side], 'conv': 'thiscall',
                'nargs': 7, 'pop': 28,
                'action': 'store_this',
                'stores': [(8, 4, 0x11070000)], 'ret': 0})
    return m
