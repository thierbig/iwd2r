#include "platform/mac_screen.h"

#import <AppKit/AppKit.h>

namespace platform::mac_screen {

void Top(double* safe, double* menu)
{
    *safe = 0;
    *menu = 0;
    @autoreleasepool {
        // The first is the one with the menu bar, SDL's primary display.
        NSScreen* const screen = NSScreen.screens.firstObject;
        if (screen == nil)
            return;
        if (@available(macOS 12.0, *))
            *safe = screen.safeAreaInsets.top;
        *menu = NSMaxY(screen.frame) - NSMaxY(screen.visibleFrame);
    }
}

}
