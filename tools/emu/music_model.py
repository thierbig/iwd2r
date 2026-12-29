"""Shared parts of the src/music cases: a call script, C runtime stubs and
synthetic ACM streams.

The music code keeps its state in file statics, and most of its functions only
mean something after another one has set that state up (a decoder is created,
then read, then closed).  `script()` plants a few bytes of machine code that
make several cdecl calls in a row in ONE run of each image, so every function
works on the state its own side left behind.  Results are compared call by call.

`malloc` hands out memory filled with 0xCD, as a debug heap does: a field that
one side forgets to set, and the other does not, then differs.

No game data here: `acm()` writes its own streams, token by token.
"""
import random
import struct

SCRIPT = 0x12000000 + 0xC000          # above machine.py's block arena
RESULTS = SCRIPT + 0x1000
READ_FN = 0x61000000 + 0x900          # stub page, above the import redirects

CRT = {
    'malloc': (0x7E9772, 1), 'free': (0x7E9689, 1),
}


def extra(*names):
    """CASE['extra'] for the named C runtime functions, plus ours' memset and
    memcpy (inline in the exe)."""
    out = {'memset_ours': ('import', 'memset'), 'memcpy_ours': ('import', 'memcpy')}
    for n in names:
        out[n + '_orig'] = CRT[n][0]
        out[n + '_ours'] = ('import', n)
    return out


def res(k):
    """The result of call k of the script, as an argument of a later one."""
    return ('mem', RESULTS + 4 * k)


def script(m, calls):
    """Plant `calls` = [(function, [args])] and return its entry point.

    A function is an address or ('at', cell) for a call through a pointer; an
    argument is a number or res(k)."""
    code = b''
    for k, (fn, args) in enumerate(calls):
        for a in reversed(args):
            code += (b'\xff\x35' + struct.pack('<I', a[1]) if isinstance(a, tuple)
                     else b'\x68' + struct.pack('<I', a & 0xFFFFFFFF))
        if isinstance(fn, tuple):
            code += b'\xff\x15' + struct.pack('<I', fn[1])
        else:
            code += b'\xb8' + struct.pack('<I', fn) + b'\xff\xd0'
        code += b'\x83\xc4' + bytes([4 * len(args)])
        code += b'\xa3' + struct.pack('<I', RESULTS + 4 * k)
    code += b'\xc3'
    assert len(code) < RESULTS - SCRIPT
    m.uc.mem_write(SCRIPT, code)
    m.entry = SCRIPT

    def results():
        raw = m.uc.mem_read(RESULTS, 4 * len(calls))
        return ['results', [m._norm(v) for v in struct.unpack('<%dI' % len(calls), bytes(raw))]]
    m.at_end.append(results)


def must_enter(m, name, addr):
    """The original really runs `addr` in this set: a case about a function
    that is only reached through its callers would otherwise pass unmeasured."""
    if m.side != 'orig':
        return
    m.add_watch({'name': name, 'addr': addr, 'conv': 'cdecl', 'nargs': 0, 'inline_ok': True})

    def check():
        assert any(c[0] == name for c in m.calls), f'{name} never ran'
        return ['entered', [name]]
    m.at_end.append(check)
    # the other side records the same line, so that the streams stay equal


def entered(m, name):
    if m.side == 'ours':
        m.at_end.append(lambda: ['entered', [name]])


def put(m, addr, data):
    """A stub's write, seen by the comparison like the code's own."""
    if data:
        m.uc.mem_write(addr, data)
        whole = len(data) & ~3
        m._rec_write_bytes(addr, data[:whole])
        for i in range(whole, len(data)):
            m._rec_write(addr + i, 1, data[i])


def stub(m, addrs, name, nargs, action, rec=True):
    key = f'{name}_{m.side}'
    if addrs.get(key) is None:
        return
    m.add_stub({'name': name, 'kind': 'iat' if m.side == 'ours' else 'code',
                'addr': addrs[key], 'conv': 'cdecl', 'nargs': nargs, 'pop': 0,
                'action': action})


def crt(m, addrs, fail_malloc=None):
    """malloc, free, memset and memcpy.  fail_malloc: which malloc returns NULL
    (0 = the first)."""
    count = [0]

    def malloc(mm, raw):
        k, count[0] = count[0], count[0] + 1
        if k == fail_malloc:
            return 0, [str(raw[0]), 'NULL']
        p = mm._bump(raw[0])
        put(mm, p, b'\xCD' * raw[0])
        return p, [str(raw[0])]

    stub(m, addrs, 'malloc', 1, malloc)
    stub(m, addrs, 'free', 1, lambda mm, raw: (0, [mm._norm(raw[0])]))
    block_moves(m, addrs)


def block_moves(m, addrs):
    """memset and memcpy, which only ours calls."""
    def memset(mm, raw):
        put(mm, raw[0], bytes([raw[1] & 0xFF]) * raw[2])
        return raw[0], None

    def memcpy(mm, raw):
        put(mm, raw[0], bytes(mm.uc.mem_read(raw[1], raw[2])))
        return raw[0], None
    stub(m, addrs, 'memset', 3, memset)
    stub(m, addrs, 'memcpy', 3, memcpy)


def reader(m, data, chunk=None):
    """int read(void* data, void* buf, int size) over `data`, at most `chunk`
    bytes a call; 0 at the end."""
    pos = [0]

    def read(mm, raw):
        n = min(raw[2], chunk or raw[2])
        part = data[pos[0]:pos[0] + n]
        pos[0] += len(part)
        put(mm, raw[1], part)
        return len(part), [str(raw[0]), str(raw[2]), str(len(part))]
    m.add_stub({'name': 'read', 'kind': 'code', 'addr': READ_FN, 'conv': 'cdecl',
                'nargs': 3, 'pop': 0, 'action': read})


# ---------------------------------------------------------------- ACM streams
# format: [(fixed low bits, how many, random bits after them, rows covered)]
TOKENS = {
    0: [], 17: [(0, 1, 0, 2), (1, 2, 0, 1), (3, 2, 1, 1)],
    18: [(0, 1, 0, 1), (1, 1, 1, 1)], 19: [(0, 0, 5, 3)],
    20: [(0, 1, 0, 2), (1, 2, 0, 1), (3, 2, 2, 1)],
    21: [(0, 1, 0, 1), (1, 1, 2, 1)], 22: [(0, 0, 7, 3)],
    23: [(0, 1, 0, 2), (1, 2, 0, 1), (3, 3, 1, 1), (7, 3, 2, 1)],
    24: [(0, 1, 0, 1), (1, 2, 1, 1), (3, 2, 2, 1)],
    26: [(0, 1, 0, 2), (1, 2, 0, 1), (3, 2, 3, 1)],
    27: [(0, 1, 0, 1), (1, 1, 3, 1)], 29: [(0, 0, 7, 2)],
}
TOKENS.update({n: [(0, 0, n, 1)] for n in range(3, 17)})
FORMATS = sorted(TOKENS)


class Bits:
    def __init__(self):
        self.value, self.n = 0, 0

    def put(self, value, n):
        self.value |= (value & ((1 << n) - 1)) << self.n
        self.n += n

    def bytes(self):
        return self.value.to_bytes((self.n + 7) // 8, 'little')


def acm(levels, rows, blocks, samples=None, channels=2, rate=22050, seed=1,
        formats=None, magic=0x032897, version=1):
    """An ACM stream of `blocks` valid blocks.  formats: the band formats to use,
    in column order (repeated), or None for random ones."""
    rnd = random.Random(seed)
    b = Bits()
    b.put(magic, 24)
    b.put(version, 8)
    b.put(samples if samples is not None else (rows << levels) * blocks, 32)
    b.put(channels, 16)
    b.put(rate, 16)
    b.put(levels, 4)
    b.put(rows, 12)
    k = 0
    for _ in range(blocks):
        b.put(rnd.randrange(3, 16), 4)
        b.put(rnd.randrange(1, 0x10000), 16)
        for _col in range(1 << levels):
            f = formats[k % len(formats)] if formats else rnd.choice(FORMATS)
            k += 1
            b.put(f, 5)
            left = rows
            while f and left > 0:
                fixed, nf, nr, covers = rnd.choice(TOKENS[f])
                b.put(fixed | rnd.getrandbits(nr) << nf if nr else fixed, nf + nr)
                left -= covers
    return b.bytes()


# --------------------------------------------------------------- decoder cases
DECODER = {'create': 0x7C8350, 'read': 0x7C7BC0, 'close': 0x7C82E0}


def decoder_case(name, exe, entered_as=None):
    """CASE for a function of adecode.cpp, driven by Create, Read and Close."""
    return {
        'name': 'c%06x' % exe, 'short': name, 'exe': exe,
        'ours': 'Create_AudioDecoder', 'convention': 'cdecl',
        'this_class': None, 'this_size': 0, 'members': (), 'field_mapped': False,
        'extra': {**extra('malloc', 'free'),
                  'create_orig': DECODER['create'], 'create_ours': 'Create_AudioDecoder',
                  'read_orig': DECODER['read'], 'read_ours': 'AudioDecoder_Read',
                  'close_orig': DECODER['close'], 'close_ours': 'AudioDecoder_Close'},
        'returns': 'void',
    }


def band_table(side, pe, ctx):
    """ReadBand_tbl: 0x8BDD00, a static of adecode.cpp in ours."""
    if side == 'orig':
        return 0x8BDD00
    import layout
    return layout.our_data_symbols(ctx['pdb'], pe, 'ReadBand_tbl', 'adecode')


def build_decoder(case):
    """build() for decoder_case.  A set: stream (bytes), reads ([sizes]),
    chunk, fail_malloc, close (default True), again (create a second decoder
    after closing), band (call ReadBand_tbl[band] on column 0 after the reads)."""
    def build(side, inp, pe, addrs, ctx):
        from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
        BLK_PTR[0] = BLK_LO
        info = blk_alloc(12)
        out = blk_alloc(0x7000)
        m = Machine(side, pe, addrs[side], 'cdecl', 0, 0,
                    [('info', info, 12, 'ref'), ('out', out, 0x7000, 'ref')])
        crt(m, addrs, inp.get('fail_malloc'))
        reader(m, inp['stream'], inp.get('chunk'))
        create = (addrs['create_' + side], [READ_FN, 7, info, info + 4, info + 8])
        calls, at = [create], out
        for n in inp.get('reads', ()):
            calls.append((addrs['read_' + side], [res(0), at, n]))
            at += (n + 15) & ~15
        assert at <= out + 0x7000
        if 'band' in inp:
            tbl = band_table(side, pe, ctx)
            calls.append((('at', tbl + 4 * inp['band']), [res(0), inp.get('col', 0), inp['band']]))
        if inp.get('close', True):
            calls.append((addrs['close_' + side], [res(0)]))
        if inp.get('again'):
            calls.append((create[0], create[1]))
            calls.append((addrs['read_' + side], [res(len(calls) - 1), at, 64]))
        script(m, calls)
        if inp.get('close', True) or inp.get('again'):
            # Close returns nothing: its EAX is left over
            k = 1 + len(inp.get('reads', ())) + ('band' in inp)
            base = m.at_end.pop()

            def results():
                name, vals = base()
                vals[k] = '-'
                return [name, vals]
            m.at_end.append(results)
        if not inp.get('skip_enter'):
            must_enter(m, case['short'], case['exe'])
            entered(m, case['short'])
        return m
    return build


# Streams that together use every band format, every transform arm (row counts
# 1 to 9: halves of 1, 2, 4 and odd) and every way a read can end.
CHAIN = {
    'all-formats': dict(stream=acm(5, 8, 2, seed=3, formats=FORMATS), reads=[1024]),
    'levels0': dict(stream=acm(0, 40, 4, seed=4), reads=[320]),
    'levels1-odd-rows': dict(stream=acm(1, 6, 6, seed=5), reads=[144]),
    'levels3': dict(stream=acm(3, 16, 4, seed=6), reads=[100, 412, 512]),
    'levels7-rows2': dict(stream=acm(7, 2, 3, seed=7), reads=[1536]),
    'levels6-shipped-shape': dict(stream=acm(6, 36, 1, seed=8), reads=[4608]),
}


def band_sets(formats):
    """ReadBand_* sets: 23 rows and 24 rows (a token may cover two or three
    rows, so the end falls inside one or not), first and last column."""
    out = {}
    for f in formats:
        for rows, col in ((23, 0), (24, 3), (1, 1)):
            first = acm(2, rows, 1, seed=f, formats=[0])
            noise = random.Random(f * 100 + rows).randbytes(rows * 2 + 8)
            out[f'format{f}-rows{rows}-col{col}'] = dict(
                stream=first + noise, reads=[2], band=f, col=col, close=False)
    return out


# ------------------------------------------------- music.cpp and sound.cpp
# static: (exe address, size).  Ours is found by name in the build's PDB.
MUSIC = {
    'currentSection': (0xA0E1C4, 4), 'musicInited': (0xA0E1C8, 4), 'enabled': (0xA0E1D4, 4),
    'currentSong': (0xA0E1D8, 4), 'fadePosition': (0xA0E1DC, 4), 'numSongs': (0xA0E1E0, 4),
    'songSound': (0xA0E1E4, 4), 'jumpList': (0xA0E1E8, 4), 'currentSectionFile': (0xA0E3F4, 4),
    'fadeSection': (0xA0E3FC, 4), 'gSecondSectionSize': (0xA0E400, 4), 'outputFunc': (0xA0E404, 4),
    'fadeSong': (0x8BE274, 4), 'nextSong': (0x8BE278, 4), 'nextSection': (0x8BE27C, 4),
    'nextPosition': (0x8BE280, 4), 'currentMusicVolume': (0x8BE284, 2),
    'defaultMusicPath': (0xA0E1F0, 256), 'defaultMusicExtension': (0x8BE28C, 16),
}
MUSIC_NAMES = {'currentSectionName': 0xA0E1EC, 'currentSongName': 0xA0E3F8}
SOUND = {
    'soundMgrList': (0xA0E18C, 4), 'dataSize': (0xA0E190, 4), 'driverInit': (0xA0E194, 4),
    'sampleRate': (0xA0E19C, 4), 'soundErrorno': (0xA0E1A0, 4), 'deviceInit': (0xA0E1A4, 4),
    'numBuffers': (0xA0E1A8, 4), 'numSounds': (0xA0E1AC, 4), 'masterVol': (0xA0E1B0, 4),
    'unowned': (0xA0E1BC, 4), 'fadeEventHandle': (0x8BDE30, 4),
    'defaultStream': (0x8BDE48, 32),
}
FADE = {'fadeHead': (0xA0E1B4, '?fadeHead@@3PAUFadeSound@@A'),
        'fadeFreeList': (0xA0E1B8, '?fadeFreeList@@3PAUFadeSound@@A')}


def image(table, module):
    return [{'name': n, 'orig': a, 'ours': ('sym', n, module), 'size': s}
            for n, (a, s) in table.items()]


def statics(side, pe, ctx, table, module):
    """{name: address} of the statics of one side."""
    if side == 'orig':
        return {n: (a[0] if isinstance(a, tuple) else a) for n, a in table.items()}
    import layout
    return layout.our_data_symbols(ctx['pdb'], pe, list(table), module)


# callee: (exe address, our symbol, arguments).  Models or plain recorders.
CALLEES = {
    'audioOpen': (0x7D9870, '?audioOpen@@YAHPADH@Z', 2),
    'audioRead': (0x7D9C10, '?audioRead@@YAIHPAXI@Z', 3),
    'audioSeek': (0x7D9CF0, '?audioSeek@@YAHHJH@Z', 3),
    'audioCloseFile': (0x7D9B80, '?audioCloseFile@@YAHH@Z', 1),
    'musicDebug': (0x7D61F0, '?musicDebug@@YAXPBDZZ', 1),
    'soundVolume': (0x7D33C0, '?soundVolume@@YAHPAUtag_sound@@H@Z', 2),
    'soundFadePause': (0x7D41F0, '?soundFadePause@@YAHPAUtag_sound@@HH@Z', 3),
    'soundFadeContinue': (0x7D3F70, '?soundFadeContinue@@YAHPAUtag_sound@@HH@Z', 3),
    'soundDelete': (0x7D2620, '?soundDelete@@YAHPAUtag_sound@@@Z', 1),
    'soundAllocate': (0x7D1BF0, '?soundAllocate@@YAPAUtag_sound@@HH@Z', 2),
    'soundSetChannel': (0x7D3580, '?soundSetChannel@@YAHPAUtag_sound@@H@Z', 2),
    'soundSetBuffers': (0x7D1DC0, '?soundSetBuffers@@YAHPAUtag_sound@@HH@Z', 3),
    'soundLoad': (0x7D1E30, '?soundLoad@@YAHPAUtag_sound@@PAD@Z', 2),
    'soundPlayFromPosition': (0x7D2370, '?soundPlayFromPosition@@YAHPAUtag_sound@@H@Z', 2),
    'soundGetDirectSoundBufferPosition': (0x7D36A0, '?soundGetDirectSoundBufferPosition@@YAHPAUtag_sound@@@Z', 1),
    'sectionsizeGetSong': (0x7D94B0, '?sectionsizeGetSong@@YAHPAXH@Z', 2),
    'sectionsizeGetSection': (0x7D94F0, '?sectionsizeGetSection@@YAHPAXH@Z', 2),
    'sectionsizeGetSectionOffset': (0x7D9530, '?sectionsizeGetSectionOffset@@YAHPAXH@Z', 2),
}
CALLEES.update({
    'soundSetFileIO': (0x7D3600, '?soundSetFileIO@@YAHPAUtag_sound@@P6AHPADH@ZP6AHH@ZP6AIHPAXI@Z5P6AHHJH@ZP6AJH@Z7@Z', 8),
    'soundSetCallback': (0x7D3520, '?soundSetCallback@@YAHPAUtag_sound@@P6AXPAXH@Z1@Z', 3),
})
STR = {'sprintf': 0x7E8317, 'stricmp': 0x7EF450, 'strnicmp': 0x7EA8C0}


def callees(*names):
    out = {}
    for n in names:
        out[n + '_orig'], out[n + '_ours'] = CALLEES[n][0], ('map', CALLEES[n][1])
    return out


STRINGS = {
    'sprintf_orig': STR['sprintf'], 'sprintf_ours': ('map', '_sprintf'),
    'vformat_ours': ('import', '__stdio_common_vsprintf'),
    'stricmp_orig': STR['stricmp'], 'stricmp_ours': ('import', '_stricmp'),
    'strnicmp_orig': STR['strnicmp'], 'strnicmp_ours': ('import', '_strnicmp'),
}


def cstr(m, p):
    out = b''
    while p and len(out) < 300:
        c = bytes(m.uc.mem_read(p + len(out), 1))
        if c == b'\0':
            break
        out += c
    return out.decode('latin1') if p else 'NULL'


def strings(m, addrs):
    """sprintf (%s and %d only), stricmp and strnicmp, not recorded."""
    def fmt(mm, dst, f, args):
        out, i = b'', 0
        src = cstr(mm, f)
        while i < len(src):
            if src[i] == '%':
                v = struct.unpack('<I', bytes(mm.uc.mem_read(args, 4)))[0]
                args += 4
                out += (cstr(mm, v) if src[i + 1] == 's' else str(v)).encode('latin1')
                i += 2
            else:
                out += src[i].encode('latin1')
                i += 1
        mm.uc.mem_write(dst, out + b'\0')
        return len(out)

    def cmp(a, b):
        a, b = a.lower(), b.lower()
        return (a > b) - (a < b)

    def sprintf(mm, raw):
        from unicorn.x86_const import UC_X86_REG_ESP
        return fmt(mm, raw[0], raw[1], mm.uc.reg_read(UC_X86_REG_ESP) + 12), None

    def add(name, kind, nargs, action):
        if addrs.get(name + '_' + m.side) is not None:
            m.add_stub({'name': name, 'kind': kind, 'addr': addrs[name + '_' + m.side],
                        'conv': 'cdecl', 'nargs': nargs, 'pop': 0, 'action': action})
    ours = 'iat' if m.side == 'ours' else 'code'
    add('sprintf', 'code', 2, sprintf)
    # (options lo, hi, buffer, count, format, locale, args)
    add('vformat', 'iat', 7, lambda mm, r: (fmt(mm, r[2], r[4], r[6]), None))
    add('stricmp', ours, 2, lambda mm, r: (cmp(cstr(mm, r[0]), cstr(mm, r[1])), None))
    add('strnicmp', ours, 3, lambda mm, r: (cmp(cstr(mm, r[0])[:r[2]], cstr(mm, r[1])[:r[2]]), None))


def call(m, addrs, name, action=None, ret=0):
    """Stub a callee: recorded with its arguments, `action` does its work."""
    _exe, _sym, nargs = CALLEES[name]

    def plain(mm, raw):
        return ret, [mm._norm(v) for v in raw]
    m.add_stub({'name': name, 'kind': 'code', 'addr': addrs[name + '_' + m.side],
                'conv': 'cdecl', 'nargs': nargs, 'pop': 0, 'action': action or plain})


def audio_files(m, addrs, files, opened=None):
    """audioOpen/Read/Seek/CloseFile on {name: bytes}, already decoded sound.
    opened: the file that currentSectionFile = 1 stands for."""
    handles = {1: [opened, 0]} if opened else {}

    def aopen(mm, raw):
        name = cstr(mm, raw[0])
        if name not in files:
            return -1, [name, hex(raw[1]), 'missing']
        h = len(handles) + 1
        handles[h] = [name, 0]
        return h, [name, hex(raw[1]), str(h)]

    def aread(mm, raw):
        f = handles.get(raw[0])
        part = files[f[0]][f[1]:f[1] + raw[2]] if f else b''
        if f:
            f[1] += len(part)
        put(mm, raw[1], part)
        # Asking for nothing from no file is the missing-file guard of audioRead.
        return len(part), [str(raw[0]), mm._norm(raw[1]), str(raw[2])]

    def aseek(mm, raw):
        if raw[0] in handles:
            handles[raw[0]][1] = raw[1]
        return raw[1], [str(raw[0]), str(raw[1]), str(raw[2])]
    call(m, addrs, 'audioOpen', aopen)
    call(m, addrs, 'audioRead', aread)
    call(m, addrs, 'audioSeek', aseek)
    call(m, addrs, 'audioCloseFile', lambda mm, raw: (0, [str(raw[0])]))
    call(m, addrs, 'musicDebug', lambda mm, raw: (0, [cstr(mm, raw[0])]))


def plant(m, data):
    p = m._bump(len(data))
    m.uc.mem_write(p, data)
    return p


def songs(m, table):
    """A jump list: [{name, sections, tags, list}], then the empty last entry.
    'null' names the pointer fields that stay empty ('section', 'tag', 'file'):
    what a song whose file was missing has after musicLoadSongList."""
    def names(rows):
        return b''.join(r.encode().ljust(8, b'\0') for r in rows)
    out = b''
    for s in table:
        n = len(s['sections'])
        null = s.get('null', ())
        out += s['name'].encode().ljust(8, b'\0') + struct.pack(
            '<IIIIi', 0 if 'file' in null else plant(m, b'file\0'),
            plant(m, bytes(v & 0xFF for v in s['list'])) if s['list'] else 0,
            0 if 'tag' in null else plant(m, names(s.get('tags') or [''] * n)),
            0 if 'section' in null else plant(m, names(s['sections'])), n)
    return plant(m, out + b'\0' * 0x1C)


def music_case(name, exe, ours, returns, extra_, args=()):
    return {
        'name': 'c%06x' % exe, 'short': name, 'exe': exe, 'ours': ours,
        'convention': 'cdecl', 'this_class': None, 'this_size': 0, 'members': (),
        'field_mapped': False, 'extra': extra_, 'returns': returns,
        'image': image(MUSIC, 'music'), 'args': tuple(args),
    }


def music_machine(case, side, inp, pe, addrs, ctx, sound=None):
    """A machine with the music statics set from inp['state']; args from
    inp['args'], a str for a C string.  Returns (machine, {static: address})."""
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO
    blocks, texts = [], []
    for i, a in enumerate(inp.get('args', ())):
        if isinstance(a, str):
            blocks.append((f'a{i}', blk_alloc(len(a) + 1), len(a) + 1, 'ref'))
            texts.append((blocks[-1][1], a.encode() + b'\0'))
        elif isinstance(a, bytearray):               # an output buffer
            blocks.append((f'a{i}', blk_alloc(len(a)), len(a), 'ref'))
            texts.append((blocks[-1][1], bytes(a)))
        else:
            blocks.append((f'a{i}', blk_alloc(4), 4, 'val'))
            texts.append((blocks[-1][1], struct.pack('<I', a & 0xFFFFFFFF)))
    m = Machine(side, pe, addrs[side], 'cdecl', 0, 0, blocks)
    for p, d in texts:
        m.uc.mem_write(p, d)
    st = statics(side, pe, ctx, {**MUSIC, **MUSIC_NAMES}, 'music')
    state = {'musicInited': 1, 'enabled': 1, 'currentSong': 0, 'fadeSong': -3,
             'nextSong': 0, 'nextSection': -1, 'nextPosition': -1,
             'currentMusicVolume': 0x5000, 'defaultMusicPath': b'M/\0', **inp.get('state', {})}
    if 'songs' in inp:
        state['jumpList'] = songs(m, inp['songs'])
        state['numSongs'] = len(inp['songs'])
    if inp.get('sound'):
        state['songSound'] = plant(m, inp['sound'] if isinstance(inp['sound'], bytes)
                                   else sound_struct(dataSize=0x40))
    for n, v in state.items():
        size = MUSIC[n][1]
        m.uc.mem_write(st[n], v if isinstance(v, bytes) else struct.pack('<I', v & 0xFFFFFFFF)[:size])

    def playing():
        return ['names', [cstr(m, struct.unpack('<I', bytes(m.uc.mem_read(st[n], 4)))[0])
                          for n in MUSIC_NAMES]]
    m.at_end.append(playing)
    return m, st


SOUND_FIELDS = ('open close read write seek tell filesize fd data soundBuffer dsSize dsFlags dsBytes dsRes '
                'dsFormat soundFlags statusFlags type pausePos volume loops field_54 field_58 field_5C '
                'fileSize numBytesRead field_68 field_6C readLimit field_74 lastPosition numBuffers '
                'dataSize field_84 callbackUserData callback deleteUserData '
                'deleteCallback next prev sectionsizes field_A4 deleted').split()


def sound_struct(**fields):
    """The bytes of a Sound (0xAC), every other field 0."""
    out = bytearray(0xAC)
    for n, v in fields.items():
        off = SOUND_FIELDS.index(n) * 4 if not isinstance(n, int) else n
        struct.pack_into('<I', out, off, v & 0xFFFFFFFF)
    return bytes(out)


PLAY = ('soundAllocate', 'soundSetChannel', 'soundSetBuffers', 'soundSetFileIO', 'soundSetCallback',
        'soundLoad', 'soundVolume', 'soundPlayFromPosition', 'soundDelete')
FILES = ('audioOpen', 'audioRead', 'audioSeek', 'audioCloseFile', 'musicDebug')
IO = {'Open': (0x7D5240, '?musicSoundOpen@@YAHPADH@Z'), 'Close': (0x7D5250, '?musicSoundClose@@YAHH@Z'),
      'Read': (0x7D5260, '?musicSoundRead@@YAIHPAXI@Z'), 'Seek': (0x7D5830, '?musicSoundSeek@@YAHHJH@Z'),
      'Filesize': (0x7D5850, '?musicSoundFilesize@@YAJH@Z'), 'deleted': (0x7D42F0, '?deleteSound@@YAXPAXH@Z')}
PLAY_EXTRA = {**callees(*PLAY), **callees(*FILES), **STRINGS, **extra(),
              **{f'io{n}_orig': a for n, (a, _s) in IO.items()},
              **{f'io{n}_ours': ('map', s) for n, (_a, s) in IO.items()}}


def players(m, addrs, st, inp):
    """The calls that start a song: soundAllocate gives a Sound, the callbacks
    are recorded by name (three of them only return 0 and are one function in
    the exe)."""
    names = {addrs[f'io{n}_{m.side}']: n for n in IO}

    def fn(v):
        if v in names:
            return names[v]
        code = bytes(m.uc.mem_read(v, 3))
        return 'returns 0' if code == b'\x33\xc0\xc3' else hex(v)

    def alloc(mm, raw):
        if inp.get('no_sound'):
            return 0, [hex(raw[0]), hex(raw[1]), 'NULL']
        return plant(mm, sound_struct(dataSize=0x8000)), [hex(raw[0]), hex(raw[1])]
    call(m, addrs, 'soundAllocate', alloc)
    call(m, addrs, 'soundSetFileIO', lambda mm, r: (
        0, [mm._norm(r[0])] + ['returns 0' if fn(v) == 'Close' else fn(v) for v in r[1:]]))
    call(m, addrs, 'soundSetCallback', lambda mm, r: (
        0, [mm._norm(r[0]), fn(r[1]), 'songSound' if r[2] == st['songSound'] else hex(r[2])]))
    call(m, addrs, 'soundLoad', lambda mm, r: (inp.get('load', 0), [mm._norm(r[0]), cstr(mm, r[1])]))
    for n in ('soundSetChannel', 'soundSetBuffers', 'soundVolume', 'soundPlayFromPosition', 'soundDelete'):
        call(m, addrs, n)


# Two songs, as the .mus loader leaves them.  SONGA: section A goes on to B and
# to SONGB's Y, B repeats and has a tag file, C ends.
SONGS = [
    dict(name='SONGA', sections=['A', 'B', 'C', 'SPC1'], tags=['', 'TB', 'end', 'none'],
         list=[1, 1, 1, -1, -1, -1, 3, 0]),
    dict(name='SONGB', sections=['X', 'Y', 'MX0000A'], tags=['', '', ''],
         list=[2, 1, -1, 2, -1, 0]),
]


def pcm(n, seed):
    return random.Random(seed).randbytes(n)


SONG_FILES = {
    'M/SONGA/SONGAA.acm': pcm(150, 1), 'M/SONGA/SONGAB.acm': pcm(90, 2),
    'M/SONGA/SONGAC.acm': pcm(70, 3), 'M/SPC1.acm': pcm(80, 4),
    'M/SONGA/SONGATB.acm': pcm(40, 5), 'M/SONGB/SONGBX.acm': pcm(120, 6),
    'M/SONGB/SONGBY.acm': pcm(500, 7), 'M/MX0000/MX0000A.ACM': pcm(60, 8),
}


def play_case(name, exe, ours, returns='u32', more=None):
    return music_case(name, exe, ours, returns, {**PLAY_EXTRA, **(more or {})})


def build_play(case, more=()):
    """build() for the functions of music.cpp that play, stop or fade: the sound
    layer and the ACM files are models, the rest of music.cpp runs."""
    def build(side, inp, pe, addrs, ctx):
        m, st = music_machine(case, side, inp, pe, addrs, ctx)
        strings(m, addrs)
        block_moves(m, addrs)
        audio_files(m, addrs, inp.get('files', SONG_FILES), inp.get('opened'))
        players(m, addrs, st, inp)
        for n in more:
            call(m, addrs, n, ret=inp.get('position', 0))
        if inp.get('user'):                    # deleteSound's &songSound
            m.set_arg('a0', 0, struct.pack('<I', st['songSound']))
        return m
    return build


# ---------------------------------------------------------------- .mus files
LOADER_EXTRA = {
    'alloc_orig': 0x7E9772, 'alloc_ours': ('import', 'malloc'),
    'calloc_orig': 0x7EAB0C, 'calloc_ours': ('import', 'calloc'),
    'free_orig': 0x7E9689, 'free_ours': ('import', 'free'),
    'strdup_orig': 0x7ED17F, 'strdup_ours': ('import', '_strdup'),
    'atoi_orig': 0x7E7B8E, 'atoi_ours': ('import', 'atoi'),
    'isspace_ours': ('import', 'isspace'), 'strncpy_ours': ('import', 'strncpy'),
    'strchr_ours': ('import', 'strchr'), 'memmove_ours': ('import', 'memmove'),
    'memset_ours': ('import', 'memset'), 'memcpy_ours': ('import', 'memcpy'),
    'stricmp_orig': STR['stricmp'], 'stricmp_ours': ('import', '_stricmp'),
    'openp_orig': 0x8BE3BC, 'openp_ours': ('map', '?audioOpenPtr@@3P6APAU_iobuf@@PBD0@ZA'),
    'closep_orig': 0x8BE3C0, 'closep_ours': ('map', '?audioClosePtr@@3P6AHPAU_iobuf@@@ZA'),
    'getsp_orig': 0x8BE3CC, 'getsp_ours': ('map', '?audioGetStrPtr@@3P6APADPADHPAU_iobuf@@@ZA'),
}


def libc(m, addrs):
    """The string and memory functions the .mus loader uses.  Memory comes
    zeroed here: the original leaves the last byte of a section name as malloc
    gave it, ours clears it."""
    def alloc(mm, n):
        if n > 0x10000000:            # no 32-bit process hands out that much
            return 0, ['failed']      # (a negative count, doubled in the product)
        p = mm._bump(n)
        put(mm, p, b'\0' * n)
        return p, [str(n)]

    def add(name, nargs, action, label=None):
        if addrs.get(name + '_' + m.side) is not None:
            m.add_stub({'name': label or name, 'kind': 'iat' if m.side == 'ours' else 'code',
                        'addr': addrs[name + '_' + m.side], 'conv': 'cdecl', 'nargs': nargs,
                        'pop': 0, 'action': action})

    def strdup(mm, r):
        text = cstr(mm, r[0]).encode('latin1') + b'\0'
        p = mm._bump(len(text))
        put(mm, p, text)
        return p, [cstr(mm, r[0])]

    def strncpy(mm, r):
        put(mm, r[0], cstr(mm, r[1]).encode('latin1')[:r[2]].ljust(r[2], b'\0'))
        return r[0], None

    def strchr(mm, r):
        k = cstr(mm, r[0]).find(chr(r[1] & 0xFF))
        return (r[0] + k if k >= 0 else 0), None

    def move(mm, r):
        put(mm, r[0], bytes(mm.uc.mem_read(r[1], r[2])))
        return r[0], None

    def atoi(mm, r):
        import re
        t = re.match(r'\s*([+-]?\d+)', cstr(mm, r[0]))
        return int(t.group(1)) if t else 0, None
    low = lambda mm, p: cstr(mm, p).lower()
    add('alloc', 1, lambda mm, r: alloc(mm, r[0]), 'alloc')
    add('calloc', 2, lambda mm, r: alloc(mm, r[0] * r[1]), 'alloc')
    add('free', 1, lambda mm, r: (0, [mm._norm(r[0])]))
    add('strdup', 1, strdup)
    add('atoi', 1, atoi)
    add('strncpy', 3, strncpy)
    add('strchr', 2, strchr)
    add('memmove', 3, move)
    add('memcpy', 3, move)
    add('memset', 3, lambda mm, r: (put(mm, r[0], bytes([r[1] & 0xFF]) * r[2]) or r[0], None))
    add('isspace', 1, lambda mm, r: (int(chr(r[0] & 0xFF) in ' \t\r\n\v\f'), None))
    add('stricmp', 2, lambda mm, r: ((low(mm, r[0]) > low(mm, r[1])) - (low(mm, r[0]) < low(mm, r[1])), None))


def text_files(m, addrs, files):
    """fopen, fgets and fclose behind the three pointers of audio.cpp."""
    pos = {}

    def fopen(mm, r):
        name = cstr(mm, r[0])
        if name not in files:
            return 0, [name, 'missing']
        h = 0x100 + len(pos)
        pos[h] = [files[name], 0]
        return h, [name, hex(h)]

    def fgets(mm, r):
        data, at = pos[r[2]]
        line = data[at:].split(b'\n', 1)[0]
        line = data[at:at + min(len(line) + 1, r[1] - 1)]
        pos[r[2]][1] += len(line)
        if line:
            put(mm, r[0], line + b'\0')
        return (r[0] if line else 0), [str(r[1]), str(len(line))]
    for k, (n, nargs, action) in enumerate((('openp', 2, fopen), ('getsp', 3, fgets),
                                            ('closep', 1, lambda mm, r: (0, [hex(r[0])])))):
        at = READ_FN + 0x10 * (k + 1)
        m.uc.mem_write(addrs[n + '_' + m.side], struct.pack('<I', at))
        m.add_stub({'name': n, 'kind': 'code', 'addr': at, 'conv': 'cdecl',
                    'nargs': nargs, 'pop': 0, 'action': action})


# ------------------------------------------------------------ sound.cpp cases
# IDirectSoundBuffer: name: (vtable offset in DirectSound, in ours, arguments).
# Ours is a C++ class (platform/dsound_shim.h) with fewer methods, called as
# thiscall; the original passes `this` on the stack.
DSB = {
    'Release': (0x08, 0x08, 0), 'GetCurrentPosition': (0x10, 0x10, 2), 'GetVolume': (0x18, 0x14, 1),
    'GetStatus': (0x24, 0x18, 1), 'Lock': (0x2C, 0x1C, 7), 'Play': (0x30, 0x20, 3),
    'SetCurrentPosition': (0x34, 0x24, 1), 'SetFormat': (0x38, 0x28, 1), 'SetVolume': (0x3C, 0x2C, 1),
    'SetPan': (0x40, 0x30, 1), 'SetFrequency': (0x44, 0x34, 1), 'Stop': (0x48, 0x38, 0),
    'Unlock': (0x4C, 0x3C, 4), 'Restore': (0x50, 0x40, 0),
}
DSBUF = 0x12000000 + 0xF000           # the fake buffer, its vtable after it
IO_AT = 0x61000000 + 0xA00
IO_FN = {n: IO_AT + 0x10 * i for i, n in enumerate(
    ('open', 'close', 'read', 'write', 'seek', 'tell', 'filesize', 'callback', 'deleteCallback'))}
CALLEES.update({
    'sectionsizeAdd': (0x7D9480, '?sectionsizeAdd@@YAXPAXHHHHH@Z', 6),
    'sectionsizeCreate': (0x7D9420, '?sectionsizeCreate@@YAPAXXZ', 0),
    'sectionsizeClear': (0x7D9450, '?sectionsizeClear@@YAXPAX@Z', 1),
    'sectionsizeDestroy': (0x7D9440, '?sectionsizeDestroy@@YAXPAX@Z', 1),
})
SOUND_STUBS = ('sectionsizeAdd', 'sectionsizeCreate', 'sectionsizeClear', 'sectionsizeDestroy')
SOUND_EXTRA = {
    **extra('malloc', 'free'), **callees(*SOUND_STUBS),
    'enter_orig': 0x8472CC, 'enter_ours': ('map', '?EnterCriticalSection@@YAXPAUCRITICAL_SECTION@@@Z'),
    'leave_orig': 0x8472C8, 'leave_ours': ('map', '?LeaveCriticalSection@@YAXPAUCRITICAL_SECTION@@@Z'),
    'settimer_orig': 0x847528, 'settimer_ours': ('map', '?timeSetEvent@@YAIIIP6GXIIIII@ZII@Z'),
    'killtimer_orig': 0x847524, 'killtimer_ours': ('map', '?timeKillEvent@@YAII@Z'),
    'pow_ours': ('import', '_libm_sse2_pow_precise'),
    'log2_ours': ('import', 'log2'),
    **{f'{n}_orig': a for n, (a, _s) in FADE.items()},
    **{f'{n}_ours': ('map', s) for n, (_a, s) in FADE.items()},
}


def sound_case(name, exe, ours=None, returns='u32', more=()):
    return {
        'name': 'c%06x' % exe, 'short': name, 'exe': exe, 'ours': ours or name,
        'convention': 'cdecl', 'this_class': None, 'this_size': 0, 'members': (),
        'field_mapped': False, 'extra': dict(SOUND_EXTRA), 'returns': returns,
        'image': image(SOUND, 'sound') + [
            {'name': n, 'orig': a, 'ours': ('map', s), 'size': 4} for n, (a, s) in FADE.items()] + image(
            {k: MUSIC[k] for k in ('currentSong', 'currentSection', 'gSecondSectionSize')}, 'music'),
    }


def build_sound(case):
    """build() for a function of sound.cpp.  A set: sound (fields of a Sound, or
    None for NULL), args (what follows it), state (statics), reads [(bytes given,
    return value or None, second section size or None, section after or None)],
    pos (the DirectSound play position), ds {method: [results]}, wrap (bytes in
    the first part of a lock)."""
    def build(side, inp, pe, addrs, ctx):
        from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
        BLK_PTR[0] = BLK_LO
        values = ([] if inp.get('no_sound_arg') else [0]) + list(inp.get('args', ()))
        m = Machine(side, pe, addrs[side], 'cdecl', 0, 0,
                    [(f'a{i}', blk_alloc(4), 4, 'val') for i in range(len(values))])
        for i, v in enumerate(values):
            if isinstance(v, str):
                v = IO_FN[v] if v in IO_FN else plant(m, v.encode() + b'\0')
            m.set_arg(f'a{i}', 0, struct.pack('<I', v & 0xFFFFFFFF))
        st = statics(side, pe, ctx, SOUND, 'sound')
        mst = statics(side, pe, ctx, {k: MUSIC[k] for k in
                                      ('currentSong', 'currentSection', 'gSecondSectionSize')}, 'music')
        if inp.get('sound') is not None:
            f = dict(inp['sound'])
            size = f.get('dataSize', 0x40)
            f.setdefault('dataSize', size)
            f.setdefault('numBuffers', 4)
            f.setdefault('readLimit', size * f['numBuffers'])
            f.setdefault('field_58', -1)
            f.setdefault('field_5C', 1)
            if f.pop('buffer', True):
                f['soundBuffer'] = DSBUF
            if f.pop('has_data', True):
                f['data'] = plant(m, b'\x77' * size)
            f['dsFormat'] = plant(m, struct.pack('<HHIIHHH', 1, 1, 22050, 44100, 2, 16, 0) + b'\0' * 2)
            f.setdefault('fd', 9)
            f.setdefault('sectionsizes', 0x5EC)
            for n in ('open', 'close', 'read', 'write', 'seek', 'tell', 'filesize'):
                f[n] = IO_FN[n]
            if f.get('callback'):
                f['callback'] = IO_FN['callback']
            if f.get('deleteCallback'):
                f['deleteCallback'] = IO_FN['deleteCallback']
            ring_ = plant(m, b'\x55' * (f['numBuffers'] * size))
            s = plant(m, sound_struct(**f))
            if not inp.get('no_sound_arg'):
                m.set_arg('a0', 0, struct.pack('<I', s))
        else:
            size, ring_, s = 0x40, plant(m, b'\x55' * 0x100), 0
        state = {'driverInit': 1, 'deviceInit': 1, 'dataSize': 0x40, 'sampleRate': 22050,
                 'numBuffers': 4, 'numSounds': 16, 'masterVol': 0x7FFF, **inp.get('state', {})}
        if inp.get('listed'):
            state['soundMgrList'] = s
        for n, v in state.items():
            m.uc.mem_write(st[n], struct.pack('<I', v & 0xFFFFFFFF))
        m.uc.mem_write(st['defaultStream'], struct.pack('<8I', *(
            IO_FN[n] for n in ('open', 'close', 'read', 'write', 'seek', 'tell', 'filesize')), 0xFFFFFFFF))
        # fades: [(is it this sound, delta, target, initial, current, pause)],
        # free_fade: one unused entry; fade_arg: the function takes entry k
        nodes = [m._bump(0x20) for _ in inp.get('fades', ())]
        for i, (mine, *vals) in enumerate(inp.get('fades', ())):
            other = plant(m, sound_struct(statusFlags=4)) if not mine else s
            m.uc.mem_write(nodes[i], struct.pack('<I5iII', other, *vals, nodes[i - 1] if i else 0,
                                                 nodes[i + 1] if i + 1 < len(nodes) else 0))
        if nodes:
            m.uc.mem_write(addrs['fadeHead_' + side], struct.pack('<I', nodes[0]))
        if inp.get('free_fade'):
            m.uc.mem_write(addrs['fadeFreeList_' + side], struct.pack('<I', plant(m, b'\0' * 0x20)))
        if 'fade_arg' in inp:
            m.set_arg('a0', 0, struct.pack('<I', nodes[inp['fade_arg']]))

        def setmusic(name_, v):
            m.uc.mem_write(mst[name_], struct.pack('<I', v & 0xFFFFFFFF))
        setmusic('currentSong', 3)
        setmusic('currentSection', 5)

        crt(m, addrs)
        kind = 'iat' if side == 'orig' else 'code'
        conv = lambda n: dict(conv='stdcall', pop=4 * n) if side == 'orig' else dict(conv='cdecl', pop=0)
        def lib(n, nargs, action):
            m.add_stub({'name': n, 'kind': kind, 'addr': addrs[f'{n}_{side}'], 'nargs': nargs,
                        'action': action, **conv(nargs)})
        lib('enter', 1, lambda mm, r: (0, ['lock']))
        lib('leave', 1, lambda mm, r: (0, ['lock']))
        lib('settimer', 5, lambda mm, r: (77, [str(r[0]), str(r[1]), str(r[4])]))
        lib('killtimer', 1, lambda mm, r: (0, [str(r[0])]))
        if side == 'ours':
            # log2(double) as three x87 instructions: fld1, fld [esp+4], fyl2x, ret
            m.uc.mem_write(SCRIPT, bytes.fromhex('d9e8dd442404d9f1c3'))
            m.uc.mem_write(addrs['log2_ours'], struct.pack('<I', SCRIPT))
            # the runtime's pow: doubles in xmm0 and xmm1
            import math
            from unicorn.x86_const import UC_X86_REG_XMM0, UC_X86_REG_XMM1

            def flt(f):
                def run(mm, r):
                    a, b = (struct.unpack('<d', (mm.uc.reg_read(x) & (1 << 64) - 1).to_bytes(8, 'little'))[0]
                            for x in (UC_X86_REG_XMM0, UC_X86_REG_XMM1))
                    mm.uc.reg_write(UC_X86_REG_XMM0, int.from_bytes(struct.pack('<d', f(a, b)), 'little'))
                    return 0, None
                return run
            m.add_stub({'name': 'pow', 'kind': 'iat', 'addr': addrs['pow_ours'], 'conv': 'cdecl',
                        'nargs': 0, 'pop': 0, 'action': flt(math.pow)})
        for n in SOUND_STUBS:
            call(m, addrs, n, ret=0x5EC if n == 'sectionsizeCreate' else 0)

        # the stream of the sound
        reads = list(inp.get('reads', ()))
        count = [0]

        def read(mm, r):
            got, ret, second, section = (list(reads.pop(0)) + [None] * 4)[:4] if reads else (0, None, None, None)
            got = min(got, r[2])
            count[0] += 1
            put(mm, r[1], bytes((count[0] * 31 + i) & 0xFF for i in range(got)))
            if second is not None:
                setmusic('gSecondSectionSize', second)
            if section is not None:
                setmusic('currentSection', section)
            return (got if ret is None else ret), [str(r[0]), mm._norm(r[1]), str(r[2])]

        def io(n, nargs, action):
            m.add_stub({'name': n, 'kind': 'code', 'addr': IO_FN[n], 'conv': 'cdecl',
                        'nargs': nargs, 'pop': 0, 'action': action})
        io('open', 2, lambda mm, r: (inp.get('open', 9), [cstr(mm, r[0]), hex(r[1])]))
        io('close', 1, lambda mm, r: (0, [str(r[0])]))
        io('read', 3, read)
        io('write', 3, lambda mm, r: (0, ['?']))
        io('seek', 3, lambda mm, r: (r[1], [str(v) for v in r]))
        io('tell', 1, lambda mm, r: (inp.get('tell', 0), [str(r[0])]))
        io('filesize', 1, lambda mm, r: (inp.get('filesize', 0x1000), [str(r[0])]))
        io('callback', 2, lambda mm, r: (0, [hex(r[0]), hex(r[1])]))
        io('deleteCallback', 1, lambda mm, r: (0, [hex(r[0])]))

        ring_len = size * ((inp.get('sound') or {}).get('numBuffers', 4))
        if 'errors' in inp:
            m.uc.mem_write(addrs['errors_' + side], struct.pack('<I', inp['errors']))

        # DirectSound
        results = {n: list(v) for n, v in inp.get('ds', {}).items()}
        m.uc.mem_write(DSBUF, struct.pack('<I', DSBUF + 0x10))

        def method(n, nargs):
            def run(mm, raw):
                r = raw[1:]
                hr = results[n].pop(0) if results.get(n) else 0
                rec = [mm._norm(v) for v in r]
                w = lambda p, v: mm.uc.mem_write(p, struct.pack('<I', v & 0xFFFFFFFF)) if p else None
                if n == 'GetCurrentPosition':
                    w(r[0], inp.get('pos', 0))
                    w(r[1], inp.get('pos', 0) + 8)
                    rec = []
                elif n == 'GetStatus':
                    w(r[0], inp.get('status', 0))
                    rec = []
                elif n == 'GetVolume':
                    w(r[0], -100)
                    rec = []
                elif n == 'Lock':
                    total = inp.get('grant', r[1])
                    first = min(inp.get('wrap', total), total, ring_len - r[0] if r[0] < ring_len else total)
                    w(r[2], ring_ + r[0])
                    w(r[3], first)
                    w(r[4], ring_ if total > first else 0)
                    w(r[5], total - first)
                    rec = [str(r[0]), str(r[1]), str(r[6])]
                elif n == 'SetFormat':
                    rec = [bytes(mm.uc.mem_read(r[0], 18)).hex()]
                return hr, rec
            return run
        for n, (off_o, off_u, nargs) in DSB.items():
            spec = {'name': 'ds' + n, 'kind': 'iat', 'action': method(n, nargs),
                    'addr': DSBUF + 0x10 + (off_o if side == 'orig' else off_u)}
            if side == 'orig':
                spec.update(conv='stdcall', nargs=nargs + 1, pop=4 * (nargs + 1))
            else:
                spec.update(conv='thiscall', nargs=nargs, pop=4 * nargs)
            m.add_stub(spec)
        # what is planted is the state the writes are replayed on
        from machine import HEAP_LO, HEAP_SZ
        m.heap_init = bytes(m.uc.mem_read(HEAP_LO, HEAP_SZ))
        return m
    return build


# ------------------------------------------------------------ audio.cpp cases
CRT['realloc'] = (0x7EA296, 2)
AUDIO_FN = {
    'audioInit': (0x7DA040, '?audioInit@@YAXP6AHPAD@Z@Z'), 'audioOpen': CALLEES['audioOpen'],
    'audioRead': CALLEES['audioRead'], 'audioSeek': CALLEES['audioSeek'],
    'audioCloseFile': CALLEES['audioCloseFile'], 'audioTell': (0x7DA020, '?audioTell@@YAJH@Z'),
    'audioFileSize': (0x7DA000, '?audioFileSize@@YAJH@Z'), 'audioClose': (0x7DA0A0, '?audioClose@@YAXXZ'),
}
AUDIO_NOTHING = ('audioInit', 'audioClose')          # no return value
NAME_COPY = 0x12000000 + 0xE800


def audio_case(name, exe, ours=None):
    ex = {**extra('malloc', 'free', 'realloc'),
          'strdup_ours': ('import', '_strdup'),
          'enter_orig': SOUND_EXTRA['enter_orig'], 'enter_ours': SOUND_EXTRA['enter_ours'],
          'leave_orig': SOUND_EXTRA['leave_orig'], 'leave_ours': SOUND_EXTRA['leave_ours'],
          'decode_orig': 0x7D9B60, 'decode_ours': ('map', '?decodeRead@@YAHPAX0H@Z'),
          'openp_orig': 0x8BE3BC, 'openp_ours': LOADER_EXTRA['openp_ours'],
          'closep_orig': 0x8BE3C0, 'closep_ours': LOADER_EXTRA['closep_ours'],
          'readp_orig': 0x8BE3C4, 'readp_ours': ('map', '?audioReadPtr@@3P6AIPAXIIPAU_iobuf@@@ZA'),
          'seekp_orig': 0x8BE3C8, 'seekp_ours': ('map', '?audioSeekPtr@@3P6AHPAU_iobuf@@JH@ZA')}
    for n, f in AUDIO_FN.items():
        ex[n + '_orig'], ex[n + '_ours'] = f[0], ('map', f[1])
    return {
        'name': 'c%06x' % exe, 'short': name, 'exe': exe, 'ours': ours or name,
        'convention': 'cdecl', 'this_class': None, 'this_size': 0, 'members': (),
        'field_mapped': False, 'extra': ex, 'returns': 'void',
        'image': image({'audio': (0xA16430, 4), 'numAudio': (0xA16434, 4)}, 'audio'),
    }


OUT = 'out'                       # in a call's arguments: the output buffer


def build_audio(case):
    """A set: files {name: bytes}, calls [(function, arguments)] after
    audioInit, packed (the names that hold ACM data)."""
    def build(side, inp, pe, addrs, ctx):
        from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
        BLK_PTR[0] = BLK_LO
        out = blk_alloc(0x4000)
        m = Machine(side, pe, addrs[side], 'cdecl', 0, 0, [('out', out, 0x4000, 'ref')])
        # the decoder holds the address of decodeRead: the same mark on both sides
        record, decode = m._rec_write, addrs['decode_' + side]
        m._rec_write = lambda a, n, v: record(a, n, 0xDEC0DE if n == 4 and v == decode else v)
        crt(m, addrs)
        kind = 'iat' if side == 'ours' else 'code'

        def realloc(mm, r):
            p = mm._bump(r[1])
            put(mm, p, bytes(mm.uc.mem_read(r[0], r[1] - 0x28)) + b'\xCD' * 0x28)
            return p, [mm._norm(r[0]), str(r[1])]
        stub(m, addrs, 'realloc', 2, realloc)
        if side == 'ours':
            # the exe copies the name to its stack
            def strdup(mm, r):
                mm.uc.mem_write(NAME_COPY, cstr(mm, r[0]).encode() + b'\0')
                return NAME_COPY, None
            m.add_stub({'name': 'strdup', 'kind': kind, 'addr': addrs['strdup_ours'], 'conv': 'cdecl',
                        'nargs': 1, 'pop': 0, 'action': strdup})
        stub(m, addrs, 'free', 1, lambda mm, r: (0, None if r[0] == NAME_COPY else [mm._norm(r[0])]))
        for n in ('enter', 'leave'):
            m.add_stub({'name': n, 'kind': 'iat' if side == 'orig' else 'code', 'addr': addrs[f'{n}_{side}'],
                        'conv': 'stdcall' if side == 'orig' else 'cdecl', 'nargs': 1,
                        'pop': 4 if side == 'orig' else 0, 'action': lambda mm, r: (0, ['lock'])})
        files, opened = inp['files'], {}

        def query(mm, r):
            name = cstr(mm, r[0])
            return int(name in inp.get('packed', ())), [name]

        def fopen(mm, r):
            name = cstr(mm, r[0])
            h = 0x500 + len(opened) if name in files else 0
            if h:
                opened[h] = [files[name], 0]
            return h, [name, cstr(mm, r[1]), hex(h)]

        def fread(mm, r):
            f = opened[r[3]]
            part = f[0][f[1]:f[1] + r[1] * r[2]]
            f[1] += len(part)
            put(mm, r[0], part)
            return len(part), [str(r[1] * r[2]), hex(r[3]), str(len(part))]

        def fseek(mm, r):
            f = opened[r[0]]
            off = r[1] - (1 << 32) if r[1] >> 31 else r[1]
            f[1] = max(0, off + (0, f[1], len(f[0]))[r[2]])
            return f[1], [hex(r[0]), str(off), str(r[2])]
        for k, (n, nargs, act) in enumerate((('openp', 2, fopen), ('readp', 4, fread), ('seekp', 3, fseek),
                                             ('closep', 1, lambda mm, r: (0, [hex(r[0])])), ('query', 1, query))):
            at = READ_FN + 0x10 * (k + 1)
            if n != 'query':
                m.uc.mem_write(addrs[f'{n}_{side}'], struct.pack('<I', at))
            m.add_stub({'name': n, 'kind': 'code', 'addr': at, 'conv': 'cdecl', 'nargs': nargs,
                        'pop': 0, 'action': act})
        calls = [(addrs['audioInit_' + side], [READ_FN + 0x50])]
        quiet, at = [0], out
        for n, args in inp['calls']:
            real = []
            for i, a in enumerate(args):
                if a is OUT:
                    real.append(at)
                    at += (args[i + 1] + 15) & ~15
                elif isinstance(a, str):
                    p = plant(m, a.encode() + b'\0')
                    real.append(p)
                else:
                    real.append(a)
            if n in AUDIO_NOTHING:
                quiet.append(len(calls))
            calls.append((addrs[f'{n}_{side}'], real))
        assert at <= out + 0x4000
        script(m, calls)
        base = m.at_end.pop()

        def results():
            name, vals = base()
            return [name, ['-' if i in quiet else v for i, v in enumerate(vals)]]
        m.at_end.append(results)
        must_enter(m, case['short'], case['exe'])
        entered(m, case['short'])
        return m
    return build


def packed(data, head=0):
    """An ACM file, with `head` uncompressed bytes in front when it is not 0."""
    return (b'SFAD' + struct.pack('>I', head) + pcm(head, 9) if head else b'') + data


# ------------------------------------------------------------ sectionsize.cpp
SECTION_FN = {
    'Create': (0x7D9420, '?sectionsizeCreate@@YAPAXXZ'), 'Destroy': (0x7D9440, '?sectionsizeDestroy@@YAXPAX@Z'),
    'Clear': (0x7D9450, '?sectionsizeClear@@YAXPAX@Z'), 'Add': (0x7D9480, '?sectionsizeAdd@@YAXPAXHHHHH@Z'),
    'GetSong': (0x7D94B0, '?sectionsizeGetSong@@YAHPAXH@Z'),
    'GetSection': (0x7D94F0, '?sectionsizeGetSection@@YAHPAXH@Z'),
    'GetSectionOffset': (0x7D9530, '?sectionsizeGetSectionOffset@@YAHPAXH@Z'),
}


def section_case(name, exe, ours=None):
    ex = {'new_orig': 0x7FC95B, 'new_ours': ('map', '??2@YAPAXI@Z'),
          'del_orig': 0x7FC984, 'del_ours': ('map', '??3@YAXPAX@Z'), 'dels_ours': ('map', '??3@YAXPAXI@Z')}
    for n, f in SECTION_FN.items():
        ex[n + '_orig'], ex[n + '_ours'] = f[0], ('map', f[1])
    return {
        'name': 'c%06x' % exe, 'short': name, 'exe': exe, 'ours': ours or name, 'convention': 'cdecl',
        'this_class': None, 'this_size': 0, 'members': (), 'field_mapped': False, 'extra': ex,
        'returns': 'void', 'vptr_norm': True,
    }


def build_section(case):
    """A set: calls [(function, arguments after the list)] after Create; null:
    the same calls on a NULL list."""
    def build(side, inp, pe, addrs, ctx):
        from machine import BLK_LO, BLK_PTR, Machine
        BLK_PTR[0] = BLK_LO
        m = Machine(side, pe, addrs[side], 'cdecl', 0, 0, [])

        def new(mm, r):
            p = mm._bump(r[0])
            put(mm, p, b'\xCD' * r[0])
            return p, [str(r[0])]
        for n, act in (('new', new), ('del', lambda mm, r: (0, [mm._norm(r[0])]))):
            m.add_stub({'name': n, 'kind': 'code', 'addr': addrs[f'{n}_{side}'], 'conv': 'cdecl',
                        'nargs': 1, 'pop': 0, 'action': act})
        if side == 'ours':
            m.add_stub({'name': 'del', 'kind': 'code', 'addr': addrs['dels_ours'], 'conv': 'cdecl',
                        'nargs': 1, 'pop': 0, 'action': lambda mm, r: (0, [mm._norm(r[0])])})
        me = 0 if inp.get('null') else res(0)
        calls = [(addrs['Create_' + side], [])]
        quiet = []
        for n, args in inp['calls']:
            if not n.startswith('Get'):
                quiet.append(len(calls))
            calls.append((addrs[f'{n}_{side}'], [me, *args]))
        script(m, calls)
        base = m.at_end.pop()

        def results():
            name, vals = base()
            return [name, ['-' if i in quiet else v for i, v in enumerate(vals)]]
        m.at_end.append(results)
        must_enter(m, case['short'], case['exe'])
        entered(m, case['short'])
        return m
    return build


# ------------------------------------------- the buffered file in audio.cpp
FILE_FN = {
    'fclose': (0x7E89FD, 1), 'fopen': (0x7E8AAB, 2), 'fread': (0x7E9572, 4),
    'fseek': (0x7E90C5, 3), 'fgets': (0x7E8ABE, 3),
}
BUFFERED = {'held': (0xA0E420, 4), 'buffer': (0xA0E424, 0x8000), 'have': (0xA16424, 4),
            'at': (0xA16428, 4), 'flags': (0xA1642C, 4)}
BUFFERED_OURS = {'held': 'dword_A0E420', 'buffer': 'byte_A0E424', 'have': 'dword_A16424',
                 'at': 'dword_A16428', 'flags': 'dword_A1642C'}


def file_case(name, exe, ours=None, returns='u32'):
    ex = {'resolve_ours': ('map', '?ResolvePath@compat@@YA?AV?$basic_string@DU?$char_traits@D@std@@'
                                  'V?$allocator@D@2@@std@@PBD@Z'), **extra()}
    for n, (a, _k) in FILE_FN.items():
        ex[n + '_orig'], ex[n + '_ours'] = a, ('import', n)
    return {
        'name': 'c%06x' % exe, 'short': name, 'exe': exe, 'ours': ours or name, 'convention': 'cdecl',
        'this_class': None, 'this_size': 0, 'members': (), 'field_mapped': False, 'extra': ex,
        'returns': returns,
        'image': [{'name': n, 'orig': a, 'ours': ('sym', BUFFERED_OURS[n], 'audio'), 'size': k}
                  for n, (a, k) in BUFFERED.items()],
    }


def build_file(case):
    """A set: args, held (the FILE* that is buffered), have, at, flags, data (the
    file behind fread), fopen (what it returns), fseek."""
    def build(side, inp, pe, addrs, ctx):
        from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
        BLK_PTR[0] = BLK_LO
        blocks, init = [], []
        for i, a in enumerate(inp['args']):
            d = (a.encode() + b'\0' if isinstance(a, str) else bytes(a) if isinstance(a, bytearray)
                 else struct.pack('<I', a & 0xFFFFFFFF))
            blocks.append((f'a{i}', blk_alloc(len(d)), len(d), 'val' if isinstance(a, int) else 'ref'))
            init.append(d)
        m = Machine(side, pe, addrs[side], 'cdecl', 0, 0, blocks)
        for b, d in zip(blocks, init):
            m.uc.mem_write(b[1], d)
        if side == 'orig':
            st = {n: a for n, (a, _k) in BUFFERED.items()}
        else:
            import layout
            st = {n: layout.our_data_symbols(ctx['pdb'], pe, BUFFERED_OURS[n], 'audio') for n in BUFFERED}
        for n in ('held', 'have', 'at', 'flags'):
            m.uc.mem_write(st[n], struct.pack('<I', inp.get(n, 0)))
        m.uc.mem_write(st['buffer'], pcm(0x8000, 40))
        block_moves(m, addrs)
        data = [inp.get('data', b'')]

        def fread(mm, r):
            part, data[0] = data[0][:r[1] * r[2]], data[0][r[1] * r[2]:]
            put(mm, r[0], part)
            return len(part) // r[1], [str(r[1]), str(r[2]), hex(r[3])]

        def fgets(mm, r):
            put(mm, r[0], b'line\0')
            return r[0], [str(r[1]), hex(r[2])]
        acts = {
            'fclose': lambda mm, r: (inp.get('rc', 0), [hex(r[0])]),
            'fopen': lambda mm, r: (inp.get('fopen', 0), [cstr(mm, r[0]), cstr(mm, r[1])]),
            'fseek': lambda mm, r: (inp.get('rc', 0), [hex(r[0]), str(r[1]), str(r[2])]),
            'fread': fread, 'fgets': fgets,
        }
        for n, (_a, k) in FILE_FN.items():
            stub(m, addrs, n, k, acts[n])
        if side == 'ours':
            # std::string ResolvePath(const char*): the name itself, short
            # enough to live inside the string object
            def resolve(mm, r):
                text = cstr(mm, r[1]).encode()
                assert len(text) < 16
                mm.uc.mem_write(r[0], text.ljust(16, b'\0') + struct.pack('<II', len(text), 15))
                return r[0], None
            m.add_stub({'name': 'ResolvePath', 'kind': 'code', 'addr': addrs['resolve_ours'],
                        'conv': 'cdecl', 'nargs': 2, 'pop': 0, 'action': resolve})
        return m
    return build
