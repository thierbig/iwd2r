// Fields shared by the recorder and our engine. Each group appears in two
// places in the dump. Keep the JSON, including unresolved sprites, identical.
#pragma once

#include <cstdint>
#include <string>

namespace platform::state_dump {

// The sprite being created and each game member, in CRE class order.
struct Traits {
    uint8_t gender = 0;
    uint8_t alignment = 0;
    uint8_t classLevels[11] = {};

    std::string Json(bool valid) const
    {
        if (!valid)
            return ", \"gender\": null, \"alignment\": null, \"class_levels\": null";
        std::string levels = "[";
        for (uint8_t level : classLevels)
            levels += (levels.size() > 1 ? ", " : "") + std::to_string(level);
        return ", \"gender\": " + std::to_string(gender) + ", \"alignment\": " + std::to_string(alignment)
            + ", \"class_levels\": " + levels + "]";
    }
};

// Party and non-party sprites. The colour is the raw COLORREF (0x00BBGGRR).
struct Marker {
    int32_t talkingCounter = 0;
    uint32_t color = 0;

    std::string Json(bool valid) const
    {
        if (!valid)
            return ", \"talking_counter\": null, \"marker_color\": null";
        return ", \"talking_counter\": " + std::to_string(talkingCounter) + ", \"marker_color\": " + std::to_string(color);
    }
};

}
