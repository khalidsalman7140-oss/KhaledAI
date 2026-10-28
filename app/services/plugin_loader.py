"""نظام Plugins: يحمّل ملفات app/plugins/*.py تلقائيًا ويسجل أوامرها.

كل plugin يعرّف: PLUGIN_NAME و register(api) - السوق يبيع الإضافات.
"""
import importlib.util
import traceback
from pathlib import Path

from app.core.logger import get_logger

log = get_logger("plugins")


class PluginAPI:
    """الواجهة التي يمنحها النظام للإضافات - محدودة وآمنة."""

    def __init__(self, register_command, get_setting, set_setting, log):
        self.register_command = register_command   # (name, handler)
        self.get_setting = get_setting
        self.set_setting = set_setting
        self.log = log


def load_plugins(api: PluginAPI) -> list:
    """يحمّل كل الإضافات ويعيد قائمة بالمحمّلة. فشل واحد لا يوقف البقية."""
    loaded = []
    plugins_dir = Path(__file__).resolve().parent.parent / "plugins"
    plugins_dir.mkdir(exist_ok=True)
    for f in sorted(plugins_dir.glob("*.py")):
        if f.name.startswith("_"):
            continue
        try:
            spec = importlib.util.spec_from_file_location(f.stem, f)
            mod = importlib.util.module_from_spec(spec)
            spec.loader.exec_module(mod)
            mod.register(api)
            loaded.append(getattr(mod, "PLUGIN_NAME", f.stem))
            log.info("Plugin loaded: %s", f.stem)
        except Exception:
            log.error("Plugin failed: %s\n%s", f.name, traceback.format_exc())
    return loaded
