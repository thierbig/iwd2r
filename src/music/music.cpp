#include "music/music.h"

#include <limits.h>
#include <stdarg.h>

#include <algorithm>

#include "music/audio.h"
#include "music/sectionsize.h"
#include "music/sound.h"

typedef struct JumpList {
    char name[8];
    char* fileName;
    signed char* list;
    char (*tag)[8];
    char (*section)[8];
    int numSections;
} JumpList;

static char* defaultNameMangler(char* name);
static void deleteSound(void* userData, int action);
static void musicShutdown();
static int musicSoundOpen(char* fname, int mode);
static int musicSoundClose(int fd);
static size_t musicSoundWrite(int fd, void* buf, size_t size);
static size_t musicSoundRead(int fd, void* buf, size_t size);
static int musicSoundSeek(int fd, long offset, int origin);
static long musicSoundTell(int fd);
static long musicSoundFilesize(int fd);

static int internalMusicPlay(int song, int section, int position);
static int forceSong(int song, int section, int position);
static int setupNewSong();
static char* sectionEntry(int song, int section);
static char* getSectionName(char* song, char* section);
static int openSectionFile(char* fileName);
static void freeJumpList(JumpList* jumpList, int numSongs);
static void stripCRLF(char* string);
static void stripWhitespace(char* string);
static void fixTabs(char* string);
static char* nextToken(char* string);
static int findSong(const char* name);
static int findSongSection(int song, const char* name);
static void shortenPauses(int song);

// 0x8BE274
static int fadeSong = -3;

// 0x8BE278
static int nextSong = -1;

// 0x8BE27C
static int nextSection = -1;

// 0x8BE280
static int nextPosition = -1;

// 0x8BE284
static unsigned short currentMusicVolume = VOLUME_MAX;

// 0x8BE288
static MusicFileNameMangler* nameMangler = defaultNameMangler;

// 0x8BE28C
static char defaultMusicExtension[16] = "acm";

// 0xA0E1C4
static int currentSection;

// 0xA0E1C8
static int musicInited;

// 0xA0E1D0
static int dword_A0E1D0;

// 0xA0E1D4
static int enabled;

// 0xA0E1D8
static int currentSong;

// 0xA0E1DC
static int fadePosition;

// 0xA0E1E0
static int numSongs;

// 0xA0E1E4
static Sound* songSound;

// 0xA0E1E8
static JumpList* jumpList;

// 0xA0E1EC
static char* currentSectionName;

// 0xA0E1F0
static char defaultMusicPath[256];

// 0xA0E3F0
static int dword_A0E3F0;

// 0xA0E3F4
static int currentSectionFile;

// 0xA0E3F8
static char* currentSongName;

// 0xA0E3FC
static int fadeSection;

// 0xA0E400
static int gSecondSectionSize;

// 0xA0E404
static MusicDebugFunc* outputFunc;

// iwd2r: see musicSetLongestPause.
static int longestPause = -1;

// 0x7D1600
char* defaultNameMangler(char* name)
{
    return name;
}

// 0x07D42B0
int musicInit(MusicCompressQueryFunc* compressQuery)
{
    audioInit(compressQuery);
    musicInited = 1;
    enabled = 1;
    dword_A0E3F0 = 0;
    dword_A0E1D0 = 0x7FFF;
    currentSong = -1;
    return 0;
}

// 0x7D42F0
void deleteSound(void* userData, int action)
{
    switch (action) {
    case 1:
        *((Sound**)userData) = NULL;
        currentSongName = NULL;
        currentSectionName = NULL;
        dword_A0E1D0 = 0;
        currentSong = -1;
        break;
    case 0x4000:
        if (fadeSong >= 0) {
            // NOTE: Uninline.
            musicForceSection(fadeSong, fadeSection, fadePosition);
            soundVolume(songSound, currentMusicVolume);
        } else if (fadeSong == -1) {
            // NOTE: Uninline.
            musicForceStop();
        }
        break;
    case 0x8000:
        if (fadeSong >= 0) {
            // NOTE: Uninline.
            musicForceSection(fadeSong, fadeSection, fadePosition);
            // exe 0x7d4440-0x7d4452 restores the music volume after the
            // forced song, same as the 0x4000 fast path; the & 0xffff there
            // is dead because musicSetVolume stores a 16-bit value.
            soundVolume(songSound, currentMusicVolume);
        } else if (nextSong >= 0 && nextSection >= 0 && nextPosition >= 0) {
            // NOTE: Uninline.
            musicForceSection(nextSong, nextSection, nextPosition);

            soundVolume(songSound, currentMusicVolume);

            // NOTE: Uninline.
            musicFadeIn(5000);

            nextSection = -1;
            nextPosition = -1;
        } else {
            currentSong = -1;
        }
        break;
    }

    fadeSong = -3;
}

// 0x7D4510
void musicClose()
{
    if (musicInited) {
        musicInited = 0;

        // NOTE: Uninline.
        musicShutdown();

        if (jumpList != NULL) {
            // NOTE: Uninline.
            freeJumpList(jumpList, numSongs);
            jumpList = NULL;
        }

        audioClose();
    }
}

// NOTE: Inlined in `musicClose`.
void musicShutdown()
{
    if (songSound != NULL) {
        soundDelete(songSound);
        songSound = NULL;
    }

    if (currentSectionFile != NULL) {
        audioCloseFile(currentSectionFile);
        currentSectionFile = NULL;
    }

    musicInited = 0;
}

// 0x7D45E0
int musicLoadSongList(char** list, int num)
{
    char buf[256];

    if (!musicInited) {
        return 1;
    }

    if (jumpList != NULL) {
        freeJumpList(jumpList, numSongs);
    }

    jumpList = (JumpList*)calloc(num + 1, sizeof(JumpList));
    int* v1 = (int*)malloc(sizeof(int) * num);

    currentSong = -1;
    currentSection = 0;
    nextSong = 0;
    nextPosition = -1;
    nextSection = -1;

    for (int index = 0; index < num; index++) {
        jumpList[index].fileName = strdup(list[index]);

        FILE* stream = audioOpenPtr(nameMangler(jumpList[index].fileName), "r");
        if (stream != NULL) {
            v1[index] = 1;

            do {
                buf[0] = '\0';
                audioGetStrPtr(buf, sizeof(buf) - 1, stream);

                // NOTE: Uninline.
                stripCRLF(buf);
            } while (buf[0] == '#');

            // NOTE: Uninline.
            stripWhitespace(buf);

            strncpy(jumpList[index].name, buf, 7);

            do {
                buf[0] = '\0';
                audioGetStrPtr(buf, sizeof(buf) - 1, stream);

                // NOTE: Uninline.
                stripCRLF(buf);
            } while (buf[0] == '#');

            // NOTE: Uninline.
            stripWhitespace(buf);

            jumpList[index].numSections = atoi(buf);

            if (jumpList[index].numSections != 0) {
                // DEVIATION: 0x7d498c..0x7d499b mallocs the section names, so the
                // eighth byte of a seven-character name is whatever malloc left;
                // ours zeroes the array.
                jumpList[index].section = (char(*)[8])calloc(8, jumpList[index].numSections);
                jumpList[index].tag = (char(*)[8])calloc(jumpList[index].numSections, 8);
            } else {
                jumpList[index].section = NULL;
                jumpList[index].tag = NULL;
            }

            for (int section = 0; section < jumpList[index].numSections; section++) {
                do {
                    buf[0] = '\0';
                    audioGetStrPtr(buf, sizeof(buf) - 1, stream);

                    // NOTE: Uninline.
                    stripCRLF(buf);
                } while (buf[0] == '#');

                if (buf[0] == '\0') {
                    break;
                }

                // NOTE: Uninline.
                fixTabs(buf);

                // NOTE: Uninline.
                nextToken(buf);

                strncpy(jumpList[index].section[section], buf, 7);
            }

            audioClosePtr(stream);
        } else {
            v1[index] = 0;
        }
    }

    for (int index = 0; index < num; index++) {
        if (v1[index] == 0) {
            if (jumpList[index].list != NULL) {
                free(jumpList[index].list);
                jumpList[index].list = NULL;
            }

            if (jumpList[index].section != NULL) {
                free(jumpList[index].section);
                jumpList[index].section = NULL;
            }

            if (jumpList[index].tag != NULL) {
                free(jumpList[index].tag);
                jumpList[index].tag = NULL;
            }
        }
    }

    numSongs = num;
    if (numSongs != 0) {
        for (int index = 0; index < num; index++) {
            FILE* stream = audioOpenPtr(nameMangler(jumpList[index].fileName), "r");
            if (stream != NULL) {
                // Skip name.
                do {
                    buf[0] = '\0';
                    audioGetStrPtr(buf, sizeof(buf) - 1, stream);

                    // NOTE: Uninline.
                    stripCRLF(buf);
                } while (buf[0] == '#');

                // Skip number of sections.
                do {
                    buf[0] = '\0';
                    audioGetStrPtr(buf, sizeof(buf) - 1, stream);

                    // NOTE: Uninline.
                    stripCRLF(buf);
                } while (buf[0] == '#');

                if (jumpList[index].numSections != 0) {
                    jumpList[index].list = (signed char*)malloc(numSongs * jumpList[index].numSections);

                    for (int k = 0; k < numSongs * jumpList[index].numSections; k++) {
                        jumpList[index].list[k] = -1;
                    }

                    for (int section = 0; section < jumpList[index].numSections; section++) {
                        do {
                            buf[0] = '\0';
                            audioGetStrPtr(buf, sizeof(buf) - 1, stream);

                            // NOTE: Uninline.
                            stripCRLF(buf);
                        } while (buf[0] == '#');

                        if (buf[0] == '\0') {
                            break;
                        }

                        // NOTE: Uninline.
                        fixTabs(buf);

                        // NOTE: Uninline.
                        char* token = nextToken(buf);

                        if (section == jumpList[index].numSections - 1) {
                            jumpList[index].list[section * numSongs + index] = 0;
                        } else {
                            jumpList[index].list[section * numSongs + index] = section + 1;
                        }

                        while (token != NULL) {
                            // NOTE: Uninline.
                            char* tokenValue = nextToken(token);

                            // NOTE: Uninline.
                            char* next = nextToken(tokenValue);

                            if (token[0] == '@') {
                                // iwd2r: the original copies without a limit, and
                                // from NULL when the line ends at "@tag".
                                if (strcmpi(token + 1, "tag") == 0 && tokenValue != NULL) {
                                    strncpy(jumpList[index].tag[section], tokenValue, 7);

                                    if (strcmpi(tokenValue, "end") == 0) {
                                        jumpList[index].list[section * numSongs + index] = -1;
                                    }
                                }
                            } else {
                                // NOTE: Uninline.
                                int songRef = findSong(token);
                                if (songRef != -1) {
                                    // exe 0x7D5122..0x7D519F, the column is the
                                    // named song, and the section name is what
                                    // may be "none" or "end".
                                    if (tokenValue != NULL && strcmpi(tokenValue, "none") != 0 && strcmpi(tokenValue, "end") != 0) {
                                        // NOTE: Uninline.
                                        jumpList[index].list[section * numSongs + songRef] = findSongSection(songRef, tokenValue);
                                    } else {
                                        jumpList[index].list[section * numSongs + songRef] = -1;
                                    }
                                }
                            }

                            token = next;
                        }
                    }
                }

                audioClosePtr(stream);
            }
        }
    } else {
        if (jumpList != NULL) {
            free(jumpList);
            jumpList = NULL;
        }
        numSongs = 0;
    }

    if (v1 != NULL) {
        free(v1);
    }

    if (longestPause >= 0) {
        for (int index = 0; index < numSongs; index++) {
            shortenPauses(index);
        }
    }

    return 0;
}

// iwd2r: the original's lists for thirteen areas' songs are mostly silence: the
// docks of Targos wait 4 minutes, play 1:45 and wait 8:40. The song's sections
// turn round until the first is not silent, and the last silent one allowed
// goes on to the next that is not. No section is taken out, so a position the
// game remembers stays valid.
void shortenPauses(int song)
{
    JumpList& jump = jumpList[song];
    const int count = jump.numSections;
    if (jump.section == NULL || jump.list == NULL || jump.tag == NULL) {
        return;
    }

    auto silent = [&](int section) { return strnicmp(jump.section[section], "MX0000", 6) == 0; };
    int first = 0;
    while (first < count && silent(first)) {
        first++;
    }
    if (first == count) {
        return;
    }

    if (first != 0) {
        // Who names a section of this song, this song too, finds it again.
        for (int index = 0; index < numSongs; index++) {
            for (int section = 0; jumpList[index].list != NULL && section < jumpList[index].numSections; section++) {
                signed char& next = jumpList[index].list[section * numSongs + song];
                if (next >= 0) {
                    next = static_cast<signed char>((next - first + count) % count);
                }
            }
        }
        for (char* names : { jump.section[0], jump.tag[0] }) {
            std::rotate(names, names + first * 8, names + count * 8);
        }
        std::rotate(jump.list, jump.list + first * numSongs, jump.list + count * numSongs);
    }

    int pause = 0;
    for (int section = 0; section < count; section++) {
        pause = silent(section) ? pause + 1 : 0;
        signed char& next = jump.list[section * numSongs + song];
        // Section 0 is not silent, so this ends. A section that ends the song
        // is never passed over.
        while (next >= 0 && pause >= longestPause && silent(next) && jump.list[next * numSongs + song] >= 0) {
            next = static_cast<signed char>((next + 1) % count);
        }
    }
}

// 0x7D5240
int musicSoundOpen(char* fname, int mode)
{
    return 0x18181818;
}

// 0x7D5250
int musicSoundClose(int fd)
{
    return 0;
}

// 0x7D5250
size_t musicSoundWrite(int fd, void* buf, size_t size)
{
    return 0;
}

// 0x7D5260
size_t musicSoundRead(int fd, void* buf, size_t size)
{
    gSecondSectionSize = 0;

    if (currentSection == -2) {
        memset(buf, 0, size);
        return size + 1;
    }

    if (currentSectionFile == 0) {
        // DEVIATION: with no current song (-1, set when a song sound is
        // deleted or done) the exe reads the entry before the list.
        if (currentSong < 0 || jumpList[currentSong].list == NULL) {
            return 0;
        }

        // NOTE: Uninline.
        char* fileName = getSectionName(jumpList[currentSong].name, sectionEntry(currentSong, currentSection));

        // NOTE: Uninline.
        currentSectionFile = openSectionFile(fileName);

        if (currentSectionFile == 0) {
            memset(buf, 0, size);
            return size;
        }

        currentSongName = jumpList[currentSong].name;
        currentSectionName = sectionEntry(currentSong, currentSection);
    }

    size_t bytesRead = audioRead(currentSectionFile, buf, size);
    if (bytesRead == size) {
        return bytesRead;
    }

    audioCloseFile(currentSectionFile);
    currentSectionFile = 0;

    // DEVIATION: as above, no current song.
    if (currentSong < 0 || jumpList[currentSong].list == NULL) {
        return bytesRead;
    }

    int v1 = 0;
    if (currentSection == -1) {
        currentSection = nextSection >= 0 ? nextSection : 0;
        currentSong = nextSong;
        v1 = 1;
    } else if (nextSong == numSongs || jumpList[currentSong].list[currentSection * numSongs + nextSong] == -1) {
        // exe 0x7d549a/0x7d54a5: an entry with no tag pointer takes the
        // plain list path (0x7d5677) instead of dereferencing it.
        if (jumpList[currentSong].tag != NULL && jumpList[currentSong].tag[currentSection][0] != '\0') {
            char* fileName = getSectionName(jumpList[currentSong].name, jumpList[currentSong].tag[currentSection]);
            if (stricmp(jumpList[currentSong].tag[currentSection], "none") == 0) {
                currentSong = nextSong;
                currentSection = 0;
            } else if (stricmp(jumpList[currentSong].tag[currentSection], "end") == 0) {
                currentSong = numSongs;
                currentSection = -2;
                memset((unsigned char*)buf + bytesRead, 0, size - bytesRead);
                return bytesRead;
            } else {
                currentSectionName = fileName;

                currentSong = nextSong;
                currentSection = -1;

                // NOTE: Uninline.
                currentSectionFile = openSectionFile(fileName);

                gSecondSectionSize = audioRead(currentSectionFile, (unsigned char*)buf + bytesRead, size - bytesRead);
                return bytesRead + gSecondSectionSize;
            }
        } else {
            currentSection = jumpList[currentSong].list[currentSection * numSongs + currentSong];
        }
    } else {
        // exe 0x7d548e jne 0x7d56a0, then 0x7d56a2/0x7d56ae: the list byte
        // is the queued jump target — apply it together with the song
        // change. Ours kept the old section, so the current section
        // repeated instead of jumping.
        currentSection = jumpList[currentSong].list[currentSection * numSongs + nextSong];
        currentSong = nextSong;
    }

    // NOTE: Uninline.
    char* fileName = getSectionName(jumpList[currentSong].name, sectionEntry(currentSong, currentSection));

    // NOTE: Uninline.
    currentSectionFile = openSectionFile(fileName);

    currentSongName = jumpList[currentSong].name;
    currentSectionName = sectionEntry(currentSong, currentSection);

    if (v1 && nextPosition >= 0) {
        if (currentSectionFile != 0) {
            audioSeek(currentSectionFile, nextPosition - nextPosition % songSound->dataSize, 0);
        }

        // exe 0x7D5805..0x7D5819, only what follows the bytes just read
        memset((unsigned char*)buf + bytesRead, 0, size - bytesRead);
        currentSection = -2;
        return size;
    }

    gSecondSectionSize = audioRead(currentSectionFile, (unsigned char*)buf + bytesRead, size - bytesRead);
    return bytesRead + gSecondSectionSize;
}

// 0x7D5830
int musicSoundSeek(int fd, long offset, int origin)
{
    if (currentSectionFile != NULL) {
        audioSeek(currentSectionFile, offset, 0);
    }

    return 0;
}

// 0x7D5250
long musicSoundTell(int fd)
{
    return 0;
}

// 0x7D5850
long musicSoundFilesize(int fd)
{
    return INT_MAX;
}

// 0x7D5860
void musicFade(int song, int section, int position, int fadeTime)
{
    if (songSound != NULL) {
        fadeSong = song;
        fadeSection = section;
        fadePosition = position;
        soundFadePause(songSound, fadeTime, 0);
    } else {
        // exe 0x7d5898-0x7d58af: with no song sound loaded, musicFade falls
        // back to forceSong(song, section, position) instead of doing nothing.
        forceSong(song, section, position);
    }
}

// 0x7D58B0
int musicSetSong(int song, int section, int position)
{
    if (!musicInited) {
        return 1;
    }

    nextSong = song;
    nextSection = section;
    nextPosition = position;

    if (song < 0) {
        nextSong = 0;
        nextSection = -1;
        nextPosition = -1;
        song = 0;
    }

    if (song > numSongs) {
        nextSong = numSongs;
        nextSection = -1;
        nextPosition = -1;
        song = numSongs;
    }

    if (songSound == NULL) {
        // NOTE: Uninline.
        internalMusicPlay(song, 0, 0);
    }

    return 0;
}

// 0x7D5A30
int musicStop()
{
    // NOTE: Uninline.
    return musicSetSong(numSongs, 0, 0);
}

// 0x7D5BB0
int musicForceStop()
{
    if (!musicInited) {
        return 1;
    }

    if (songSound == NULL) {
        return 3;
    }

    if (currentSectionFile != NULL) {
        audioCloseFile(currentSectionFile);
        currentSectionFile = 0;
    }

    fadeSong = -3;
    soundDelete(songSound);
    currentSong = -1;
    currentSection = 0;
    nextSong = 0;
    nextPosition = -1;
    nextSection = -1;
    songSound = NULL;
    musicInited = 1;
    dword_A0E1D0 = 0x7FFF;

    return 0;
}

// 0x7D5C40
int musicSetVolume(int volume)
{
    currentMusicVolume = volume;

    if (songSound != NULL) {
        soundVolume(songSound, currentMusicVolume);
    }

    return 0;
}

// 0x7D5C70
int musicGetSong()
{
    return currentSong;
}

// 0x7D5C80
int musicSetPath(const char* path, const char* extension)
{
    strcpy(defaultMusicPath, path);

    size_t length = strlen(defaultMusicPath);
    // exe 0x7d5cca-0x7d5cce: cmp al,0x5c (backslash) then cmp al,0x2f (slash).
    if (length == 0 || (defaultMusicPath[length - 1] != '\\' && defaultMusicPath[length - 1] != '/')) {
        strcpy(&(defaultMusicPath[length]), "/");
    }

    strcpy(defaultMusicExtension, extension);

    return 0;
}

// 0x7D5D00
int forceSong(int song, int section, int position)
{
    gSecondSectionSize = 0;
    fadeSong = -3;

    if (!musicInited) {
        return 1;
    }

    if (song < 0 || song >= numSongs) {
        return 5;
    }

    if (songSound == NULL) {
        // NOTE: Uninline.
        return internalMusicPlay(song, section, position);
    }

    currentSong = song;
    currentSection = section;

    nextSong = song;
    nextPosition = -1;
    // exe 0x7d5e6a-0x7d5e73: or ecx,0xffffffff covers BOTH nextPosition and
    // nextSection — the queued section is "none", not section 1.
    nextSection = -1;

    fadeSong = -3;

    if (currentSectionFile != NULL) {
        audioCloseFile(currentSectionFile);
        currentSectionFile = 0;
    }

    // NOTE: Uninline.
    char* fileName = getSectionName(jumpList[currentSong].name, sectionEntry(currentSong, currentSection));

    // NOTE: Uninline.
    currentSectionFile = openSectionFile(fileName);

    if (currentSectionFile == NULL) {
        // exe 0x7d5f8d-0x7d5f96: open failure (or NULL section name,
        // 0x7d5ec9 -> 0x7d5f57) jumps to 0x7d60cb and returns 5, not 0.
        return 5;
    }

    currentSongName = jumpList[currentSong].name;
    currentSectionName = sectionEntry(currentSong, currentSection);

    // NOTE: Uninline.
    return internalMusicPlay(song, section, position);
}

// 0x7D60E0
int musicForceSection(int song, int section, int position)
{
    return forceSong(song, section, position);
}

// 0x7D6100
int musicGetSection()
{
    return currentSection;
}

// 0x7D6110
int musicGetSectionPlaying()
{
    if (songSound == NULL) {
        return -1;
    }

    int pos = soundGetDirectSoundBufferPosition(songSound);
    return sectionsizeGetSection(songSound->sectionsizes, pos);
}

// 0x7D6140
int musicGetSongPlaying()
{
    if (songSound == NULL) {
        return -1;
    }

    int pos = soundGetDirectSoundBufferPosition(songSound);
    return sectionsizeGetSong(songSound->sectionsizes, pos);
}

// 0x7D6170
int musicGetPosition()
{
    if (songSound == NULL) {
        // exe 0x7d6177 jumps to 0x7d6195 (xor eax,eax) when songSound is NULL,
        // unlike the sibling getters 0x7D6110/0x7D6140 which return -1.
        return 0;
    }

    int pos = soundGetDirectSoundBufferPosition(songSound);
    return sectionsizeGetSectionOffset(songSound->sectionsizes, pos);
}

// 0x7D61A0
void musicFadeIn(int t)
{
    if (songSound == NULL) {
        return;
    }

    soundVolume(songSound, 0);
    soundFadeContinue(songSound, t, currentMusicVolume);
    fadeSong = -2;
}

// 0x7D61E0
int musicGetSecondSectionSize()
{
    return gSecondSectionSize;
}

// 0x7D61F0
void musicDebug(const char* format, ...)
{
    va_list args;
    va_start(args, format);

    char buffer[512];
    vsprintf(buffer, format, args);

    if (outputFunc != NULL) {
        outputFunc(buffer);
    }

    va_end(args);
}

// 0x7D6230
void musicSetDebugFunc(MusicDebugFunc* func)
{
    outputFunc = func;
}

// NOTE: Inlined.
int internalMusicPlay(int song, int section, int position)
{
    gSecondSectionSize = 0;

    // NOTE: Uninline.
    int rc = setupNewSong();
    if (rc != 0) {
        return rc;
    }

    nextSong = song;

    currentSong = song;
    currentSection = section;

    if (soundLoad(songSound, "empty") == SOUND_NO_ERROR) {
        soundVolume(songSound, currentMusicVolume);
        soundPlayFromPosition(songSound, position);
    } else {
        soundDelete(songSound);
    }

    return 0;
}

// NOTE: Inlined.
int setupNewSong()
{
    if (!musicInited) {
        return 1;
    }

    if (jumpList == NULL) {
        return 2;
    }

    if (!enabled) {
        return 5;
    }

    // exe forceSong's second inline (0x7d5ffc-0x7d6014) frees the previous
    // song sound once the guards pass, before allocating the replacement,
    // and clears dword_A0E1D0 with it. Only live through forceSong's
    // songSound != NULL switch path: musicSetSong/musicStop only reach this
    // with songSound == NULL and their inlines have no such block.
    if (songSound != NULL) {
        soundDelete(songSound);
        songSound = NULL;
        dword_A0E1D0 = 0;
    }

    songSound = soundAllocate(SOUND_TYPE_STREAMING | SOUND_TYPE_FIRE_AND_FORGET | SOUND_TYPE_0x20, SOUND_16BIT | SOUND_CTRL_VOLUME);
    if (songSound == NULL) {
        return 5;
    }

    soundSetChannel(songSound, 3);
    soundSetBuffers(songSound, 8, 0x8000);
    soundSetFileIO(songSound,
        musicSoundOpen,
        musicSoundClose,
        musicSoundRead,
        musicSoundWrite,
        musicSoundSeek,
        musicSoundTell,
        musicSoundFilesize);
    soundSetCallback(songSound, deleteSound, &songSound);

    return 0;
}

// Section -1 is a real state (a tag is playing, or a jump named a section the
// song does not have) and the original then reads 8 bytes before the list. NULL
// makes the open fail quietly instead.
char* sectionEntry(int song, int section)
{
    if (song < 0 || song >= numSongs || section < 0 || section >= jumpList[song].numSections
        || jumpList[song].section == NULL) {
        return NULL;
    }
    return jumpList[song].section[section];
}

void musicSetLongestPause(int sections)
{
    longestPause = sections;
}

const char* musicGetSectionName(int song, int section)
{
    return sectionEntry(song, section);
}

int musicGetNextSection(int song, int section)
{
    return sectionEntry(song, section) == NULL || jumpList[song].list == NULL ? -1 : jumpList[song].list[section * numSongs + song];
}

// NOTE: Inlined.
char* getSectionName(char* song, char* section)
{
    // 0xA0E2F0
    static char buf[256];

    if (section == NULL) {
        // Every exe inline checks the section pointer before touching buf
        // (forceSong 0x7d5ec9 -> 0x7d5f57; musicSoundRead 0x7d52db ->
        // 0x7d536b and 0x7d56c5 -> 0x7d5755) and lets the NULL flow into
        // openSectionFile(NULL) -> musicDebug + 0. Returning the stale buf
        // here would instead reopen whatever path a previous call left in
        // it.
        return NULL;
    }

    if (strnicmp(section, "SPC", 3) == 0) {
        sprintf(buf,
            "%s%s.%s",
            defaultMusicPath,
            section,
            defaultMusicExtension);
    } else if (strnicmp(section, "MX0000A", 7) == 0) {
        sprintf(buf,
            "%sMX0000/MX0000A.ACM",
            defaultMusicPath);
    } else {
        sprintf(buf,
            "%s%s/%s%s.%s",
            defaultMusicPath,
            song,
            song,
            section,
            defaultMusicExtension);
    }

    return buf;
}

// NOTE: Inlined.
int openSectionFile(char* fileName)
{
    if (fileName == NULL) {
        musicDebug("NULL filename passed to openSectionFile()\n");
        return 0;
    }

    int fd = audioOpen(nameMangler(fileName), 0x8000);
    if (fd == -1) {
        return 0;
    }

    return fd;
}

// NOTE: Inlined.
void freeJumpList(JumpList* jumpList, int numSongs)
{
    if (jumpList == NULL) {
        return;
    }

    for (int index = 0; index < numSongs; index++) {
        if (jumpList[index].list != NULL) {
            free(jumpList[index].list);
            jumpList[index].list = NULL;
        }

        if (jumpList[index].section != NULL) {
            free(jumpList[index].section);
            jumpList[index].section = NULL;
        }

        if (jumpList[index].tag != NULL) {
            free(jumpList[index].tag);
            jumpList[index].tag = NULL;
        }

        if (jumpList[index].fileName != NULL) {
            free(jumpList[index].fileName);
            jumpList[index].fileName = NULL;
        }
    }

    free(jumpList);
}

// NOTE: Inlined.
void stripCRLF(char* string)
{
    char* pch;

    pch = strchr(string, '\n');
    if (pch != NULL) {
        *pch = '\0';
    }

    pch = strchr(string, '\r');
    if (pch != NULL) {
        *pch = '\0';
    }

    pch = string;
    while (isspace(*pch)) {
        pch++;
    }

    if (pch != string) {
        memmove(string, pch, strlen(pch) + 1);
    }
}

// NOTE: Inlined.
void stripWhitespace(char* string)
{
    char* temp = (char*)malloc(256);
    if (temp != NULL) {
        temp[0] = '\0';

        char* dest = temp;
        for (int index = 0; index < 256; index++) {
            if (string[index] != '\t' && string[index] != ' ') {
                *dest++ = string[index];
            }
        }

        memcpy(string, temp, 256);
        free(temp);
    }
}

// NOTE: Inlined.
void fixTabs(char* string)
{
    for (int index = 0; index < 256; index++) {
        if (string[index] == '\n' || string[index] == '\0') {
            break;
        }

        if (string[index] == '\t') {
            string[index] = ' ';
        }
    }
}

// NOTE: Inlined.
char* nextToken(char* string)
{
    if (string == NULL) {
        return NULL;
    }

    char* pch = strchr(string, ' ');
    if (pch == NULL) {
        return NULL;
    }

    *pch = '\0';

    do {
        pch++;
    } while (*pch == ' ');

    if (*pch == '\0') {
        return NULL;
    }

    return pch;
}

// NOTE: Inlined.
int findSong(const char* name)
{
    for (int index = 0; index < numSongs; index++) {
        if (strcmpi(jumpList[index].name, name) == 0) {
            return index;
        }
    }

    return -1;
}

// NOTE: Inlined.
int findSongSection(int song, const char* name)
{
    for (int index = 0; index < jumpList[song].numSections; index++) {
        if (strcmpi(jumpList[song].section[index], name) == 0) {
            return index;
        }
    }

    return -1;
}
