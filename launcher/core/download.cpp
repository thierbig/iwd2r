#include "launcher/core/download.h"

#include "launcher/core/copy.h"
#include "launcher/core/http.h"

#include <algorithm>
#include <cerrno>
#include <chrono>
#include <cstring>
#include <thread>

namespace launcher {

namespace {

    // Writes what comes in to the .part file.
    class PartFile : public HttpSink {
    public:
        // At most this many bytes are taken; the job counts up to expected.
        PartFile(stdfs::path path, uint64_t most, uint64_t expected, Job& job)
            : m_path(std::move(path))
            , m_most(most)
            , m_expected(expected)
            , m_job(job)
        {
            std::error_code ec;
            m_have = stdfs::file_size(m_path, ec);
            if (ec)
                m_have = 0;
        }

        uint64_t Have() const { return m_have; }
        // The server's file is another one: longer, or without the part
        // that is missing here.
        bool Different() const { return m_different; }
        int WriteError() const { return m_error; }
        int Refusal() const { return m_refusal; }

        void StartOver()
        {
            m_file.reset();
            std::error_code ec;
            stdfs::remove(m_path, ec);
            m_have = 0;
            m_different = false;
            m_job.Reach(0);
        }

        bool Begin(int status, uint64_t start) override
        {
            m_refusal = 0;
            if (status == 416) {
                m_different = true;
                return false;
            }
            if (status != 200 && status != 206) {
                m_refusal = status;
                return false;
            }
            // Without the part we asked for the whole file comes again.
            const uint64_t from = status == 206 ? start : 0;
            if (from != 0 && from != m_have) {
                m_different = true;
                return false;
            }
            m_have = from;
            m_job.Reach(std::min(m_have, m_expected));
            m_file = OpenFile(m_path, from == 0 ? "wb" : "ab");
            if (!m_file)
                m_error = errno != 0 ? errno : EIO;
            return m_file != nullptr;
        }

        bool Write(const char* data, size_t size) override
        {
            if (size > m_most - m_have) {
                m_different = true;
                return false;
            }
            errno = 0;
            if (std::fwrite(data, 1, size, m_file.get()) != size) {
                m_error = errno != 0 ? errno : EIO;
                return false;
            }
            m_have += size;
            m_job.Reach(std::min(m_have, m_expected));
            return true;
        }

        // What the transfer left in memory goes to the file.
        void Close()
        {
            errno = 0;
            if (m_file && m_error == 0 && !FlushToDisk(m_file.get()))
                m_error = errno != 0 ? errno : EIO;
            m_file.reset();
        }

    private:
        stdfs::path m_path;
        uint64_t m_most;
        uint64_t m_expected;
        Job& m_job;
        FilePtr m_file;
        uint64_t m_have = 0;
        bool m_different = false;
        int m_error = 0;
        int m_refusal = 0;
    };

    void Wait(const Job& job, int milliseconds)
    {
        const auto end = std::chrono::steady_clock::now() + std::chrono::milliseconds(milliseconds);
        while (!job.Stopping() && std::chrono::steady_clock::now() < end)
            std::this_thread::sleep_for(std::chrono::milliseconds(20));
    }

}

Result Fetch(const Download& download, const stdfs::path& folder, System& system, Job& job)
{
    const stdfs::path target = folder / FromUtf8(download.file);
    const Result stopped { Code::Stopped, "Stopped. It goes on where it was when you start it again." };
    std::error_code ec;
    std::string hash;
    if (IsFile(target)) {
        job.Begin("Checking the download of " + download.name, download.size);
        if (stdfs::file_size(target, ec) == download.size && HashFile(target, hash, &job) && hash == download.sha256)
            return {};
        if (!job.Stopping() && download.sameContent && download.sameContent(target, job))
            return {};
        if (job.Stopping())
            return stopped;
        stdfs::remove(target, ec); // damaged since
    }

    stdfs::create_directories(folder, ec);
    stdfs::path part = target;
    part += ".part";
    job.Begin("Downloading " + download.name + " from " + download.page, download.size);
    // Packed in another way, or not at all, it may be larger.
    const uint64_t most = download.sameContent ? download.size * 4 + (1u << 20) : download.size;
    PartFile file(part, most, download.size, job);
    if (file.Have() > most)
        file.StartOver();
    job.Reach(std::min(file.Have(), download.size));
    const uint64_t room = system.FreeSpace(folder);
    const uint64_t missing = download.size - std::min(file.Have(), download.size);
    if (room < missing)
        return { Code::NoSpace, "Not enough room on this disk for the download of " + download.name + ": " + SizeText(missing) + " are needed, " + SizeText(room) + " are free." };

    const Result refused { Code::Refused, "The file from " + download.page + " isn't the one this launcher knows, so it wasn't used. A newer launcher may know it." };
    const std::string later = " Try again later: the download goes on where it stopped.";
    // An older part may be of another file. Then once more from the start.
    bool fresh = file.Have() == 0;
    uint64_t best = file.Have();
    int idle = 0; // tries in a row that brought nothing
    while (true) {
        std::string trouble;
        bool ended = false; // the server sent all it has
        if (file.Have() != download.size) {
            const HttpEnd end = system.Web().Get(download.url, file.Have(), file, job);
            file.Close();
            if (file.WriteError() == ENOSPC)
                return { Code::NoSpace, "The disk is full. Make some room and start again: the download goes on where it stopped." };
            if (file.WriteError() != 0)
                return { Code::WriteFailed, "Can't write " + ToUtf8(part) + " (" + std::strerror(file.WriteError()) + ")." };
            if (job.Stopping())
                return stopped;
            ended = end.whole && file.Refusal() == 0 && !file.Different();
            trouble = file.Refusal() != 0 ? "the server answered " + std::to_string(file.Refusal()) : end.error;
        }
        if (file.Have() == download.size && !file.Different()) {
            job.Begin("Checking the download of " + download.name, download.size);
            if (HashFile(part, hash, &job) && hash == download.sha256) {
                if (!PutFileInPlace(part, target))
                    return { Code::WriteFailed, "Can't write " + ToUtf8(target) + "." };
                return {};
            }
            if (job.Stopping())
                return stopped;
        }
        const bool other = ended && file.Have() != download.size;
        if (download.sameContent && !file.Different() && (other || file.Have() == download.size)) {
            if (download.sameContent(part, job)) {
                if (!PutFileInPlace(part, target))
                    return { Code::WriteFailed, "Can't write " + ToUtf8(target) + "." };
                return {};
            }
            if (job.Stopping())
                return stopped;
        }
        if (file.Have() == download.size || file.Different() || (download.sameContent && other)) {
            job.Begin("Downloading " + download.name + " from " + download.page, download.size);
            file.StartOver();
            if (fresh)
                return refused;
            fresh = true;
            best = 0;
            continue;
        }
        idle = file.Have() > best ? 0 : idle + 1;
        best = std::max(best, file.Have());
        if (idle >= 3)
            return { Code::NoNetwork, "Can't download " + download.name + " from " + download.page + (trouble.empty() ? std::string(": the connection broke off.") : ": " + trouble + ".") + later };
        Wait(job, idle == 0 ? 300 : idle * 1000);
        if (job.Stopping())
            return stopped;
    }
}

}
