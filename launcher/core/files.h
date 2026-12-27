// Files and paths. Inside the launcher a path in text form is UTF-8; on
// Windows every call uses the wide form, so accents and spaces are safe.
#pragma once

#include <cstdint>
#include <cstdio>
#include <filesystem>
#include <functional>
#include <memory>
#include <optional>
#include <string>
#include <vector>

namespace launcher {

namespace stdfs = std::filesystem;

stdfs::path FromUtf8(const std::string& text);
// With the system's own separators.
std::string ToUtf8(const stdfs::path& path);
// With forward slashes.
std::string ToUtf8Generic(const stdfs::path& path);

std::string LowerAscii(std::string text);
bool EqualsNoCase(const std::string& a, const std::string& b);
bool StartsWithNoCase(const std::string& text, const std::string& start);
bool EndsWithNoCase(const std::string& text, const std::string& end);
std::string Trim(const std::string& text);

// The entry of folder with this name, whatever its case. An exact match wins.
std::optional<stdfs::path> FindChild(const stdfs::path& folder, const std::string& name);

// The names in a folder (UTF-8, sorted); empty when it cannot be read.
std::vector<std::string> ListNames(const stdfs::path& folder);

bool IsFile(const stdfs::path& path);
bool IsFolder(const stdfs::path& path);

// Whether inner is outer or lies inside it, links resolved.
bool IsInside(const stdfs::path& inner, const stdfs::path& outer);

struct FileCloser {
    void operator()(std::FILE* file) const { std::fclose(file); }
};
using FilePtr = std::unique_ptr<std::FILE, FileCloser>;

// fopen with a binary mode ("rb", "wb", "ab"); null when it fails.
FilePtr OpenFile(const stdfs::path& path, const char* mode);

// Writes what the file holds in memory to the disk itself.
bool FlushToDisk(std::FILE* file);

// Reads at most limit bytes.
bool ReadWholeFile(const stdfs::path& path, std::string& data, uint64_t limit = 64u * 1024u * 1024u);

// Writes a new file beside path and renames it over path, so that a crash or
// a power cut leaves either the old file or the new one.
bool WriteFileSafely(const stdfs::path& path, const std::string& data);

// Moves a file over another one of the same folder.
bool PutFileInPlace(const stdfs::path& from, const stdfs::path& to);

// Gives a folder another name. A virus scanner may hold a file in it for a
// moment, which is enough for Windows to refuse, so it tries for some seconds.
bool RenameFolder(const stdfs::path& from, const stdfs::path& to, std::error_code& ec);

// Asks the system to write everything under folder to the disk.
void FlushFolder(const stdfs::path& folder, const std::vector<stdfs::path>& files);

// The path in the encoding iwd2r's engine reads (its INI and IWD2_DATA): the
// bytes on Linux and macOS; on Windows the ANSI code page, or the 8.3 name
// when the code page cannot hold it. Nothing when neither works.
std::optional<std::string> ToGamePath(const stdfs::path& path);
stdfs::path FromGamePath(const std::string& text);

// "20261226-153000", local time.
std::string TimeStamp();

// "1.4 GB", "35 MB".
std::string SizeText(uint64_t bytes);

}
