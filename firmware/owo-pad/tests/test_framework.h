#ifndef OWO_PAD_TEST_FRAMEWORK_H
#define OWO_PAD_TEST_FRAMEWORK_H

#include <stdbool.h>
#include <stdio.h>
#include <string.h>

typedef struct {
    int passed;
    int failed;
} owo_pad_test_stats_t;

extern owo_pad_test_stats_t g_owo_pad_test_stats;

#define OWO_PAD_ASSERT(cond)                                                          \
    do {                                                                              \
        if (!(cond)) {                                                                \
            fprintf(stderr, "FAIL %s:%d: %s\n", __FILE__, __LINE__, #cond);           \
            return false;                                                             \
        }                                                                             \
    } while (0)

#define OWO_PAD_ASSERT_EQ_INT(expected, actual)                                       \
    do {                                                                              \
        long long _exp = (long long)(expected);                                       \
        long long _act = (long long)(actual);                                         \
        if (_exp != _act) {                                                           \
            fprintf(stderr, "FAIL %s:%d: expected %lld, got %lld (%s)\n",             \
                    __FILE__, __LINE__, _exp, _act, #actual);                         \
            return false;                                                             \
        }                                                                             \
    } while (0)

#define OWO_PAD_RUN_TEST(fn)                                                          \
    do {                                                                              \
        if (fn()) {                                                                   \
            g_owo_pad_test_stats.passed++;                                            \
        } else {                                                                      \
            g_owo_pad_test_stats.failed++;                                            \
            fprintf(stderr, "  -> FAILED: %s\n", #fn);                                \
        }                                                                             \
    } while (0)

void run_pins_tests(void);
void run_rgb_budget_tests(void);
void run_usb_source_tests(void);
void run_keymap_logic_tests(void);

#endif /* OWO_PAD_TEST_FRAMEWORK_H */
