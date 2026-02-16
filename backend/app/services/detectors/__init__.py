from .base import register_detector, list_detectors, run_all_detectors, run_detectors

# Import modules to ensure registration
from .ai_providers import AIProvidersDetector  # noqa: F401
from .telemetry import TelemetryDetector  # noqa: F401
from .test_automation_playwright import PlaywrightDetector  # noqa: F401
from .config_risks import ConfigRisksDetector  # noqa: F401
from .pii import PIIDetector  # noqa: F401
