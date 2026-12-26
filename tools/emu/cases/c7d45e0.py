"""0x7D45E0 musicLoadSongList(names, count): the .mus files.

A .mus file is a song name, a number of sections and one line per section: its
name, then pairs "@tag FILE" and "SONG SECTION".  The pairs of another song are
the difference found here: 0x7D5122..0x7D519F stores the jump in the column of
the NAMED song and compares the section name with "none" and "end"; ours stored
it over the song's own next section.  No shipped file has such a pair.

Compared: the whole jump list by content (names, tags, sections, the next
section of every pair of songs), the statics of music.cpp, what is allocated,
freed, opened and read.  Files, memory and the string functions are models.

Left out, where the original has no bounds: a tag name over 7 characters and a
line that ends at "@tag".
"""

import struct

import music_model as mm

CASE = mm.music_case('musicLoadSongList', 0x7D45E0, 'musicLoadSongList', 'u32', mm.LOADER_EXTRA)


def build(side, inp, pe, addrs, ctx):
    from machine import blk_alloc
    names = list(inp['files']) + list(inp.get('missing', ()))
    m, _st = mm.music_machine(CASE, side, dict(inp, args=(0, inp.get('count', len(names)))), pe, addrs, ctx)
    table = b''
    for n in names:
        p = blk_alloc(len(n) + 1)
        m.uc.mem_write(p, n.encode() + b'\0')
        table += struct.pack('<I', p)
    p = blk_alloc(len(table) + 4)
    m.uc.mem_write(p, table)
    m.set_arg('a0', 0, struct.pack('<I', p))
    mm.libc(m, addrs)
    mm.text_files(m, addrs, inp['files'])
    return m


PLAIN = b'SONGA\r\n3\r\nA1\r\nA2 @tag TA2\r\nA3 @TAG end\r\n'
OTHER = b'# made up\nSONG B\n 2 \n  X\nY\n'

SETS = {
    'not-ready': dict(files={'a.mus': PLAIN}, state=dict(musicInited=0)),
    'no-songs': dict(files={}, songs=mm.SONGS),
    'one-song': dict(files={'a.mus': PLAIN}),
    'replaces-old-list': dict(files={'a.mus': PLAIN}, songs=mm.SONGS),
    'missing-files': dict(files={'a.mus': PLAIN}, missing=['b.mus']),
    'comments-tabs-blanks': dict(files={'b.mus': b'#c\n#d\n SO\tNG B \n#e\n\t2\t\n#f\n  X\t@tag\t TX \n#g\nY  \n'}),
    'long-names-cut': dict(files={'a.mus': b'LONGSONGNAME\n1\nLONGSECTION @tag SEVENCH\n'}),
    'fewer-lines-than-sections': dict(files={'a.mus': b'SONGA\n4\nA1\nA2\n'}),
    'no-sections': dict(files={'a.mus': b'SONGA\n0\n', 'b.mus': OTHER}),
    'own-song': dict(files={'a.mus': b'SONGA\n3\nA1 SONGA A3\nA2 songa none\nA3 SONGA nowhere\n'}),
    'jump-to-other-song': dict(files={'a.mus': b'SONGA\n3\nA1 SONGB Y\nA2 @tag T SONGB x\nA3 SONGB nowhere\n',
                                      'b.mus': OTHER}),
    'other-song-none-end': dict(files={'a.mus': b'SONGA\n3\nA1 SONGB none\nA2 SONGB end\nA3 SONGC A1\n',
                                       'b.mus': OTHER}),
}
