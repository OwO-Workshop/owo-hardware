#ifndef OWO_TEST_FRAMEWORK_H
#define OWO_TEST_FRAMEWORK_H

#include <math.h>
#include <stdbool.h>
#include <stdio.h>
#include <string.h>

typedef struct {
    int passed;
    int failed;
} owo_test_stats_t;

extern owo_test_stats_t g_owo_test_stats;

#define OWO_ASSERT(cond)                                                              \
    do {                                                                              \
        if (!(cond)) {                                                                \
            fprintf(stderr, "FAIL %s:%d: %s\n", __FILE__, __LINE__, #cond);           \
            return false;                                                             \
        }                                                                             \
    } while (0)

#define OWO_ASSERT_EQ_INT(expected, actual)                                           \
    do {                                                                              \
        long long _exp = (long long)(expected);                                       \
        long long _act = (long long)(actual);                                         \
        if (_exp != _act) {                                                           \
            fprintf(stderr, "FAIL %s:%d: expected %lld, got %lld (%s)\n",             \
                    __FILE__, __LINE__, _exp, _act, #actual);                         \
            return false;                                                             \
        }                                                                             \
    } while (0)

#define OWO_ASSERT_EQ_STR(expected, actual)                                           \
    do {                                                                              \
        const char *_exp = (expected);                                                \
        const char *_act = (actual);                                                  \
        if (_exp == NULL || _act == NULL || strcmp(_exp, _act) != 0) {                \
            fprintf(stderr, "FAIL %s:%d: expected \"%s\", got \"%s\"\n",              \
                    __FILE__, __LINE__, _exp ? _exp : "(null)",                       \
                    _act ? _act : "(null)");                                          \
            return false;                                                             \
        }                                                                             \
    } while (0)

#define OWO_ASSERT_CONTAINS(haystack, needle)                                         \
    do {                                                                              \
        const char *_h = (haystack);                                                  \
        const char *_n = (needle);                                                    \
        if (_h == NULL || _n == NULL || strstr(_h, _n) == NULL) {                     \
            fprintf(stderr, "FAIL %s:%d: expected \"%s\" inside \"%s\"\n",            \
                    __FILE__, __LINE__, _n ? _n : "(null)", _h ? _h : "(null)");      \
            return false;                                                             \
        }                                                                             \
    } while (0)

#define OWO_RUN_TEST(fn)                                                              \
    do {                                                                              \
        if (fn()) {                                                                   \
            g_owo_test_stats.passed++;                                                \
        } else {                                                                      \
            g_owo_test_stats.failed++;                                                \
            fprintf(stderr, "  -> FAILED: %s\n", #fn);                                \
        }                                                                             \
    } while (0)

void run_pins_tests(void);
void run_pogo_dock_tests(void);
void run_cobs_crc_tests(void);
void run_audio_dsp_tests(void);
void run_rgb_budget_tests(void);
void run_display_core_tests(void);
void run_state_wipe_tests(void);
void run_protocol_integration_tests(void);
void run_drivers_tests(void);

#endif /* OWO_TEST_FRAMEWORK_H */
