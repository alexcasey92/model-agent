"""
Excel Formula Recalculation Script
===================================
Recalculates all formulas in an Excel workbook using LibreOffice headless,
then scans for Excel errors and reports results as JSON.

This is a standalone version for the model-agent repo. It works in:
  - Claude computer-use environments (handles AF_UNIX sandbox restrictions)
  - Any Linux/Mac with LibreOffice installed

Usage:
    python recalc.py <excel_file> [timeout_seconds]

Returns JSON:
    {
      "status": "success" | "errors_found",
      "total_errors": int,
      "total_formulas": int,
      "error_summary": {
        "#VALUE!": {"count": int, "locations": ["Sheet!A1", ...]},
        ...
      }
    }

Why this exists:
    openpyxl can read and write Excel formulas but cannot evaluate them.
    After any openpyxl write operation, the workbook's cached cell values
    are stale. This script forces LibreOffice to recalculate every formula,
    then scans the result for errors (#VALUE!, #REF!, #DIV/0!, etc.).

    The Model Spec requires running this after every Phase 1 build step
    and after any Phase 3 audit fix. The Phase 1 master gate includes:
      - "Model recalculated via recalc.py"
      - "recalc.py output confirms no circular references"

Dependencies:
    - openpyxl >= 3.1.0
    - LibreOffice (soffice must be on PATH)
    - gcc (only needed in sandboxed environments; auto-detected)
"""

import json
import os
import platform
import socket
import subprocess
import sys
import tempfile
from pathlib import Path

from openpyxl import load_workbook


# ---------------------------------------------------------------------------
# LibreOffice environment setup
# ---------------------------------------------------------------------------
# In sandboxed VMs (e.g., Claude computer-use), AF_UNIX sockets may be
# blocked. LibreOffice needs them for internal IPC. The shim below intercepts
# socket() calls and falls back to socketpair() when AF_UNIX is unavailable.

_SHIM_SO = Path(tempfile.gettempdir()) / "lo_socket_shim.so"

_SHIM_SOURCE = r"""
#define _GNU_SOURCE
#include <dlfcn.h>
#include <errno.h>
#include <signal.h>
#include <stdio.h>
#include <stdlib.h>
#include <sys/socket.h>
#include <unistd.h>

static int (*real_socket)(int, int, int);
static int (*real_socketpair)(int, int, int, int[2]);
static int (*real_listen)(int, int);
static int (*real_accept)(int, struct sockaddr *, socklen_t *);
static int (*real_close)(int);
static int (*real_read)(int, void *, size_t);

static int is_shimmed[1024];
static int peer_of[1024];
static int wake_r[1024];
static int wake_w[1024];
static int listener_fd = -1;

__attribute__((constructor))
static void init(void) {
    real_socket     = dlsym(RTLD_NEXT, "socket");
    real_socketpair = dlsym(RTLD_NEXT, "socketpair");
    real_listen     = dlsym(RTLD_NEXT, "listen");
    real_accept     = dlsym(RTLD_NEXT, "accept");
    real_close      = dlsym(RTLD_NEXT, "close");
    real_read       = dlsym(RTLD_NEXT, "read");
    for (int i = 0; i < 1024; i++) {
        peer_of[i] = -1;
        wake_r[i]  = -1;
        wake_w[i]  = -1;
    }
}

int socket(int domain, int type, int protocol) {
    if (domain == AF_UNIX) {
        int fd = real_socket(domain, type, protocol);
        if (fd >= 0) return fd;
        int sv[2];
        if (real_socketpair(domain, type, protocol, sv) == 0) {
            if (sv[0] >= 0 && sv[0] < 1024) {
                is_shimmed[sv[0]] = 1;
                peer_of[sv[0]]    = sv[1];
                int wp[2];
                if (pipe(wp) == 0) {
                    wake_r[sv[0]] = wp[0];
                    wake_w[sv[0]] = wp[1];
                }
            }
            return sv[0];
        }
        errno = EPERM;
        return -1;
    }
    return real_socket(domain, type, protocol);
}

int listen(int sockfd, int backlog) {
    if (sockfd >= 0 && sockfd < 1024 && is_shimmed[sockfd]) {
        listener_fd = sockfd;
        return 0;
    }
    return real_listen(sockfd, backlog);
}

int accept(int sockfd, struct sockaddr *addr, socklen_t *addrlen) {
    if (sockfd >= 0 && sockfd < 1024 && is_shimmed[sockfd]) {
        if (wake_r[sockfd] >= 0) {
            char buf;
            real_read(wake_r[sockfd], &buf, 1);
        }
        errno = ECONNABORTED;
        return -1;
    }
    return real_accept(sockfd, addr, addrlen);
}

int close(int fd) {
    if (fd >= 0 && fd < 1024 && is_shimmed[fd]) {
        int was_listener = (fd == listener_fd);
        is_shimmed[fd] = 0;
        if (wake_w[fd] >= 0) {
            char c = 0;
            write(wake_w[fd], &c, 1);
            real_close(wake_w[fd]);
            wake_w[fd] = -1;
        }
        if (wake_r[fd] >= 0) { real_close(wake_r[fd]); wake_r[fd] = -1; }
        if (peer_of[fd] >= 0) { real_close(peer_of[fd]); peer_of[fd] = -1; }
        if (was_listener) _exit(0);
    }
    return real_close(fd);
}
"""


def _needs_shim():
    """Check if AF_UNIX sockets are blocked (sandboxed environment)."""
    try:
        s = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)
        s.close()
        return False
    except OSError:
        return True


def _ensure_shim():
    """Compile the LD_PRELOAD shim if not already cached."""
    if _SHIM_SO.exists():
        return _SHIM_SO
    src = Path(tempfile.gettempdir()) / "lo_socket_shim.c"
    src.write_text(_SHIM_SOURCE)
    subprocess.run(
        ["gcc", "-shared", "-fPIC", "-o", str(_SHIM_SO), str(src), "-ldl"],
        check=True,
        capture_output=True,
    )
    src.unlink()
    return _SHIM_SO


def get_soffice_env():
    """Return an env dict for running LibreOffice headless."""
    env = os.environ.copy()
    env["SAL_USE_VCLPLUGIN"] = "svp"
    if _needs_shim():
        shim = _ensure_shim()
        env["LD_PRELOAD"] = str(shim)
    return env


# ---------------------------------------------------------------------------
# LibreOffice macro for recalculation
# ---------------------------------------------------------------------------

MACRO_DIR_MACOS = "~/Library/Application Support/LibreOffice/4/user/basic/Standard"
MACRO_DIR_LINUX = "~/.config/libreoffice/4/user/basic/Standard"
MACRO_FILENAME = "Module1.xba"

RECALCULATE_MACRO = """<?xml version="1.0" encoding="UTF-8"?>
<!DOCTYPE script:module PUBLIC "-//OpenOffice.org//DTD OfficeDocument 1.0//EN" "module.dtd">
<script:module xmlns:script="http://openoffice.org/2000/script" script:name="Module1" script:language="StarBasic">
    Sub RecalculateAndSave()
      ThisComponent.calculateAll()
      ThisComponent.store()
      ThisComponent.close(True)
    End Sub
</script:module>"""


def has_gtimeout():
    """Check if gtimeout is available (macOS with coreutils)."""
    try:
        subprocess.run(
            ["gtimeout", "--version"], capture_output=True, timeout=1, check=False
        )
        return True
    except (FileNotFoundError, subprocess.TimeoutExpired):
        return False


def setup_libreoffice_macro():
    """Install the RecalculateAndSave macro into LibreOffice's user profile."""
    macro_dir = os.path.expanduser(
        MACRO_DIR_MACOS if platform.system() == "Darwin" else MACRO_DIR_LINUX
    )
    macro_file = os.path.join(macro_dir, MACRO_FILENAME)

    if (
        os.path.exists(macro_file)
        and "RecalculateAndSave" in Path(macro_file).read_text()
    ):
        return True

    if not os.path.exists(macro_dir):
        subprocess.run(
            ["soffice", "--headless", "--terminate_after_init"],
            capture_output=True,
            timeout=10,
            env=get_soffice_env(),
        )
        os.makedirs(macro_dir, exist_ok=True)

    try:
        Path(macro_file).write_text(RECALCULATE_MACRO)
        return True
    except Exception:
        return False


# ---------------------------------------------------------------------------
# Core recalculation + error scan
# ---------------------------------------------------------------------------

EXCEL_ERRORS = [
    "#VALUE!",
    "#DIV/0!",
    "#REF!",
    "#NAME?",
    "#NULL!",
    "#NUM!",
    "#N/A",
    "#CIRC!",
]


def recalc(filename, timeout=30):
    """
    Recalculate an Excel workbook and scan for formula errors.

    Args:
        filename: Path to .xlsx file.
        timeout: Seconds to wait for LibreOffice recalculation.

    Returns:
        dict with status, error counts, and formula count.
    """
    if not Path(filename).exists():
        return {"error": f"File {filename} does not exist"}

    abs_path = str(Path(filename).absolute())

    if not setup_libreoffice_macro():
        return {"error": "Failed to setup LibreOffice macro"}

    cmd = [
        "soffice",
        "--headless",
        "--norestore",
        "vnd.sun.star.script:Standard.Module1.RecalculateAndSave?language=Basic&location=application",
        abs_path,
    ]

    if platform.system() == "Linux":
        cmd = ["timeout", str(timeout)] + cmd
    elif platform.system() == "Darwin" and has_gtimeout():
        cmd = ["gtimeout", str(timeout)] + cmd

    result = subprocess.run(cmd, capture_output=True, text=True, env=get_soffice_env())

    if result.returncode != 0 and result.returncode != 124:
        error_msg = result.stderr or "Unknown error during recalculation"
        if "Module1" in error_msg or "RecalculateAndSave" not in error_msg:
            return {"error": "LibreOffice macro not configured properly"}
        return {"error": error_msg}

    # --- Scan for errors in recalculated values ---
    try:
        wb = load_workbook(filename, data_only=True)

        error_details = {err: [] for err in EXCEL_ERRORS}
        total_errors = 0

        for sheet_name in wb.sheetnames:
            ws = wb[sheet_name]
            for row in ws.iter_rows():
                for cell in row:
                    if cell.value is not None and isinstance(cell.value, str):
                        for err in EXCEL_ERRORS:
                            if err in cell.value:
                                location = f"{sheet_name}!{cell.coordinate}"
                                error_details[err].append(location)
                                total_errors += 1
                                break

        wb.close()

        result = {
            "status": "success" if total_errors == 0 else "errors_found",
            "total_errors": total_errors,
            "error_summary": {},
        }

        for err_type, locations in error_details.items():
            if locations:
                result["error_summary"][err_type] = {
                    "count": len(locations),
                    "locations": locations[:20],
                }

        # --- Count total formulas ---
        wb_formulas = load_workbook(filename, data_only=False)
        formula_count = 0
        for sheet_name in wb_formulas.sheetnames:
            ws = wb_formulas[sheet_name]
            for row in ws.iter_rows():
                for cell in row:
                    if (
                        cell.value
                        and isinstance(cell.value, str)
                        and cell.value.startswith("=")
                    ):
                        formula_count += 1
        wb_formulas.close()

        result["total_formulas"] = formula_count

        return result

    except Exception as e:
        return {"error": str(e)}


# ---------------------------------------------------------------------------
# CLI entry point
# ---------------------------------------------------------------------------

def main():
    if len(sys.argv) < 2:
        print("Usage: python recalc.py <excel_file> [timeout_seconds]")
        print()
        print("Recalculates all formulas in an Excel file using LibreOffice")
        print("headless, then scans for formula errors.")
        print()
        print("Returns JSON with:")
        print("  status         'success' or 'errors_found'")
        print("  total_errors   Total Excel errors found after recalc")
        print("  total_formulas Number of formulas in the workbook")
        print("  error_summary  Breakdown by error type with cell locations")
        print("                 (#VALUE!, #DIV/0!, #REF!, #NAME?, #NULL!,")
        print("                  #NUM!, #N/A, #CIRC!)")
        print()
        print("Examples:")
        print("  python recalc.py model.xlsx          # 30s default timeout")
        print("  python recalc.py model.xlsx 120      # 2min timeout for large models")
        print()
        print("Requirements:")
        print("  - LibreOffice (soffice on PATH)")
        print("  - openpyxl >= 3.1.0")
        sys.exit(1)

    filename = sys.argv[1]
    timeout = int(sys.argv[2]) if len(sys.argv) > 2 else 30

    result = recalc(filename, timeout)
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
