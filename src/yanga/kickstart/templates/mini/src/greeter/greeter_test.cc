#include <gtest/gtest.h>

extern "C" {
    #include "greeter.h"
    #include "autoconf.h"
}

#if defined(CONFIG_LANG_DE) && CONFIG_LANG_DE == 1
const char *greeting = "Hallo, Welt!";
#else
const char *greeting = "Hello, world!";
#endif
/**
 * @docs
 * Make sure it greets in the proper language.
 * @enddocs
 *
 * @trace GreeterTest.Greeting
 * type: test
 * id: TEST_G-001
 * tests: SWDD_G-100
 */
TEST(GreeterTest, Greeting) {
    EXPECT_STREQ(greeting, get_greeting());
}
