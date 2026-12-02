#include "test_framework.h"
#include "owo_state.h"

typedef struct {
    int save_calls;
    int erase_nvs_calls;
    int erase_wifi_calls;
    int format_fs_calls;
    int mute_calls;
    bool fail_mute_audio;
    bool fail_format_fs;
} sim_wipe_storage_t;

static owo_error_t sim_save_config(void *ctx, const owo_device_config_t *cfg) {
    (void)cfg;
    ((sim_wipe_storage_t *)ctx)->save_calls++;
    return OWO_OK;
}
static owo_error_t sim_erase_nvs(void *ctx) {
    ((sim_wipe_storage_t *)ctx)->erase_nvs_calls++;
    return OWO_OK;
}
static owo_error_t sim_erase_wifi(void *ctx) {
    ((sim_wipe_storage_t *)ctx)->erase_wifi_calls++;
    return OWO_OK;
}
static owo_error_t sim_format_fs(void *ctx) {
    sim_wipe_storage_t *s = (sim_wipe_storage_t *)ctx;
    s->format_fs_calls++;
    return s->fail_format_fs ? OWO_ERR_STORAGE : OWO_OK;
}
static bool sim_mute_audio(void *ctx) {
    sim_wipe_storage_t *s = (sim_wipe_storage_t *)ctx;
    s->mute_calls++;
    return !s->fail_mute_audio;
}

static owo_storage_port_t make_sim_port(sim_wipe_storage_t *sim) {
    owo_storage_port_t p;
    memset(&p, 0, sizeof(p));
    p.ctx = sim;
    p.save_config = sim_save_config;
    p.erase_nvs_user = sim_erase_nvs;
    p.erase_wifi_creds = sim_erase_wifi;
    p.format_asset_fs = sim_format_fs;
    p.mute_audio_now = sim_mute_audio;
    return p;
}

static bool test_factory_wipe_requires_exact_confirmation_before_effects(void) {
    sim_wipe_storage_t sim;
    memset(&sim, 0, sizeof(sim));
    owo_storage_port_t port = make_sim_port(&sim);

    owo_device_config_t cfg;
    owo_config_set_stock_defaults(&cfg);
    cfg.audio_volume = 25u;
    cfg.wifi_enabled = true;
    cfg.wifi_configured = true;

    const char *failed_step = NULL;
    OWO_ASSERT_EQ_INT(OWO_ERR_CONFIRMATION_REQUIRED, owo_factory_wipe_execute(NULL, &cfg, &port, &failed_step));
    OWO_ASSERT_EQ_INT(OWO_ERR_CONFIRMATION_REQUIRED, owo_factory_wipe_execute("wipe", &cfg, &port, &failed_step));
    OWO_ASSERT_EQ_INT(0, sim.erase_nvs_calls);
    OWO_ASSERT_EQ_INT(0, sim.erase_wifi_calls);
    OWO_ASSERT_EQ_INT(0, sim.format_fs_calls);
    OWO_ASSERT_EQ_INT(25u, cfg.audio_volume);
    OWO_ASSERT(cfg.wifi_configured);

    OWO_ASSERT_EQ_INT(OWO_OK, owo_factory_wipe_execute(OWO_FACTORY_WIPE_CONFIRM_TOKEN, &cfg, &port, &failed_step));
    OWO_ASSERT(failed_step == NULL);
    OWO_ASSERT_EQ_INT(1, sim.mute_calls);
    OWO_ASSERT_EQ_INT(1, sim.erase_nvs_calls);
    OWO_ASSERT_EQ_INT(1, sim.erase_wifi_calls);
    OWO_ASSERT_EQ_INT(1, sim.format_fs_calls);
    OWO_ASSERT_EQ_INT(1, sim.save_calls);
    OWO_ASSERT_EQ_INT(OWO_AUDIO_VOLUME_DEFAULT, cfg.audio_volume);
    OWO_ASSERT(!cfg.wifi_enabled);
    OWO_ASSERT(!cfg.wifi_configured);
    OWO_ASSERT_EQ_INT(OWO_AVATAR_IDLE, cfg.default_avatar);
    OWO_ASSERT_EQ_INT(OWO_RGB_DEFAULT_CAP_MA, cfg.rgb.cap_ma);
    return true;
}

static bool test_factory_wipe_propagates_storage_error_and_names_step(void) {
    sim_wipe_storage_t sim;
    memset(&sim, 0, sizeof(sim));
    sim.fail_format_fs = true;
    owo_storage_port_t port = make_sim_port(&sim);

    owo_device_config_t cfg;
    owo_config_set_stock_defaults(&cfg);
    cfg.audio_volume = 33u;

    const char *failed_step = NULL;
    OWO_ASSERT_EQ_INT(OWO_ERR_STORAGE, owo_factory_wipe_execute(OWO_FACTORY_WIPE_CONFIRM_TOKEN, &cfg, &port, &failed_step));
    OWO_ASSERT_CONTAINS(failed_step, "format_asset_fs");
    OWO_ASSERT_EQ_INT(0, sim.save_calls);

    /* If mute_audio_now times out, wipe MUST abort BEFORE erasing NVS or formatting SPIFFS. */
    memset(&sim, 0, sizeof(sim));
    sim.fail_mute_audio = true;
    OWO_ASSERT_EQ_INT(OWO_ERR_STORAGE, owo_factory_wipe_execute(OWO_FACTORY_WIPE_CONFIRM_TOKEN, &cfg, &port, &failed_step));
    OWO_ASSERT_CONTAINS(failed_step, "mute_audio_now");
    OWO_ASSERT_EQ_INT(0, sim.erase_nvs_calls);
    OWO_ASSERT_EQ_INT(0, sim.format_fs_calls);
    return true;
}

static bool test_config_validation_rejects_unsafe_rgb_cap_and_volume(void) {
    owo_device_config_t cfg;
    owo_config_set_stock_defaults(&cfg);
    OWO_ASSERT_EQ_INT(OWO_OK, owo_config_validate(&cfg));

    cfg.rgb.cap_ma = 250u;
    OWO_ASSERT_EQ_INT(OWO_ERR_INVALID_ARG, owo_config_validate(&cfg));

    owo_config_set_stock_defaults(&cfg);
    cfg.audio_volume = 101u;
    OWO_ASSERT_EQ_INT(OWO_ERR_INVALID_ARG, owo_config_validate(&cfg));
    return true;
}

void run_state_wipe_tests(void) {
    OWO_RUN_TEST(test_factory_wipe_requires_exact_confirmation_before_effects);
    OWO_RUN_TEST(test_factory_wipe_propagates_storage_error_and_names_step);
    OWO_RUN_TEST(test_config_validation_rejects_unsafe_rgb_cap_and_volume);
}
