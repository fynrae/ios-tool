import subprocess
import time
from . import credentials
from colorama import Fore, init as colorama_init

colorama_init()

def log(level, message):
    if level == "error":
        print(f"{Fore.RED}[-] {message}{Fore.RESET}")
    elif level == "warning":
        print(f"{Fore.YELLOW}[!] {message}{Fore.RESET}")
    elif level == "success":
        print(f"{Fore.GREEN}[+] {message}{Fore.RESET}")
    elif level == "info":
        print(f"{Fore.RESET}[*] {message}")
    else:
        raise RuntimeError(f"unknown log level: {level}")

def start_iproxy(port):
    log("info", f"starting iproxy with port {port}")
    
    process = subprocess.Popen(
        ["iproxy", str(port), "22"],
        stdout = subprocess.DEVNULL,
        stderr = subprocess.PIPE,
        text = True,
    )

    attempts = 3
    delay = 0.1
    for _ in range(attempts):
        time.sleep(delay)

        if process.poll() is not None:
            _, err = process.communicate()
            log("error", f"iproxy failed to start: {(err or '').strip()}")
            return None

    log("success", "iproxy successfully started")
    return process

def stop_iproxy(process):
    log("info", "stopping iproxy")

    if process is None:
        log("warning", "iproxy process is None")
        return

    process.terminate()
    try:
        process.wait(timeout=3)
    except subprocess.TimeoutExpired:
        process.kill()
        process.wait()
    log("success", "terminated iproxy")

def run_usb(command, port):
    log("info", f"executing '{command}' on connected device on port {port}")

    process = subprocess.Popen(
        [
            "sshpass", "-p", credentials.PHONE_PASSWORD,
            "ssh", 
            "-p", str(port), 
            "-o", "StrictHostKeyChecking=no", 
            "-o", "UserKnownHostsFile=/dev/null",
            "root@localhost", command,
        ],
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        text = True,
    )

    out, err = process.communicate()
    if process.returncode != 0:
        log("error", f"command failed ({process.returncode}): {err.strip()}")
    else:
        log("success", "command executed successfully")

    return process.returncode, out, err

def push_usb(file, path, port):
    log("info", f"pushing '{file}' to '{path}' on connected device on port {port}")

    process = subprocess.Popen(
        [
            "sshpass", "-p", credentials.PHONE_PASSWORD,
            "scp",
            "-P", str(port),
            "-o", "StrictHostKeyChecking=no",
            "-o", "UserKnownHostsFile=/dev/null",
            file,
            f"root@localhost:{path}",
        ],
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        text=True,
    )

    out, err = process.communicate()
    if process.returncode != 0:
        log("error", f"push failed ({process.returncode}): {err.strip()}")
    else:
        log("success", "file pushed successfully")

    return process.returncode, out, err