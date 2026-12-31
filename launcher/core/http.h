// Fetching a file from the web with what the system has: WinHTTP on Windows,
// libcurl elsewhere (loaded when it is first needed, so that the launcher
// starts without it). Certificates are checked by both.
#pragma once

#include "launcher/core/job.h"

#include <cstddef>
#include <cstdint>
#include <memory>
#include <string>

namespace launcher {

// Gets the answer as it comes in.
class HttpSink {
public:
    virtual ~HttpSink() = default;
    // Before the first byte. status is 200 for the whole file, 206 for the
    // part from start on, or a refusal. False ends the transfer.
    virtual bool Begin(int status, uint64_t start) = 0;
    virtual bool Write(const char* data, size_t size) = 0;
};

struct HttpEnd {
    int status = 0; // 0 when no server answered
    bool whole = false; // the answer came in to its end
    std::string error; // what the system says about it otherwise
};

class Http {
public:
    virtual ~Http() = default;
    // Asks for the file from this byte on, or for count bytes from there; a
    // server may send the whole file all the same. Follows redirections, ends
    // early when job is asked to stop.
    virtual HttpEnd Get(const std::string& url, uint64_t from, HttpSink& sink, const Job& job, uint64_t count = 0) = 0;
    // Sends a JSON text. Only the answer's status counts; no redirection is
    // followed, no cookie kept, and it takes some seconds at most.
    virtual HttpEnd Post(const std::string& url, const std::string& json, const Job& job) = 0;
};

std::unique_ptr<Http> RealHttp();

}
