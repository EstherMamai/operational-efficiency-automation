# Updated Push to Power BI Script
import os
import shutil
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).parent.parent))

from utils.logger import get_logger
from utils.exceptions import ExportError
from config import DATA_FILES, DASHBOARD_DIR

logger = get_logger(__name__)


def export_to_powerbi():
    """
    Export cleaned data to Power BI dashboard folder.
    
    Raises:
        ExportError: If export fails
    """
    src = DATA_FILES["cleaned"]
    dst = DATA_FILES["dashboard_export"]
    
    # Ensure source exists
    if not src.exists():
        raise ExportError(
            f"Source file not found: {src}",
            destination=str(dst)
        )
    
    # Ensure destination directory exists
    dst.parent.mkdir(parents=True, exist_ok=True)
    
    try:
        shutil.copy(src, dst)
        logger.info(f"✅ Data exported to Power BI dashboard: {dst}")
        
        # Log file info
        file_size = dst.stat().st_size
        logger.info(f"   File size: {file_size:,} bytes")
        
    except Exception as e:
        raise ExportError(
            f"Failed to export data: {e}",
            destination=str(dst)
        )


if __name__ == "__main__":
    try:
        export_to_powerbi()
        print("✅ Data exported for Power BI dashboard.")
    except ExportError as e:
        print(f"❌ Export failed: {e}")
        sys.exit(1)