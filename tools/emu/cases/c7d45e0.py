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

Task 260 re-read (0x7D45E0..0x7D5236 against music.cpp), nineteen more sets:
every read loop is fgets, stripCRLF (its leading-space skip is 0x7D479A..
0x7D47F4), the '#' test, then what the line is for; the third pass tokenises
with nextToken inlined (0x7D4F36..0x7D503F) and walks pairs of songs at
0x7D50DB..0x7D519F.  No difference in behaviour.  0x7D498C mallocs the section
names where ours callocs them (a DEVIATION in the source); the tags are
calloc(numSections, 8) at 0x7D49A9 and ours had the two factors swapped (the
same product).  The sets: the old list with empty fields (0x7D460B..0x7D4667
frees them one by one), a missing first file, all files missing, a count shorter
than the table, an empty file, an empty name, a last line without a newline in
each of the three reads, comments between the sections, the file ending inside
the comment loop, three pairs on one line, "@" alone, names cut at seven
characters on the comparing side, a negative section count, a line longer than
the buffer, double spaces between pairs.  The model gained two things for this:
a song of 'songs' may name the pointer fields it lacks ('null'), and an
allocation over 256 MB fails, as it does in a 32-bit process.
Not reached: the multibyte half of the six isspace tests (0x7D47A6 &c.),
a failed malloc in stripWhitespace (0x7D484C, 0x7D4967, 0x7D522D), the frees
of the second pass for a file the first pass opened (0x7D4B7E..0x7D4BC5), and
a pair without a section name, where the original compares NULL with "none"
(0x7D4FD3) and ours stores -1.  Exe blocks 235/276 with the twelve sets,
245/276 over 31.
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

# Task 260: the second round of every loop and the edges of the reads.
# 0x7D460B..0x7D4667 frees the old list entry by entry: the holes are what a
# missing file leaves (list, section and tag empty).
SETS.update({
    'old-list-holes': dict(files={'a.mus': PLAIN}, songs=[
        dict(name='SONGA', sections=['A', 'B'], tags=['', 'TB'], list=[1, 0, 1, -1]),
        dict(name='B', sections=[], tags=[], list=[], null=('section', 'tag', 'file'))]),
    'first-missing': dict(files={'b.mus': PLAIN}, missing=['a.mus']),
    'all-missing': dict(files={}, missing=['a.mus', 'b.mus']),
    'count-short': dict(files={'a.mus': PLAIN, 'b.mus': OTHER}, count=1),
    'empty-file': dict(files={'a.mus': b''}),
    'blank-name': dict(files={'a.mus': b'\n1\nA1\n'}),
    'no-nl-name': dict(files={'a.mus': b'SONGA'}),
    'no-nl-count': dict(files={'a.mus': b'SONGA\n3'}),
    'no-nl-section': dict(files={'a.mus': b'SONGA\n3\nA1\nA2\nA3'}),
    'no-nl-section-pairs': dict(files={'a.mus': b'SONGA\n2\nA1\nA2 @tag end'}),
    'comments-between-sections': dict(files={'a.mus': b'SONGA\n3\nA1\n# c\nA2 @tag T\n  # d\n\t#e\nA3\n'}),
    'eof-in-comments': dict(files={'a.mus': b'SONGA\n2\nA1\n# c\n# d\n'}),
    'three-pairs': dict(files={'a.mus': b'SONGA\n3\nA1 @tag T1 SONGA A2 @foo X\nA2 SONGA A3 SONGA A1 SONGA nowhere\n'
                                     b'A3 @tag none\n', 'b.mus': OTHER}),
    'at-alone': dict(files={'a.mus': b'SONGA\n1\nA1 @\n'}),
    'long-refs': dict(files={'a.mus': b'LONGSONGNAME\n2\nLONGSECTION\nA2\nA1 LONGSON A2\n'
                                   b'A2 LONGSONGNAME A1 LONGSECTION\n'}),
    'negative-count': dict(files={'a.mus': b'SONGA\n-1\nA1\n'}),
    'no-songs-no-old': dict(files={}),
    'long-line': dict(files={'a.mus': b'A' * 300 + b'\n1\nA1\n'}),
    'double-spaces': dict(files={'a.mus': b'SONGA\n3\nA1  SONGA  A2\nA2 @tag end  SONGB  Y\nA3 SONGA  A1  \n',
                                 'b.mus': OTHER}),
})
