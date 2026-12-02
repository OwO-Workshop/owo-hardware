#ifndef _POSIX_C_SOURCE
#define _POSIX_C_SOURCE 200809L
#endif

#include "storage_fs_core.h"

#include <dirent.h>
#include <errno.h>
#include <limits.h>
#include <stdio.h>
#include <string.h>
#include <sys/stat.h>
#include <unistd.h>

#define OWO_STORAGE_EXT_LEN          4u /* ".wav", ".ava", ".tmp" */
#define OWO_STORAGE_MIN_FILENAME_LEN 5u /* >=1 char asset_id + 4-byte extension */

static owo_error_t unlink_with_error_mapping(const char *path) {
    if (unlink(path) == 0) {
        return OWO_OK;
    }
    return (errno == ENOENT) ? OWO_ERR_NOT_FOUND : OWO_ERR_STORAGE;
}

owo_error_t owo_storage_build_asset_path(
    const char *base_dir,
    const char *asset_id,
    owo_asset_kind_t kind,
    char *path_out,
    size_t path_cap) {
    if (base_dir == NULL || base_dir[0] == '\0' ||
        !owo_asset_id_is_valid(asset_id) ||
        path_out == NULL || path_cap == 0u) {
        return OWO_ERR_INVALID_ARG;
    }
    if (kind != OWO_ASSET_KIND_AVATAR && kind != OWO_ASSET_KIND_FOLEY_WAV) {
        return OWO_ERR_UNSUPPORTED_FORMAT;
    }
    const char *ext = (kind == OWO_ASSET_KIND_FOLEY_WAV) ? "wav" : "ava";
    int written_len = snprintf(path_out, path_cap, "%s/%s.%s", base_dir, asset_id, ext);
    if (written_len < 0 || (size_t)written_len >= path_cap) {
        return OWO_ERR_OVERFLOW;
    }
    return OWO_OK;
}

owo_error_t owo_storage_build_tmp_path(
    const char *final_path,
    char *tmp_out,
    size_t tmp_cap) {
    if (final_path == NULL || final_path[0] == '\0' || tmp_out == NULL || tmp_cap == 0u) {
        return OWO_ERR_INVALID_ARG;
    }
    int written_len = snprintf(tmp_out, tmp_cap, "%s.tmp", final_path);
    if (written_len < 0 || (size_t)written_len >= tmp_cap) {
        return OWO_ERR_OVERFLOW;
    }
    return OWO_OK;
}

bool owo_storage_parse_asset_filename(
    const char *filename,
    char *asset_id_out,
    size_t asset_id_cap,
    owo_asset_kind_t *kind_out) {
    if (filename == NULL || asset_id_out == NULL || asset_id_cap == 0u || kind_out == NULL) {
        return false;
    }
    size_t namelen = strlen(filename);
    if (namelen < OWO_STORAGE_MIN_FILENAME_LEN) {
        return false;
    }
    const char *ext = filename + namelen - OWO_STORAGE_EXT_LEN;
    owo_asset_kind_t kind;
    if (strcmp(ext, ".wav") == 0) {
        kind = OWO_ASSET_KIND_FOLEY_WAV;
    } else if (strcmp(ext, ".ava") == 0) {
        kind = OWO_ASSET_KIND_AVATAR;
    } else {
        return false;
    }
    size_t id_len = namelen - OWO_STORAGE_EXT_LEN;
    if (id_len == 0u || id_len > OWO_ASSET_ID_MAX || id_len + 1u > asset_id_cap) {
        return false;
    }
    memcpy(asset_id_out, filename, id_len);
    asset_id_out[id_len] = '\0';
    if (!owo_asset_id_is_valid(asset_id_out)) {
        return false;
    }
    *kind_out = kind;
    return true;
}

owo_error_t owo_storage_fs_write_chunk(
    const char *base_dir,
    const char *asset_id,
    owo_asset_kind_t kind,
    uint32_t offset,
    uint32_t total_size,
    const uint8_t *data,
    size_t data_len,
    bool is_final) {
    if (data == NULL || data_len == 0u || total_size == 0u) {
        return OWO_ERR_INVALID_ARG;
    }
    if (total_size > OWO_AUDIO_MAX_WAV_BYTES) {
        return OWO_ERR_PAYLOAD_TOO_LARGE;
    }
    uint64_t next_offset = (uint64_t)offset + (uint64_t)data_len;
    if (next_offset > (uint64_t)total_size) {
        return OWO_ERR_OVERFLOW;
    }
    if (is_final != (next_offset == (uint64_t)total_size)) {
        return OWO_ERR_FRAMING;
    }
    if ((uint64_t)offset > (uint64_t)LONG_MAX) {
        return OWO_ERR_OVERFLOW;
    }

    char final_path[OWO_STORAGE_PATH_CAP];
    owo_error_t err = owo_storage_build_asset_path(base_dir, asset_id, kind, final_path, sizeof(final_path));
    if (err != OWO_OK) {
        return err;
    }
    char tmp_path[OWO_STORAGE_TMP_CAP];
    err = owo_storage_build_tmp_path(final_path, tmp_path, sizeof(tmp_path));
    if (err != OWO_OK) {
        return err;
    }

    /* Defense-in-depth: for continuation chunks, .tmp must exist and equal exact `offset`. */
    if (offset > 0u) {
        struct stat st;
        if (stat(tmp_path, &st) != 0 || st.st_size < 0 || (uint64_t)st.st_size != (uint64_t)offset) {
            return OWO_ERR_FRAMING;
        }
    }

    const char *mode = (offset == 0u) ? "wb" : "r+b";
    FILE *fp = fopen(tmp_path, mode);
    if (fp == NULL) {
        if (offset > 0u) {
            (void)unlink(tmp_path);
        }
        return OWO_ERR_STORAGE;
    }
    if (offset > 0u && fseek(fp, (long)offset, SEEK_SET) != 0) {
        (void)fclose(fp);
        (void)unlink(tmp_path);
        return OWO_ERR_STORAGE;
    }
    size_t written = fwrite(data, 1u, data_len, fp);
    int close_res = fclose(fp);
    if (written != data_len || close_res != 0) {
        (void)unlink(tmp_path);
        return OWO_ERR_STORAGE;
    }

    if (is_final) {
        (void)unlink(final_path);
        if (rename(tmp_path, final_path) != 0) {
            (void)unlink(tmp_path);
            return OWO_ERR_STORAGE;
        }
    }
    return OWO_OK;
}

void owo_storage_fs_abort_upload(
    const char *base_dir,
    const char *asset_id,
    owo_asset_kind_t kind) {
    char final_path[OWO_STORAGE_PATH_CAP];
    char tmp_path[OWO_STORAGE_TMP_CAP];
    if (owo_storage_build_asset_path(base_dir, asset_id, kind, final_path, sizeof(final_path)) != OWO_OK) {
        return;
    }
    if (owo_storage_build_tmp_path(final_path, tmp_path, sizeof(tmp_path)) != OWO_OK) {
        return;
    }
    (void)unlink(tmp_path);
}

size_t owo_storage_fs_cleanup_orphaned_tmps(const char *base_dir) {
    if (base_dir == NULL || base_dir[0] == '\0') {
        return 0u;
    }
    DIR *dir = opendir(base_dir);
    if (dir == NULL) {
        return 0u;
    }
    size_t removed = 0u;
    struct dirent *entry = NULL;
    while ((entry = readdir(dir)) != NULL) {
        size_t len = strlen(entry->d_name);
        if (len > OWO_STORAGE_EXT_LEN &&
            strcmp(entry->d_name + len - OWO_STORAGE_EXT_LEN, ".tmp") == 0) {
            char full_path[OWO_STORAGE_TMP_CAP];
            int written_len = snprintf(full_path, sizeof(full_path), "%s/%s", base_dir, entry->d_name);
            if (written_len > 0 && (size_t)written_len < sizeof(full_path) && unlink(full_path) == 0) {
                removed++;
            }
        }
    }
    closedir(dir);
    return removed;
}

owo_error_t owo_storage_fs_delete_asset(
    const char *base_dir,
    const char *asset_id,
    bool has_kind,
    owo_asset_kind_t kind) {
    char path[OWO_STORAGE_PATH_CAP];
    if (has_kind) {
        owo_error_t err = owo_storage_build_asset_path(base_dir, asset_id, kind, path, sizeof(path));
        if (err != OWO_OK) {
            return err;
        }
        return unlink_with_error_mapping(path);
    }

    /* Validate inputs and resolve both candidate paths before probing disk (PROG-064). */
    char wav_path[OWO_STORAGE_PATH_CAP];
    char ava_path[OWO_STORAGE_PATH_CAP];
    owo_error_t err = owo_storage_build_asset_path(base_dir, asset_id, OWO_ASSET_KIND_FOLEY_WAV, wav_path, sizeof(wav_path));
    if (err != OWO_OK) {
        return err;
    }
    err = owo_storage_build_asset_path(base_dir, asset_id, OWO_ASSET_KIND_AVATAR, ava_path, sizeof(ava_path));
    if (err != OWO_OK) {
        return err;
    }

    struct stat st;
    bool has_wav = (stat(wav_path, &st) == 0);
    bool has_ava = (stat(ava_path, &st) == 0);
    if (has_wav && has_ava) {
        return OWO_ERR_INVALID_ARG;
    }
    if (!has_wav && !has_ava) {
        return OWO_ERR_NOT_FOUND;
    }
    return unlink_with_error_mapping(has_wav ? wav_path : ava_path);
}

owo_error_t owo_storage_fs_list_assets(
    const char *base_dir,
    owo_asset_meta_t *out_items,
    size_t max_items,
    size_t *out_count) {
    if (base_dir == NULL || out_items == NULL || out_count == NULL) {
        return OWO_ERR_INVALID_ARG;
    }
    *out_count = 0u;
    DIR *dir = opendir(base_dir);
    if (dir == NULL) {
        return OWO_ERR_STORAGE;
    }
    struct dirent *entry = NULL;
    while ((entry = readdir(dir)) != NULL && *out_count < max_items) {
        char id_buf[OWO_ASSET_ID_MAX + 1u];
        owo_asset_kind_t kind = OWO_ASSET_KIND_AVATAR;
        if (!owo_storage_parse_asset_filename(entry->d_name, id_buf, sizeof(id_buf), &kind)) {
            continue;
        }
        char full_path[OWO_STORAGE_TMP_CAP];
        int written_len = snprintf(full_path, sizeof(full_path), "%s/%s", base_dir, entry->d_name);
        if (written_len < 0 || (size_t)written_len >= sizeof(full_path)) {
            continue;
        }
        struct stat st;
        uint32_t file_size = (stat(full_path, &st) == 0 && st.st_size >= 0) ? (uint32_t)st.st_size : 0u;

        owo_asset_meta_t *item = &out_items[*out_count];
        size_t id_len = strlen(id_buf);
        memcpy(item->asset_id, id_buf, id_len + 1u);
        item->kind = kind;
        item->size_bytes = file_size;
        (*out_count)++;
    }
    closedir(dir);
    return OWO_OK;
}

bool owo_storage_fs_asset_exists(
    const char *base_dir,
    const char *asset_id,
    owo_asset_kind_t kind) {
    char path[OWO_STORAGE_PATH_CAP];
    if (owo_storage_build_asset_path(base_dir, asset_id, kind, path, sizeof(path)) != OWO_OK) {
        return false;
    }
    struct stat st;
    return stat(path, &st) == 0;
}
