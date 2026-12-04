//! Deterministic zero-dependency flat ZIP archive writer for PCBWay Gerber bundles.

use std::collections::BTreeSet;

use crate::error::{KicadCompilerError, KicadCompilerResult};

/// PKZIP local file header signature (`PK\x03\x04`).
const LOCAL_FILE_HEADER_SIG: u32 = 0x0403_4b50;
/// PKZIP central directory file header signature (`PK\x01\x02`).
const CENTRAL_DIR_HEADER_SIG: u32 = 0x0201_4b50;
/// PKZIP end of central directory signature (`PK\x05\x06`).
const END_OF_CENTRAL_DIR_SIG: u32 = 0x0605_4b50;
/// PKZIP 2.0 version needed to extract / version made by.
const ZIP_VERSION_20: u16 = 20;
/// General purpose bit flag 11 indicating UTF-8 encoded filenames.
const ZIP_FLAG_UTF8: u16 = 0x0800;
/// Stored (uncompressed) compression method for deterministic zero-dependency packaging.
const ZIP_METHOD_STORED: u16 = 0;
/// Fixed deterministic DOS modification time (`00:00:00`).
const FIXED_DOS_TIME: u16 = 0;
/// Fixed deterministic DOS modification date (`1980-01-01`).
const FIXED_DOS_DATE: u16 = 0x0021;
/// IEEE 802.3 CRC-32 reflected polynomial.
const CRC32_POLY: u32 = 0xEDB8_8320;

/// A single flat entry to be packaged into a deterministic PCBWay ZIP archive.
#[derive(Debug, Clone, PartialEq, Eq)]
pub struct ZipEntry {
    /// Flat archive filename (no path separators, control chars, or traversal segments).
    pub name: String,
    /// Non-empty payload bytes for this archive entry.
    pub bytes: Vec<u8>,
}

/// Metadata recorded while emitting a local file header for the subsequent central directory.
struct WrittenZipRecord<'a> {
    /// Entry filename bytes (validated UTF-8 flat name).
    name_bytes: &'a [u8],
    /// IEEE 802.3 CRC-32 checksum of the entry payload.
    crc32: u32,
    /// Payload size in bytes (`u32` verified before writing).
    size: u32,
    /// Byte offset of this entry's local file header from the start of the archive.
    local_header_offset: u32,
}

/// Computes the standard IEEE 802.3 CRC-32 checksum over `bytes`.
fn compute_crc32(bytes: &[u8]) -> u32 {
    let mut crc = 0xFFFF_FFFF_u32;
    for &byte in bytes {
        crc ^= u32::from(byte);
        for _ in 0..8 {
            let mask = (crc & 1).wrapping_neg();
            crc = (crc >> 1) ^ (CRC32_POLY & mask);
        }
    }
    !crc
}

/// Validates that `name` is a safe flat archive filename free of separators, traversal, or control chars.
fn validate_flat_entry_name(name: &str) -> KicadCompilerResult<()> {
    if name.is_empty() {
        return Err(KicadCompilerError::ZipArchive {
            reason: "ZIP entry filename must not be empty".to_owned(),
        });
    }
    if name == "." || name == ".." {
        return Err(KicadCompilerError::ZipArchive {
            reason: format!("ZIP entry filename `{name}` must not be a traversal segment"),
        });
    }
    if name.contains('/') || name.contains('\\') {
        return Err(KicadCompilerError::ZipArchive {
            reason: format!("ZIP archive must be flat (no subdirectories): `{name}`"),
        });
    }
    if name.chars().any(char::is_control) {
        return Err(KicadCompilerError::ZipArchive {
            reason: format!("ZIP entry filename `{name}` contains control characters"),
        });
    }
    if u16::try_from(name.len()).is_err() {
        return Err(KicadCompilerError::ZipArchive {
            reason: format!("ZIP entry filename `{name}` exceeds 65535 bytes"),
        });
    }
    Ok(())
}

/// Converts a `usize` length or offset into a PKZIP 32-bit field, failing closed on overflow.
fn to_zip_u32(value: usize, label: &str) -> KicadCompilerResult<u32> {
    u32::try_from(value).map_err(|_| KicadCompilerError::ZipArchive {
        reason: format!("ZIP {label} exceeds 32-bit PKZIP limit"),
    })
}

/// Builds a deterministic, sorted, flat PKZIP 2.0 Stored archive with zero subdirectories and zero empty entries.
///
/// Entries are sorted lexicographically by filename so output bytes are independent of input order.
/// Fails closed on empty entry lists, zero-byte entries, nested paths, or duplicate (case-insensitive) names.
pub fn build_deterministic_flat_zip(entries: &[ZipEntry]) -> KicadCompilerResult<Vec<u8>> {
    if entries.is_empty() {
        return Err(KicadCompilerError::ZipArchive {
            reason: "cannot build empty ZIP archive".to_owned(),
        });
    }

    let entry_count_u16 =
        u16::try_from(entries.len()).map_err(|_| KicadCompilerError::ZipArchive {
            reason: "ZIP entry count exceeds 65535 PKZIP limit".to_owned(),
        })?;

    let mut sorted: Vec<&ZipEntry> = entries.iter().collect();
    sorted.sort_by(|a, b| a.name.cmp(&b.name));

    let mut seen_lower = BTreeSet::new();
    for entry in &sorted {
        validate_flat_entry_name(&entry.name)?;
        if entry.bytes.is_empty() {
            return Err(KicadCompilerError::ZipArchive {
                reason: format!("ZIP entry `{}` must not be empty (zero bytes)", entry.name),
            });
        }
        let lowered = entry.name.to_ascii_lowercase();
        if !seen_lower.insert(lowered) {
            return Err(KicadCompilerError::ZipArchive {
                reason: format!("duplicate ZIP entry filename `{}`", entry.name),
            });
        }
    }

    let mut archive = Vec::new();
    let mut records = Vec::with_capacity(sorted.len());

    for entry in sorted {
        let local_header_offset = to_zip_u32(archive.len(), "local header offset")?;
        let size = to_zip_u32(entry.bytes.len(), "entry size")?;
        let name_bytes = entry.name.as_bytes();
        let name_len =
            u16::try_from(name_bytes.len()).map_err(|_| KicadCompilerError::ZipArchive {
                reason: format!("ZIP entry filename `{}` exceeds 65535 bytes", entry.name),
            })?;
        let crc32 = compute_crc32(&entry.bytes);

        archive.extend_from_slice(&LOCAL_FILE_HEADER_SIG.to_le_bytes());
        archive.extend_from_slice(&ZIP_VERSION_20.to_le_bytes());
        archive.extend_from_slice(&ZIP_FLAG_UTF8.to_le_bytes());
        archive.extend_from_slice(&ZIP_METHOD_STORED.to_le_bytes());
        archive.extend_from_slice(&FIXED_DOS_TIME.to_le_bytes());
        archive.extend_from_slice(&FIXED_DOS_DATE.to_le_bytes());
        archive.extend_from_slice(&crc32.to_le_bytes());
        archive.extend_from_slice(&size.to_le_bytes());
        archive.extend_from_slice(&size.to_le_bytes());
        archive.extend_from_slice(&name_len.to_le_bytes());
        archive.extend_from_slice(&0_u16.to_le_bytes());
        archive.extend_from_slice(name_bytes);
        archive.extend_from_slice(&entry.bytes);

        records.push(WrittenZipRecord {
            name_bytes,
            crc32,
            size,
            local_header_offset,
        });
    }

    let central_dir_offset = to_zip_u32(archive.len(), "central directory offset")?;
    for record in &records {
        let name_len =
            u16::try_from(record.name_bytes.len()).map_err(|_| KicadCompilerError::ZipArchive {
                reason: "ZIP entry filename exceeds 65535 bytes".to_owned(),
            })?;
        archive.extend_from_slice(&CENTRAL_DIR_HEADER_SIG.to_le_bytes());
        archive.extend_from_slice(&ZIP_VERSION_20.to_le_bytes());
        archive.extend_from_slice(&ZIP_VERSION_20.to_le_bytes());
        archive.extend_from_slice(&ZIP_FLAG_UTF8.to_le_bytes());
        archive.extend_from_slice(&ZIP_METHOD_STORED.to_le_bytes());
        archive.extend_from_slice(&FIXED_DOS_TIME.to_le_bytes());
        archive.extend_from_slice(&FIXED_DOS_DATE.to_le_bytes());
        archive.extend_from_slice(&record.crc32.to_le_bytes());
        archive.extend_from_slice(&record.size.to_le_bytes());
        archive.extend_from_slice(&record.size.to_le_bytes());
        archive.extend_from_slice(&name_len.to_le_bytes());
        archive.extend_from_slice(&0_u16.to_le_bytes());
        archive.extend_from_slice(&0_u16.to_le_bytes());
        archive.extend_from_slice(&0_u16.to_le_bytes());
        archive.extend_from_slice(&0_u16.to_le_bytes());
        archive.extend_from_slice(&0_u32.to_le_bytes());
        archive.extend_from_slice(&record.local_header_offset.to_le_bytes());
        archive.extend_from_slice(record.name_bytes);
    }

    let central_dir_size = to_zip_u32(
        archive.len() - (central_dir_offset as usize),
        "central directory size",
    )?;

    archive.extend_from_slice(&END_OF_CENTRAL_DIR_SIG.to_le_bytes());
    archive.extend_from_slice(&0_u16.to_le_bytes());
    archive.extend_from_slice(&0_u16.to_le_bytes());
    archive.extend_from_slice(&entry_count_u16.to_le_bytes());
    archive.extend_from_slice(&entry_count_u16.to_le_bytes());
    archive.extend_from_slice(&central_dir_size.to_le_bytes());
    archive.extend_from_slice(&central_dir_offset.to_le_bytes());
    archive.extend_from_slice(&0_u16.to_le_bytes());

    Ok(archive)
}
