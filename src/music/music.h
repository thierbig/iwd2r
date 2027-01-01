#ifndef MUSIC_MUSIC_H_
#define MUSIC_MUSIC_H_

typedef char*(MusicFileNameMangler)(char* name);

typedef int(MusicCompressQueryFunc)(char* fname);
typedef void(MusicDebugFunc)(char* string);

int musicInit(MusicCompressQueryFunc* compressQuery);
void musicClose();
int musicLoadSongList(char** list, int num);
int musicSetVolume(int volume);
int musicGetSong();
int musicSetPath(const char* path, const char* extension);
int musicForceSection(int song, int section, int position);
void musicFade(int song, int section, int position, int fadeTime);
int musicSetSong(int song, int section, int position);
int musicStop();
int musicForceStop();
int musicGetSection();
int musicGetSectionPlaying();
int musicGetSongPlaying();
int musicGetPosition();
void musicFadeIn(int t);
int musicGetSecondSectionSize();
void musicSetDebugFunc(MusicDebugFunc* func);

// iwd2r: how many silent sections (MX0000A, 40 seconds each) may follow each
// other. A song then starts with its first section that is not silent. The
// default, -1, plays every list as it is written. Read by musicLoadSongList.
void musicSetLongestPause(int sections);
// The name of a section and the one after it in the same song; NULL and -1
// where there is none.
const char* musicGetSectionName(int song, int section);
int musicGetNextSection(int song, int section);

#endif /* MUSIC_MUSIC_H_ */
