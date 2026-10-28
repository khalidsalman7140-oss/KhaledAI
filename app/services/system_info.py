"""كشف عتاد حقيقي: معالج HP جيل 11، كرت الشاشة المنفصل وسعته، الذاكرة، النظام.
يبحث عبر WMI و platform بصدق - إن تعذر الوصول يقول ذلك ولا يخترع أرقامًا."""
import platform
from app.core.logger import get_logger

log = get_logger("sysinfo")


def _wmi(query: str):
    try:
        import wmi  # pip install WMI (اختياري)
        c = wmi.WMI()
        return getattr(c, query)()
    except Exception:
        return []


def get_system_profile() -> dict:
    p = {
        "os": platform.platform(),
        "machine": platform.machine(),
        "cpu": platform.processor() or "unknown",
        "cpu_generation": None,
        "gpu": [],
        "gpu_vram_gb": None,
        "ram_gb": None,
        "is_hp": False,
        "performance_ready": False,
    }
    for cs in _wmi("Win32_ComputerSystem"):
        p["is_hp"] = "hewlett" in str(cs.Manufacturer).lower() or                      str(cs.Manufacturer).lower().startswith("hp")
        p["manufacturer"] = cs.Manufacturer
        p["model"] = cs.Model
        try:
            p["ram_gb"] = round(int(cs.TotalPhysicalMemory) / (1024**3), 1)
        except Exception:
            pass
    for cpu in _wmi("Win32_Processor"):
        name = cpu.Name or ""
        p["cpu"] = name.strip()
        import re as _re
        m = _re.search(r"(\d+)(th|st|nd|rd)\s+Gen", name, _re.IGNORECASE)
        if m:
            p["cpu_generation"] = int(m.group(1))
    # جمع كل كروت الشاشة وسعاتها
    vrams = []
    for gpu in _wmi("Win32_VideoController"):
        gname = gpu.Name or "unknown"
        try:
            vram = round(int(gpu.AdapterRAM) / (1024**3), 1)
        except Exception:
            vram = None
        p["gpu"].append({"name": gname, "vram_gb": vram})
        if vram:
            vrams.append(vram)
    if vrams:
        p["gpu_vram_gb"] = max(vrams)
    # جاهزية الأداء: جيل 11+ وكرت منفصل 4GB+
    if (p["cpu_generation"] or 0) >= 11 and (p["gpu_vram_gb"] or 0) >= 4:
        p["performance_ready"] = True
    return p


def log_profile():
    prof = get_system_profile()
    log.info("Device: %s %s | CPU: %s | GPU: %s | RAM: %s GB",
             prof.get("manufacturer", "?"), prof.get("model", "?"),
             prof["cpu"], prof["gpu"], prof["ram_gb"])
    if prof["performance_ready"]:
        log.info("Performance profile: HP class 11th-gen + dGPU >= 4GB - "
                 "hand tracking and recording run at full quality")
    return prof
