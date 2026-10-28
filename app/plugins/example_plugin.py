"""مثال إضافة حقيقية: أوامر إضافية - انسخه كقالب لإضافاتك."""
PLUGIN_NAME = "Example Tools"

def register(api):
    def cmd_time(intent):
        from datetime import datetime
        return True, f"الساعة الآن {datetime.now():%H:%M}"
    api.register_command("tell_time", cmd_time)
    api.log.info("Example Tools registered: tell_time")
