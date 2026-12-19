"""Read-only hardware toolchain, serial port, SolidWorks and localhost bridge diagnostics."""
import glob
import os
import re
import shutil
import socket

STM32_TOOLS = ("arm-none-eabi-gcc", "openocd", "JLink", "STM32_Programmer_CLI")
BRIDGES = (
    ("rosbridge (127.0.0.1:9090)", 9090),
    ("EDA Bridge (127.0.0.1:9050)", 9050),
)


def _which(name):
    candidates = (name + ".exe", name + ".cmd", name) if os.name == "nt" else (name,)
    return any(shutil.which(cand) for cand in candidates)


def serial_ports():
    """Return sorted serial port names without opening any port."""
    if os.name == "nt":
        try:
            import winreg
            ports = []
            with winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE, r"HARDWARE\DEVICEMAP\SERIALCOMM") as key:
                idx = 0
                while True:
                    try:
                        _, value, _ = winreg.EnumValue(key, idx)
                        if isinstance(value, str) and value.strip():
                            ports.append(value.strip())
                        idx += 1
                    except OSError:
                        break
            return sorted(set(ports))
        except Exception:
            return []
    found = []
    for pattern in ("/dev/ttyUSB*", "/dev/ttyACM*", "/dev/cu.usb*"):
        found.extend(glob.glob(pattern))
    return sorted(set(found))


def solidworks_years():
    """Return sorted installed SolidWorks release years from HKLM (Windows only)."""
    if os.name != "nt":
        return []
    try:
        import winreg
        years = set()
        with winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE, r"SOFTWARE\SolidWorks") as key:
            idx = 0
            while True:
                try:
                    sub = winreg.EnumKey(key, idx)
                    m = re.search(r"SOLIDWORKS\s+(20\d{2})", sub, re.I)
                    if m:
                        years.add(m.group(1))
                    idx += 1
                except OSError:
                    break
        return sorted(years)
    except Exception:
        return []


def probe_port(port, timeout=0.4):
    """Attempt a non-intrusive localhost TCP connect and close immediately without sending bytes."""
    try:
        with socket.create_connection(("127.0.0.1", int(port)), timeout=timeout):
            return True
    except OSError:
        return False


def diagnose(scene="all", servers=None, probe=False):
    """Return read-only diagnostic summary for the given scene and configured servers."""
    servers = servers or {}
    toolchains = {name: _which(name) for name in STM32_TOOLS}
    ports = serial_ports()
    sw_years = solidworks_years()
    warnings = []

    sw_cfg = servers.get("andrewbartels1-solidworksmcp-python")
    if isinstance(sw_cfg, dict) and sw_years:
        args = sw_cfg.get("args", [])
        if isinstance(args, list) and "--year" in args:
            pos = args.index("--year")
            if pos + 1 < len(args):
                cfg_year = str(args[pos + 1])
                if re.fullmatch(r"20\d{2}", cfg_year) and cfg_year not in sw_years:
                    warnings.append(
                        f"SolidWorks 配方参数为 --year {cfg_year}，但本机仅检测到：{', '.join(sw_years)}。"
                    )

    result = {
        "scene": scene or "all",
        "toolchains": toolchains,
        "serial_ports": ports,
        "solidworks_years": sw_years,
        "warnings": warnings,
    }
    if probe:
        result["bridges"] = {label: probe_port(port) for label, port in BRIDGES}
    return result
