import json
import logging
import os
from urllib.parse import urljoin

import requests
from bs4 import BeautifulSoup
from PIL import Image  # Importing Pillow for image processing
from PIL import ImageEnhance, ImageFilter

# Logger Configuration
logging.basicConfig(
    level=logging.INFO, format="%(asctime)s - %(levelname)s - %(message)s"
)
logger = logging.getLogger(__name__)


# Core Domain Logic
class LogoDownloader:
    """Class to handle downloading logos from websites"""

    @staticmethod
    def fetch_logo_url(url):
        try:
            response = requests.get(url, timeout=10)
            response.raise_for_status()
            soup = BeautifulSoup(response.content, "html.parser")

            # Check for <link rel="icon"> or <link rel="shortcut icon">
            logo_tag = soup.find("link", rel="icon") or soup.find(
                "link", rel="shortcut icon"
            )
            logo_url = logo_tag.get("href") if logo_tag else None

            # Validate logo_url
            if logo_url and not logo_url.startswith(("http:", "https:")):
                logo_url = urljoin(url, logo_url)

            # Check for <meta property="og:image"> if favicon not found
            if not logo_url:
                og_image = soup.find("meta", property="og:image")
                if og_image and og_image.get("content"):
                    logo_url = og_image.get("content")

            # Fallback to default favicon path if no logo found
            if not logo_url:
                parsed_url = requests.utils.urlparse(url)
                logo_url = f"{parsed_url.scheme}://{parsed_url.netloc}/favicon.ico"

            # Validate URL again
            if not logo_url.startswith(("http:", "https:")):
                return None  # Return None if URL is invalid
            return logo_url
        except requests.RequestException as e:
            logger.error("Error fetching logo URL from %s: %s", url, e)
            return None

    @staticmethod
    def download_logo_file(logo_url, save_path):
        try:
            logger.info("trying for %s\n", logo_url)
            response = requests.get(logo_url)
            response.raise_for_status()
            with open(save_path, "wb") as file:
                file.write(response.content)
            return True
        except requests.RequestException as e:
            logger.error("Error downloading logo file from \n%s: \n%s", logo_url, e)
            return False


class ImageProcessor:
    """Class to handle image processing"""

    @staticmethod
    def resize_logo(image_path, output_size=(256, 256)):
        try:
            with Image.open(image_path) as img:
                img = img.resize(
                    output_size, Image.Resampling.LANCZOS
                )  # Use Resampling.LANCZOS
                img.save(image_path)  # Save the resized image to the same path
            logger.info("Logo resized and saved at %s", image_path)
        except Exception as e:
            logger.error("Error resizing logo %s: %s", image_path, e)

    @staticmethod
    def improve_resolution(image_path, scale_factor=2):
        """
        Improves the resolution of an image by scaling it up and applying sharpening.

        :param image_path: Path to the image file.
        :param scale_factor: Factor by which to scale the image dimensions.
        """
        try:
            with Image.open(image_path) as img:
                # Scale up the image
                new_width = int(img.width * scale_factor)
                new_height = int(img.height * scale_factor)
                img = img.resize((new_width, new_height), Image.Resampling.LANCZOS)

                # Apply sharpening filter
                img = img.filter(
                    ImageFilter.UnsharpMask(radius=2, percent=150, threshold=3)
                )

                # Save the improved image
                img.save(image_path)
                logger.info(
                    "Resolution improved and sharpened for %s. New size: %dx%d",
                    image_path,
                    new_width,
                    new_height,
                )
        except Exception as e:
            logger.error("Error improving resolution for %s: %s", image_path, e)

    @staticmethod
    def process_directory(directory_path, scale_factor=2):
        """
        Processes all images in a directory to improve their resolution.

        :param directory_path: Path to the directory containing images.
        :param scale_factor: Factor by which to scale the image dimensions.
        """
        try:
            for file_name in os.listdir(directory_path):
                file_path = os.path.join(directory_path, file_name)
                if os.path.isfile(file_path) and file_name.lower().endswith(
                    (".png", ".jpg", ".jpeg")
                ):
                    logger.info("Processing image: %s", file_name)
                    ImageProcessor.improve_resolution(file_path, scale_factor)
        except Exception as e:
            logger.error("Error processing directory %s: %s", directory_path, e)


# Interface for Data Access
class JSONDataLoader:
    @staticmethod
    def load_data(file_path):
        try:
            with open(file_path, "r", encoding="utf-8") as json_file:
                return json.load(json_file)
        except (FileNotFoundError, json.JSONDecodeError) as e:
            logger.error("Error loading JSON data from %s: %s", file_path, e)
            return []


# Application Logic
class LogoService:
    def __init__(self, downloader, data_loader, image_processor):
        self.downloader = downloader
        self.data_loader = data_loader
        self.image_processor = image_processor

    def process_logos(self, json_file_path, output_folder, output_size=(256, 256)):
        if not os.path.exists(output_folder):
            os.makedirs(output_folder)

        data = self.data_loader.load_data(json_file_path)

        for entry in data:
            business_name = entry.get("business_name")
            business_url = entry.get("website_url")

            if not business_name or not business_url:
                logger.warning("Skipping invalid entry: %s", entry)
                continue

            logo_save_path = os.path.join(output_folder, f"{business_name}.png")

            logo_url = self.downloader.fetch_logo_url(business_url)
            if logo_url and not logo_url.startswith(("http:", "https:")):
                logo_url = urljoin(business_url, logo_url)

            if logo_url and self.downloader.download_logo_file(
                logo_url, logo_save_path
            ):
                logger.info(
                    "Logo for %s downloaded and saved as %s",
                    business_name,
                    logo_save_path,
                )
                self.image_processor.resize_logo(
                    logo_save_path, output_size
                )  # Resize the downloaded logo

                self.image_processor.improve_resolution(logo_save_path)
            else:
                logger.warning(
                    "No logo found for %s or failed to download.", business_name
                )


# Main Execution
if __name__ == "__main__":
    json_file_path = os.path.join(os.getcwd(), "companies.json")
    output_folder = os.path.join(os.getcwd(), "logos")

    # Initialize services
    downloader = LogoDownloader()
    data_loader = JSONDataLoader()
    image_processor = ImageProcessor()
    logo_service = LogoService(downloader, data_loader, image_processor)

    try:
        logo_service.process_logos(
            json_file_path, output_folder, output_size=(256, 256)
        )
    except Exception as e:
        logger.error("Could not process logos: %s", e)
