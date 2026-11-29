#include "greeter.h"
#include "autoconf.h"

/**
 * @docs
 * Function to return the greeting string based on the configuration.
 * @enddocs
 *
 * @trace Greeting
 * type: impl
 * id: SWIMPL_G-001
 * implements: SWDD_G-100
 */
const char* get_greeting() {
    #if defined(CONFIG_LANG_DE) && CONFIG_LANG_DE == 1
        return "Hallo, Welt!";
    #else
        return "Hello, world!";
    #endif
}
