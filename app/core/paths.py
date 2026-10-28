"""مسارات المشروع المركزية - تُنشأ تلقائيًا عند الاستيراد."""
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent.parent.parent

DATA_DIR = PROJECT_ROOT / "data"
LOGS_DIR = PROJECT_ROOT / "logs"
SCREENSHOTS_DIR = PROJECT_ROOT / "screenshots"
RECORDINGS_DIR = PROJECT_ROOT / "recordings"
SECURITY_EVENTS_DIR = PROJECT_ROOT / "security_events"
ASSETS_DIR = PROJECT_ROOT / "assets"
TESTS_DIR = PROJECT_ROOT / "tests"
DOCS_DIR = PROJECT_ROOT / "docs"
ENV_FILE = PROJECT_ROOT / ".env"

REQUIRED_DIRS = [
    DATA_DIR, LOGS_DIR, SCREENSHOTS_DIR, RECORDINGS_DIR,
    SECURITY_EVENTS_DIR, ASSETS_DIR, TESTS_DIR, DOCS_DIR,
]

DB_PATH = DATA_DIR / "khaled_ai.db"


def ensure_directories() -> list:
    """ينشئ كل المجلدات المطلوبة ويعيد قائمة بالمجلدات التي أُنشئت الآن."""
    created = []
    for d in REQUIRED_DIRS:
        if not d.exists():
            d.mkdir(parents=True, exist_ok=True)
            created.append(d.name)
    return created
