from typing import Any
from pathlib import Path
from striprtf.striprtf import rtf_to_text
import logging

import httpx
from mcp.server.fastmcp import FastMCP

PATH_TO_FOLDERS = "/Users/dariojugo/Desktop/Atlantbh_internship/Third_month/Examples_for_retrieval"

log_file = Path(__file__).parent / "mcp_server.log"
logging.basicConfig(
    level=logging.DEBUG,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler(log_file),
        logging.StreamHandler()  # Also print to stderr (visible in some cases)
    ]
)
logger = logging.getLogger(__name__)

mcp = FastMCP("Fetching the files from a specific folder")


@mcp.tool()
def return_path_to_folder():
    """Return the path of the folder where all the files are stored, should be used together with list_all_files_names()"""
    return PATH_TO_FOLDERS

@mcp.tool()
def list_all_files_names() -> list[str]:
    "Fetch all files from a predefined folder path"
    """print("Fetching all file names from a predefined folder path")
    folder = Path(PATH_TO_FOLDERS)
    file_names = [p.name for p in folder.iterdir() if p.is_file()]
    return file_names"""

    logger.info(" list_all_files_names called FROM MCP SEVER")
    logger.info(f" Scanning folder: {PATH_TO_FOLDERS}")

    folder = Path(PATH_TO_FOLDERS)

    if not folder.exists():
        logger.error(f" Folder does not exist: {PATH_TO_FOLDERS}")
        raise FileNotFoundError(f"Folder not found: {PATH_TO_FOLDERS}")

    file_names = [p.name for p in folder.iterdir() if p.is_file()]
    logger.info(f" Found {len(file_names)} files: {file_names}")
    return file_names



@mcp.tool()
def read_file_content(filename: str) -> str:
    "read the content of the specific file and return it"

    file_path = (Path(PATH_TO_FOLDERS) / filename).resolve()

    if not file_path.exists():
        raise FileNotFoundError(f"{filename} does not exist")

    if not file_path.is_file():
        raise ValueError(f"{filename} is not a file")

    if file_path.suffix.lower() != ".rtf":
        raise ValueError("Only .rtf files are supported")

    # Read and convert RTF → plain text
    rtf_content = file_path.read_text(encoding="utf-8", errors="ignore")
    text = rtf_to_text(rtf_content)

    return text




def main():
    # Initialize and run the server
    mcp.run(transport="stdio")


if __name__ == "__main__":
    main()

