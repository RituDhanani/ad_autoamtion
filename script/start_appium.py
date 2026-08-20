import os
import signal
import subprocess
import time

BASE_APPIUM_PORT = 4723
BASE_SYSTEM_PORT = 8200
BASE_CHROME_PORT = 9500
PORT_RELEASE_TIMEOUT_SECONDS = 10


def _listening_process_ids(port):
    """Return process IDs that are listening on a local TCP port."""
    if os.name == "nt":
        return _windows_listening_process_ids(port)

    result = subprocess.run(
        ["lsof", "-nP", f"-iTCP:{port}", "-sTCP:LISTEN", "-t"],
        capture_output=True,
        text=True,
        check=False,
    )
    return [int(pid) for pid in result.stdout.split() if pid.isdigit()]


def _windows_listening_process_ids(port):
    """Find listening TCP process IDs on Windows using the built-in netstat."""
    result = subprocess.run(
        ["netstat", "-ano", "-p", "TCP"],
        capture_output=True,
        text=True,
        check=False,
    )
    process_ids = set()
    for line in result.stdout.splitlines():
        fields = line.split()
        # Windows netstat format: TCP local-address foreign-address STATE PID
        if len(fields) != 5 or fields[0].upper() != "TCP":
            continue
        local_address, state, process_id = fields[1], fields[3], fields[4]
        if (
            state.upper() == "LISTENING"
            and local_address.rsplit(":", 1)[-1] == str(port)
            and process_id.isdigit()
        ):
            process_ids.add(int(process_id))
    return sorted(process_ids)


def _stop_process(process_id, describe, port, force=False):
    """Stop a port owner on the current operating system."""
    if os.name == "nt":
        command = ["taskkill", "/PID", str(process_id), "/T"]
        if force:
            command.append("/F")
        result = subprocess.run(command, capture_output=True, text=True, check=False)
        if result.returncode and process_id in _listening_process_ids(port):
            detail = result.stderr.strip() or result.stdout.strip()
            raise RuntimeError(
                f"Cannot stop PID {process_id} using {describe} port {port}. {detail}"
            )
        return

    try:
        os.kill(process_id, signal.SIGKILL if force else signal.SIGTERM)
    except ProcessLookupError:
        pass
    except PermissionError as error:
        action = "force-stop" if force else "stop"
        raise RuntimeError(
            f"Cannot {action} PID {process_id} using {describe} port {port}. "
            "Stop it manually, then run the script again."
        ) from error


def _is_port_free(port):
    return not _listening_process_ids(port)


def _release_port(port, describe):
    """Stop listeners on *port* and wait until the port is available.

    A stale Appium, UiAutomator2, or ChromeDriver process can survive a previous
    interrupted run.  Those processes must be stopped before assigning the same
    port to the next device run.
    """
    process_ids = _listening_process_ids(port)
    if not process_ids:
        return

    print(f"[preflight] Releasing {describe} port {port} (PID(s): {process_ids})")
    for process_id in process_ids:
        _stop_process(process_id, describe, port)

    deadline = time.monotonic() + PORT_RELEASE_TIMEOUT_SECONDS
    while time.monotonic() < deadline:
        if _is_port_free(port):
            return
        time.sleep(0.25)

    # Appium child processes occasionally ignore SIGTERM while Android tooling
    # is shutting down.  Force-stop only the remaining listener for this port.
    remaining_process_ids = _listening_process_ids(port)
    for process_id in remaining_process_ids:
        _stop_process(process_id, describe, port, force=True)

    deadline = time.monotonic() + 2
    while time.monotonic() < deadline:
        if _is_port_free(port):
            return
        time.sleep(0.1)

    raise RuntimeError(f"{describe} port {port} is still in use after cleanup.")


def prepare_ports(device_configs):
    """Ensure all ports needed by the upcoming device run are available."""
    port_assignments = []
    for config in device_configs:
        device = config["udid"]
        port_assignments.extend(
            [
                (config["appium_port"], f"Appium ({device})"),
                (config["system_port"], f"UiAutomator2 system ({device})"),
                (config["chrome_port"], f"ChromeDriver ({device})"),
            ]
        )

    seen_ports = set()
    for port, description in port_assignments:
        if port in seen_ports:
            raise ValueError(f"Port {port} is assigned more than once in this run.")
        seen_ports.add(port)
        _release_port(port, description)


def get_connected_devices():
    output = subprocess.check_output(["adb", "devices"]).decode()

    devices = []

    for line in output.splitlines()[1:]:
        if "\tdevice" in line:
            devices.append(line.split()[0])

    return devices

def get_device_configs():
    devices = get_connected_devices()

    configs = []

    for i, udid in enumerate(devices):
        configs.append(
            {
                "udid": udid,
                "appium_port": BASE_APPIUM_PORT + (i * 1),
                "system_port": BASE_SYSTEM_PORT + i,
                "chrome_port": BASE_CHROME_PORT + i,
            }
        )

    return configs


def start_appium_servers(devices_configs, log_callback=None):
    # Run this once, before any Appium process is started, so stale listeners
    # from a prior run cannot collide with a device's assigned ports.
    prepare_ports(devices_configs)

    processes = []

    for config in devices_configs:
        udid = config["udid"]
        appium_port = config["appium_port"]

        message = f"Starting Appium on port {appium_port}"
        if log_callback:
            log_callback(udid, message)
        else:
            print(f"[{udid}] {message}")

        process = subprocess.Popen(
            [
                "appium",
                "-p",
                str(appium_port),
            ],
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
        )

        processes.append(process)

    return processes
