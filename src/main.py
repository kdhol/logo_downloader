import json
import logging
import os
from urllib.parse import urljoin

import requests
from bs4 import BeautifulSoup

# Logger Configuration
# Set up logging to capture important information and errors for debugging and monitoring
logging.basicConfig(
    level=logging.INFO, format="%(asctime)s - %(levelname)s - %(message)s"
)
logger = logging.getLogger(__name__)


# Core Domain Logic
class LogoDownloader:
    """Class to handle downloading logos from websites"""

    @staticmethod
    def fetch_logo_url(url):
        # Fetch the logo URL from a website
        try:
            response = requests.get(url)  # Send HTTP GET request to the website
            response.raise_for_status()  # Raise an error if the HTTP response indicates failure
            soup = BeautifulSoup(
                response.content, "html.parser"
            )  # Parse the website's HTML content

            # Look for logo links with rel="icon" or rel="shortcut icon"
            logo_tag = soup.find("link", rel="icon") or soup.find(
                "link", rel="shortcut icon"
            )
            return (
                logo_tag.get("href") if logo_tag else None
            )  # Return the logo URL or None if not found
        except requests.RequestException as e:
            logger.error(
                "Error fetching logo URL from %s: %s".format(url, e)
            )  # Log error if request fails
            return None

    @staticmethod
    def download_logo_file(logo_url, save_path):
        # Download the logo file from the URL
        try:
            response = requests.get(
                logo_url
            )  # Send HTTP GET request to fetch the logo file
            response.raise_for_status()  # Raise an error if the HTTP response indicates failure
            with open(
                save_path, "wb"
            ) as file:  # Save the logo file to the specified path
                file.write(response.content)
            return True  # Return True if download and save were successful
        except requests.RequestException as e:
            logger.error(
                f"Error downloading logo file from {logo_url}: {e}"
            )  # Log error if download fails
            return False


# Interface for Data Access
class JSONDataLoader:
    """Class to handle loading data from JSON files"""

    @staticmethod
    def load_data(file_path):
        """Load JSON data from the specified file path"""
        try:
            with open(
                file_path, "r", encoding="utf-8"
            ) as json_file:  # Open the JSON file in read mode
                return json.load(json_file)  # Parse and return the JSON data
        except (FileNotFoundError, json.JSONDecodeError) as e:
            # Log error if file is missing or invalid
            logger.error("Error loading JSON data from %s: %s", file_path, e)
            return []  # Return an empty list if loading fails


# Application Logic
class LogoService:
    """Class to manage the overall logo downloading process"""

    def __init__(self, downloader, data_loader):
        self.downloader = downloader  # Dependency for downloading logos
        self.data_loader = data_loader  # Dependency for loading JSON data

    def process_logos(self, json_file_path, output_folder):
        """Main method to process logos from JSON file and save them to the output folder"""

        if not os.path.exists(output_folder):
            os.makedirs(output_folder)  # Create the output folder if it doesn't exist

        data = self.data_loader.load_data(
            json_file_path
        )  # Load data from the JSON file

        for entry in data:  # Iterate through each entry in the JSON data
            business_name = entry.get("business_name")  # Get the business name
            business_url = entry.get("website_url")  # Get the business URL

            if not business_name or not business_url:
                logger.warning(
                    "Skipping invalid entry: %s", entry
                )  # Log a warning for missing name or URL
                continue

            logo_save_path = os.path.join(
                output_folder, f"{business_name}.png"
            )  # Path to save the logo file

            logo_url = self.downloader.fetch_logo_url(
                business_url
            )  # Fetch the logo URL from the business website
            if logo_url and not logo_url.startswith(("http:", "https:")):
                logo_url = urljoin(
                    business_url, logo_url
                )  # Convert relative URLs to absolute URLs

            if logo_url and self.downloader.download_logo_file(
                logo_url, logo_save_path
            ):
                logger.info(
                    "Logo for %s downloaded and saved as %s",
                    business_name,
                    logo_save_path,
                )  # Log success
            else:
                logger.warning(
                    "No logo found for %s or failed to download.", business_name
                )  # Log failure


# Main Execution
if __name__ == "__main__":
    # Specify the path to your JSON file and desired folder name
    json_file_path = "companies.json"  # JSON file containing business data
    output_folder = "logos"  # Folder to save downloaded logos

    # Initialize services
    downloader = LogoDownloader()  # Create an instance of LogoDownloader
    data_loader = JSONDataLoader()  # Create an instance of JSONDataLoader
    logo_service = LogoService(
        downloader, data_loader
    )  # Create an instance of LogoService

    # Execute logo processing
    logo_service.process_logos(json_file_path, output_folder)  # Start the process
