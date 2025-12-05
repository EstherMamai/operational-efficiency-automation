# Updated Fetch Data Script
import os
import shutil
import pandas as pd
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).parent.parent))

from utils.logger import get_logger
from utils.exceptions import DataProcessingError
from config import DATA_FILES, DATA_DIR

logger = get_logger(__name__)


def load_excel_files():
    """
    Load and combine data from all Excel source files.
    
    Returns:
        pd.DataFrame: Combined data from all sources
    """
    dataframes = []
    
    source_files = {
        "sales": DATA_FILES.get("sales"),
        "operations": DATA_FILES.get("operations"),
        "finance": DATA_FILES.get("finance"),
    }
    
    for name, path in source_files.items():
        if path and path.exists():
            try:
                df = pd.read_excel(path)
                df["Department"] = name  # Add department column
                dataframes.append(df)
                logger.info(f"✅ Loaded {len(df)} records from {path.name}")
            except Exception as e:
                logger.error(f"❌ Failed to load {path}: {e}")
        else:
            logger.warning(f"⚠️ Source file not found: {name}")
    
    if not dataframes:
        raise DataProcessingError("No data files found to process")
    
    # Combine all dataframes
    combined = pd.concat(dataframes, ignore_index=True)
    logger.info(f"📊 Combined {len(combined)} total records from {len(dataframes)} sources")
    
    return combined


def save_combined_data(df: pd.DataFrame):
    """Save combined data to CSV."""
    output_path = DATA_FILES["combined"]
    output_path.parent.mkdir(parents=True, exist_ok=True)
    
    df.to_csv(output_path, index=False)
    logger.info(f"💾 Saved combined data to {output_path}")


def fetch_data():
    """Main function to fetch and combine data from all sources."""
    logger.info("🔄 Starting data fetch process...")
    
    try:
        # Load and combine data
        combined_df = load_excel_files()
        
        # Save combined data
        save_combined_data(combined_df)
        
        logger.info("✅ Data fetch completed successfully")
        return combined_df
        
    except Exception as e:
        logger.error(f"❌ Data fetch failed: {e}")
        raise


if __name__ == "__main__":
    try:
        df = fetch_data()
        print(f"✅ Fetched {len(df)} records from source files")
    except Exception as e:
        print(f"❌ Error: {e}")
        sys.exit(1)