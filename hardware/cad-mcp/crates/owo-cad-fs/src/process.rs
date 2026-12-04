//! Isolated process-group subprocess runner with cleared environment, timeout kill, and bounded output.

use std::ffi::OsString;
use std::io::Read;
use std::os::unix::ffi::OsStrExt;
use std::os::unix::process::{CommandExt, ExitStatusExt};
use std::path::{Component, Path, PathBuf};
use std::process::{Child, Command, ExitStatus, Stdio};
use std::sync::Arc;
use std::sync::atomic::{AtomicBool, Ordering};
use std::thread::{self, JoinHandle};
use std::time::{Duration, Instant};

use crate::error::{CadFsError, CadFsResult};

/// Default grace period between `SIGTERM` and `SIGKILL` when terminating a timed-out process group.
pub const DEFAULT_KILL_GRACE_PERIOD: Duration = Duration::from_millis(250);
/// Default maximum bytes captured per output stream (`1 MiB`).
pub const DEFAULT_MAX_OUTPUT_BYTES: usize = 1024 * 1024;

/// Polling cadence while waiting for child exit or timeout enforcement.
const PROCESS_POLL_INTERVAL: Duration = Duration::from_millis(10);
/// Chunk size for incremental bounded pipe reads so stdout/stderr drains without large upfront allocations.
const PIPE_READ_CHUNK_BYTES: usize = 8 * 1024;
/// Highest ASCII C0 control byte (`0x00`..=`0x1F`), rejected in program paths and env keys.
const ASCII_CONTROL_MAX: u8 = 0x1F;
/// ASCII DEL byte (`0x7F`), rejected in program paths and env keys.
const ASCII_DEL: u8 = 0x7F;

/// Configuration for running an isolated subprocess inside its own POSIX process group.
#[derive(Debug, Clone)]
pub struct ProcessSpec {
    /// Executable path or command name to spawn (never interpreted by a shell).
    pub program: PathBuf,
    /// Arguments passed directly to `exec`.
    pub args: Vec<OsString>,
    /// Optional working directory for the child process.
    pub working_dir: Option<PathBuf>,
    /// Explicit environment variable allowlist applied after `env_clear()`.
    pub env_allowlist: Vec<(OsString, OsString)>,
    /// Maximum wall-clock execution time before `SIGTERM` -> `SIGKILL` process-group termination.
    pub timeout: Duration,
    /// Grace period between `SIGTERM` and `SIGKILL` on timeout or output overflow.
    pub kill_grace_period: Duration,
    /// Maximum stdout bytes captured before aborting the child.
    pub max_stdout_bytes: usize,
    /// Maximum stderr bytes captured before aborting the child.
    pub max_stderr_bytes: usize,
}

impl ProcessSpec {
    /// Creates a new [`ProcessSpec`] with empty args/env and safe default output and grace caps.
    pub fn new(program: impl Into<PathBuf>, timeout: Duration) -> Self {
        Self {
            program: program.into(),
            args: Vec::new(),
            working_dir: None,
            env_allowlist: Vec::new(),
            timeout,
            kill_grace_period: DEFAULT_KILL_GRACE_PERIOD,
            max_stdout_bytes: DEFAULT_MAX_OUTPUT_BYTES,
            max_stderr_bytes: DEFAULT_MAX_OUTPUT_BYTES,
        }
    }
}

/// Captured exit status and bounded output returned by [`run_isolated_process`].
#[derive(Debug, Clone, PartialEq, Eq)]
pub struct ProcessOutput {
    /// Exit code returned by the child, or `None` if terminated by signal.
    pub exit_code: Option<i32>,
    /// Terminating POSIX signal number if the child did not exit normally.
    pub signal: Option<i32>,
    /// Bounded standard output bytes.
    pub stdout: Vec<u8>,
    /// Bounded standard error bytes.
    pub stderr: Vec<u8>,
    /// Measured wall-clock execution time.
    pub duration: Duration,
}

impl ProcessOutput {
    /// Returns `true` when the child exited with status code `0` and no terminating signal.
    pub fn success(&self) -> bool {
        self.exit_code == Some(0) && self.signal.is_none()
    }
}

/// Runs `spec` inside a dedicated POSIX process group (`setpgid(0, 0)`) with `env_clear()`,
/// explicit environment allowlist, capped `stdout`/`stderr`, and `SIGTERM` -> `SIGKILL`
/// termination of the entire process group on timeout or output overflow.
pub fn run_isolated_process(spec: &ProcessSpec) -> CadFsResult<ProcessOutput> {
    validate_process_spec(spec)?;

    let mut command = Command::new(&spec.program);
    command
        .args(&spec.args)
        .env_clear()
        .envs(spec.env_allowlist.iter().map(|(k, v)| (k, v)))
        .stdin(Stdio::null())
        .stdout(Stdio::piped())
        .stderr(Stdio::piped());

    if let Some(working_dir) = &spec.working_dir {
        command.current_dir(working_dir);
    }

    // SAFETY: `pre_exec` runs between `fork` and `exec`, where only async-signal-safe calls are
    // permitted. `libc::setpgid(0, 0)` and reading `errno` via `last_os_error()` are async-signal-safe.
    unsafe {
        command.pre_exec(|| {
            if libc::setpgid(0, 0) != 0 {
                return Err(std::io::Error::last_os_error());
            }
            Ok(())
        });
    }

    let started = Instant::now();
    let mut child = command.spawn().map_err(|source| CadFsError::Io {
        context: "spawn isolated subprocess",
        source,
    })?;

    let pgid = i32::try_from(child.id()).map_err(|_| CadFsError::InvalidCommand {
        reason: "spawned child pid exceeds i32 range".to_owned(),
    })?;

    let stdout_pipe = child
        .stdout
        .take()
        .ok_or_else(|| CadFsError::InvalidCommand {
            reason: "child stdout pipe missing".to_owned(),
        })?;
    let stderr_pipe = child
        .stderr
        .take()
        .ok_or_else(|| CadFsError::InvalidCommand {
            reason: "child stderr pipe missing".to_owned(),
        })?;

    let overflow_flag = Arc::new(AtomicBool::new(false));
    let stdout_thread = spawn_bounded_reader(
        stdout_pipe,
        "stdout",
        spec.max_stdout_bytes,
        Arc::clone(&overflow_flag),
    );
    let stderr_thread = spawn_bounded_reader(
        stderr_pipe,
        "stderr",
        spec.max_stderr_bytes,
        Arc::clone(&overflow_flag),
    );

    let wait_outcome = wait_for_child(
        &mut child,
        pgid,
        started,
        spec.timeout,
        spec.kill_grace_period,
        &overflow_flag,
    );

    let stdout_res = join_reader(stdout_thread, "stdout");
    let stderr_res = join_reader(stderr_thread, "stderr");

    match wait_outcome? {
        WaitOutcome::Exited(status) => {
            let stdout = stdout_res?;
            let stderr = stderr_res?;
            Ok(ProcessOutput {
                exit_code: status.code(),
                signal: status.signal(),
                stdout,
                stderr,
                duration: started.elapsed(),
            })
        }
        WaitOutcome::OutputOverflow => {
            let _ = stdout_res?;
            let _ = stderr_res?;
            Err(CadFsError::OutputExceededLimit {
                stream: "stdout",
                max_bytes: spec.max_stdout_bytes,
            })
        }
        WaitOutcome::TimedOut => {
            // saturating_from - clamping u128 ms into u64 only triggers above 584 million years.
            let timeout_ms = u64::try_from(spec.timeout.as_millis()).unwrap_or(u64::MAX);
            Err(CadFsError::ProcessTimedOut {
                program: spec.program.clone(),
                timeout_ms,
            })
        }
    }
}

/// Result of polling a running child process against its timeout and output-limit flags.
enum WaitOutcome {
    /// Child terminated cleanly or by external signal before timeout or overflow.
    Exited(ExitStatus),
    /// A pipe reader tripped its byte limit and the process group was terminated.
    OutputOverflow,
    /// Wall-clock timeout elapsed and the process group was terminated.
    TimedOut,
}

/// Validates all fields of [`ProcessSpec`] before spawning any child process (`PROG-064`).
fn validate_process_spec(spec: &ProcessSpec) -> CadFsResult<()> {
    validate_clean_path(&spec.program, "program path")?;
    if spec.timeout.is_zero() {
        return Err(CadFsError::InvalidCommand {
            reason: "subprocess timeout must be greater than zero".to_owned(),
        });
    }
    if let Some(working_dir) = &spec.working_dir {
        validate_clean_path(working_dir, "working directory")?;
        if working_dir
            .components()
            .any(|component| matches!(component, Component::ParentDir))
        {
            return Err(CadFsError::InvalidCommand {
                reason: "working directory must not contain `..` traversal components".to_owned(),
            });
        }
    }
    for (key, _) in &spec.env_allowlist {
        let bytes = key.as_bytes();
        if bytes.is_empty() || bytes.contains(&b'=') || bytes.contains(&0) {
            return Err(CadFsError::InvalidCommand {
                reason: "environment allowlist key must be non-empty and free of `=` or NUL"
                    .to_owned(),
            });
        }
    }
    Ok(())
}

/// Validates that a path is non-empty and free of NUL and ASCII/Unicode control characters.
fn validate_clean_path(path: &Path, label: &str) -> CadFsResult<()> {
    let raw = path.as_os_str().as_encoded_bytes();
    if raw.is_empty() {
        return Err(CadFsError::InvalidCommand {
            reason: format!("{label} must not be empty"),
        });
    }
    if raw
        .iter()
        .any(|&b| b <= ASCII_CONTROL_MAX || b == ASCII_DEL)
    {
        return Err(CadFsError::InvalidCommand {
            reason: format!("{label} must not contain NUL or ASCII control bytes"),
        });
    }
    if let Some(utf8) = path.to_str()
        && utf8.chars().any(char::is_control)
    {
        return Err(CadFsError::InvalidCommand {
            reason: format!("{label} must not contain Unicode control characters"),
        });
    }
    Ok(())
}

/// Spawns a background thread draining `reader` up to `max_bytes`, setting `overflow_flag`
/// immediately if the child emits more than `max_bytes`.
fn spawn_bounded_reader<R>(
    mut reader: R,
    stream: &'static str,
    max_bytes: usize,
    overflow_flag: Arc<AtomicBool>,
) -> JoinHandle<CadFsResult<Vec<u8>>>
where
    R: Read + Send + 'static,
{
    thread::spawn(move || {
        let mut collected = Vec::new();
        let mut chunk = [0_u8; PIPE_READ_CHUNK_BYTES];
        loop {
            match reader.read(&mut chunk) {
                Ok(0) => return Ok(collected),
                Ok(n) => {
                    let next_len = collected.len().saturating_add(n);
                    if next_len > max_bytes {
                        overflow_flag.store(true, Ordering::Release);
                        return Err(CadFsError::OutputExceededLimit { stream, max_bytes });
                    }
                    collected.extend_from_slice(&chunk[..n]);
                }
                Err(err) if err.kind() == std::io::ErrorKind::Interrupted => continue,
                Err(source) => {
                    return Err(CadFsError::Io {
                        context: "read subprocess output pipe",
                        source,
                    });
                }
            }
        }
    })
}

/// Joins a bounded pipe reader thread and converts panics into typed [`CadFsError::Io`].
fn join_reader(
    handle: JoinHandle<CadFsResult<Vec<u8>>>,
    stream: &'static str,
) -> CadFsResult<Vec<u8>> {
    match handle.join() {
        Ok(result) => result,
        Err(_) => Err(CadFsError::Io {
            context: if stream == "stdout" {
                "join stdout reader thread"
            } else {
                "join stderr reader thread"
            },
            source: std::io::Error::other("pipe reader thread panicked"),
        }),
    }
}

/// Polls `child` until it exits, hits `overflow_flag`, or exceeds `timeout`, terminating the
/// entire process group (`-pgid`) when aborting.
fn wait_for_child(
    child: &mut Child,
    pgid: libc::pid_t,
    started: Instant,
    timeout: Duration,
    kill_grace_period: Duration,
    overflow_flag: &AtomicBool,
) -> CadFsResult<WaitOutcome> {
    loop {
        if let Some(status) = child.try_wait().map_err(|source| CadFsError::Io {
            context: "poll isolated subprocess status",
            source,
        })? {
            return Ok(WaitOutcome::Exited(status));
        }

        if overflow_flag.load(Ordering::Acquire) {
            terminate_process_group(pgid, kill_grace_period, child)?;
            return Ok(WaitOutcome::OutputOverflow);
        }

        let elapsed = started.elapsed();
        if elapsed >= timeout {
            terminate_process_group(pgid, kill_grace_period, child)?;
            return Ok(WaitOutcome::TimedOut);
        }

        let remaining = timeout.saturating_sub(elapsed);
        thread::sleep(remaining.min(PROCESS_POLL_INTERVAL));
    }
}

/// Terminates the entire POSIX process group `-pgid` with `SIGTERM`, waits up to `grace`, and
/// escalates to `SIGKILL` if either the child or any grandchild in the process group survives.
fn terminate_process_group(
    pgid: libc::pid_t,
    grace: Duration,
    child: &mut Child,
) -> CadFsResult<()> {
    send_signal_to_group(pgid, libc::SIGTERM);

    let grace_start = Instant::now();
    let mut reaped = false;
    while grace_start.elapsed() < grace {
        if child
            .try_wait()
            .map_err(|source| CadFsError::Io {
                context: "wait for subprocess after SIGTERM",
                source,
            })?
            .is_some()
        {
            reaped = true;
            if !process_group_alive(pgid) {
                return Ok(());
            }
        }
        let remaining = grace.saturating_sub(grace_start.elapsed());
        thread::sleep(remaining.min(PROCESS_POLL_INTERVAL));
    }

    // Escalate to `SIGKILL` on `-pgid` so neither the child nor any background grandchild survives.
    send_signal_to_group(pgid, libc::SIGKILL);
    if !reaped {
        let _ = child.wait().map_err(|source| CadFsError::Io {
            context: "reap subprocess after SIGKILL",
            source,
        })?;
    }
    Ok(())
}

/// Sends `signal` to process group `-pgid`, ignoring `ESRCH` when the group has already exited.
fn send_signal_to_group(pgid: libc::pid_t, signal: libc::c_int) {
    if pgid <= 0 {
        return;
    }
    // SAFETY: `pgid > 0` targets exclusively the dedicated process group created via `setpgid(0, 0)`.
    let _ = unsafe { libc::kill(-pgid, signal) };
}

/// Returns `true` if at least one process in process group `pgid` still exists.
fn process_group_alive(pgid: libc::pid_t) -> bool {
    if pgid <= 0 {
        return false;
    }
    // SAFETY: `kill(-pgid, 0)` checks group existence without delivering a signal.
    let rc = unsafe { libc::kill(-pgid, 0) };
    if rc == 0 {
        return true;
    }
    std::io::Error::last_os_error().raw_os_error() == Some(libc::EPERM)
}
