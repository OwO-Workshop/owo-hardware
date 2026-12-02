#ifndef STORAGE_FS_CORE_H
#define STORAGE_FS_CORE_H

#include <stdbool.h>
#include <stddef.h>
#include <stdint.h>

#include "owo_error.h"
#include "owo_state.h"

#ifdef __cplusplus
extern "C" {
#endif

/** Maximum formatted path length for mounted asset files (`<base_dir>/<asset_id>.<ext>`). */
#define OWO_STORAGE_PATH_CAP 192u
/** Maximum formatted path length for `.tmp` staging files (`<final_path>.tmp`). */
#define OWO_STORAGE_TMP_CAP  200u

/** Resolves `<base_dir>/<asset_id>.(wav|ava)` after validating asset_id and buffer bounds. */
owo_error_t owo_storage_build_asset_path(
    const char *base_dir,
    const char *asset_id,
    owo_asset_kind_t kind,
    char *path_out,
    size_t path_cap);

/** Builds `<final_path>.tmp` with overflow checking. */
owo_error_t owo_storage_build_tmp_path(
    const char *final_path,
    char *tmp_out,
    size_t tmp_cap);

/** Parses a directory entry basename `<asset_id>.(wav|ava)`; ignores `.tmp` or invalid names. */
bool owo_storage_parse_asset_filename(
    const char *filename,
    char *asset_id_out,
    size_t asset_id_cap,
    owo_asset_kind_t *kind_out);

/**
 * Writes one contiguous chunk of an uploaded asset to `<base_dir>/<id>.<ext>.tmp` and
 * atomically renames to `<base_dir>/<id>.<ext>` on `is_final`.
 * Enforces `stat(.tmp).st_size == offset` for `offset > 0` and exact `total_size` bounds;
 * unlinks `.tmp` on write/rename failure.
 */
owo_error_t owo_storage_fs_write_chunk(
    const char *base_dir,
    const char *asset_id,
    owo_asset_kind_t kind,
    uint32_t offset,
    uint32_t total_size,
    const uint8_t *data,
    size_t data_len,
    bool is_final);

/** Unlinks any in-progress `.tmp` staging file for `(asset_id, kind)`. */
void owo_storage_fs_abort_upload(
    const char *base_dir,
    const char *asset_id,
    owo_asset_kind_t kind);

/** Sweeps orphaned `*.tmp` staging files from `base_dir` (e.g. after unexpected power loss). */
size_t owo_storage_fs_cleanup_orphaned_tmps(const char *base_dir);

/**
 * Deletes an uploaded asset under `base_dir`:
 * - When `has_kind` is true: unlinks ONLY that kind's file (never touches the other kind).
 * - When `has_kind` is false: if BOTH `.ava` and `.wav` exist for `asset_id`, refuses with
 *   OWO_ERR_INVALID_ARG to prevent deleting the wrong asset; if exactly one exists, unlinks it.
 * - Returns OWO_ERR_NOT_FOUND if no matching asset file exists.
 */
owo_error_t owo_storage_fs_delete_asset(
    const char *base_dir,
    const char *asset_id,
    bool has_kind,
    owo_asset_kind_t kind);

/** Lists valid `.wav` and `.ava` assets in `base_dir` (excluding `.tmp` staging files). */
owo_error_t owo_storage_fs_list_assets(
    const char *base_dir,
    owo_asset_meta_t *out_items,
    size_t max_items,
    size_t *out_count);

/** Returns true iff `<base_dir>/<asset_id>.(wav|ava)` exists on disk. */
bool owo_storage_fs_asset_exists(
    const char *base_dir,
    const char *asset_id,
    owo_asset_kind_t kind);

#ifdef __cplusplus
}
#endif

#endif /* STORAGE_FS_CORE_H */
