import csv
import random
import os
import sys
import logging
from time import sleep
from urllib.parse import urlparse

from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.chrome.service import Service
from selenium.webdriver.common.action_chains import ActionChains

# ------------------------
# Logging Configuration
# ------------------------
logger = logging.getLogger()
logger.setLevel(logging.INFO)

# File handler
file_handler = logging.FileHandler('opentable_debug.log', mode='a')
file_handler.setLevel(logging.DEBUG)
file_formatter = logging.Formatter('%(asctime)s - %(levelname)s - %(message)s')
file_handler.setFormatter(file_formatter)
logger.addHandler(file_handler)

# Stream handler (console)
stream_handler = logging.StreamHandler(sys.stdout)
stream_handler.setLevel(logging.DEBUG)
stream_formatter = logging.Formatter('%(levelname)s - %(message)s')
stream_handler.setFormatter(stream_formatter)
logger.addHandler(stream_handler)

logger.info("Starting OpenTable scraper.")

chromedriver_path = "D:\chromedriver-win64\chromedriver.exe"
# ------------------------
# CONFIGURATION
# ------------------------
BROWSER_URL = "https://brd-customer-hl_4e45e047-zone-scraping_browser_opentable:ux1lp1jc2fu7@brd.superproxy.io:9515"
options = webdriver.ChromeOptions()
options.headless = False  # Set to True for headless mode
prefs = {"profile.managed_default_content_settings.images": 2}
options.add_experimental_option("prefs", prefs)

csv_file_name = "hotel.csv"
processed_links = set()
header = ["Name", "Opentable URL", "Phone", "Website", "Rating", "Price", "Cuisine", "Address", "Hours", "MetroId", "Page"]

# Load already processed links if CSV exists.
if os.path.exists(csv_file_name):
    with open(csv_file_name, mode='r', newline='', encoding='utf-8') as f:
        reader = csv.reader(f)
        next(reader, None)
        for row in reader:
            if len(row) > 1:
                processed_links.add(row[1])
logger.info(f"Loaded {len(processed_links)} processed links from CSV.")

# ------------------------
# Utility Functions
# ------------------------
def get_text(driver, xpath, description="element"):
    try:
        element = WebDriverWait(driver, 20).until(
            EC.presence_of_element_located((By.XPATH, xpath))
        )
        text = element.text.strip()
        logger.debug(f"Found {description}: {text}")
        return text
    except Exception as ex:
        logger.warning(f"Could not get {description} using xpath '{xpath}'. Exception: {ex}")
        return "NaN"

def wait_for_header(driver):
    try:
        header_elem = WebDriverWait(driver, 20).until(
            EC.presence_of_element_located((By.XPATH, '//h1'))
        )
        header_text = header_elem.text.strip()
        logger.info(f"Found restaurant name: {header_text}")
        return header_text
    except Exception as ex:
        logger.warning(f"Could not get restaurant name. Exception: {ex}")
        return "NaN"

def extract_phone(driver):
    try:
        # Find the "Phone number" span element
        phone_label = driver.find_element(By.XPATH, "//span[text()='Phone number']")

        # Find the following sibling div that contains the phone number
        phone_number = phone_label.find_element(By.XPATH, "./following-sibling::div").text
        
        return phone_number
    except Exception as ex:
        logger.warning(f"Could not extract Phone. Exception: {ex}")
        return "NaN"
    
def extract_website(driver):
    try:
       # Find the "Phone number" span element
        website_label = driver.find_element(By.XPATH, "//span[text()='Website']")

        website_div = website_label.find_element(By.XPATH, "./following-sibling::div")
        website_url = website_div.get_attribute("textContent").strip()
        
        return website_url
    except Exception as ex:
        logger.warning(f"Could not extract Website. Exception: {ex}")
        return "NaN"

def extract_rating(driver):
    try:
        # Find the restaurant overview header using the data-test attribute
        overview_header = driver.find_element(By.XPATH, "//*[@data-test='restaurant-overview-header']")

        # Locate the review section using the data-test attribute
        reviews_element = overview_header.find_element(By.XPATH, ".//*[@data-test='icReview']/following-sibling::span")

        # Extract and print the number of reviews
        num_reviews = reviews_element.text.split()[0]  # Extract just the number
        
        return num_reviews
    except:
        try:
            review_header = driver.find_element(By.XPATH, "//span[@data-test='reviews-count']")
            # Extract and print the number of reviews
            num_reviews_2 = review_header.text.split()[0]  # Extract just the number
        
            return num_reviews_2
        except Exception as ex:
            logger.warning(f"Could not extract Rating. Exception: {ex}")
        return "NaN"

def extract_address(driver):
    try:
        location_label = driver.find_element(By.XPATH, "//span[text()='Location']")
        location = location_label.find_element(By.XPATH, "./following-sibling::div").text
        
        return location
    except Exception as ex:
        logger.warning(f"Could not extract price. Exception: {ex}")
        return "NaN"

def extract_price(driver):
    try:
        price_label = driver.find_element(By.XPATH, "//span[text()='Price']")
        price = price_label.find_element(By.XPATH, "./following-sibling::div").text
        
        return price
    except Exception as ex:
        logger.warning(f"Could not extract price. Exception: {ex}")
        return "NaN"

def extract_cuisine(driver):
    try:
        cuisine_label = driver.find_element(By.XPATH, "//span[text()='Cuisines']")
        cuisine = cuisine_label.find_element(By.XPATH, "./following-sibling::div").text
        
        return cuisine
    except Exception as ex:
        logger.warning(f"Could not extract cuisine. Exception: {ex}")
        return "NaN"

def extract_hours(driver):
    try:
        hour_label = driver.find_element(By.XPATH, "//span[text()='Hours of operation']")
        hour = hour_label.find_element(By.XPATH, "./following-sibling::div").text
        
        return hour
    except Exception as ex:
        logger.warning(f"Could not extract hour. Exception: {ex}")
        return "NaN"

def get_restaurant_url_from_card(card):
    """
    Extracts the restaurant URL from a restaurant card.
    Tries several strategies:
      1. Look for an anchor with data-test "res-card-name".
      2. Look for any anchor whose href starts with "https://www.opentable.com/r/".
    """
    try:
        link_elem = WebDriverWait(card, 5).until(
            EC.presence_of_element_located((By.XPATH, './/a[@data-test="res-card-name"]'))
        )
        url = link_elem.get_attribute("href").split('?')[0]
        logger.debug(f"Found URL with primary xpath: {url}")
        return url
    except Exception as ex:
        logger.debug(f"Primary xpath failed: {ex}. Trying fallback: href starts-with search.")
        try:
            link_elem = WebDriverWait(card, 5).until(
                EC.presence_of_element_located((By.XPATH, './/a[starts-with(@href, "https://www.opentable.com/r/")]'))
            )
            url = link_elem.get_attribute("href").split('?')[0]
            logger.debug(f"Found URL with href starts-with fallback: {url}")
            return url
        except Exception as ex2:
            logger.error(f"Failed to extract restaurant URL from card. Card HTML: {card.get_attribute('outerHTML')[:300]} ... Exception: {ex2}")
            return None

# ------------------------
# MAIN LOOP: Process metroIds and pages.
# ------------------------
metro_start = 1
metro_end = 48

for metro in range(metro_start, metro_end + 1):
    page_num = 1
    search_url = ""
    if metro == 1 : 
        search_url = "https://ghasa.co.za/places/" 
    else : 
        search_url = f"https://ghasa.co.za/places/page/{metro}"
    logger.info(f"=== Processing PageID: {metro}, Page: {page_num} ===")
    metro_name = ""
    logger.info(f"[SEARCH] Loading search page: {search_url}")
    max_search_attempts = 3
    search_attempt = 0
    search_success = False
    while search_attempt < max_search_attempts and not search_success:
        try:
            service = Service(chromedriver_path)
            driver = webdriver.Chrome(service=service, options=options)
            driver.get(search_url)
            WebDriverWait(driver, 40).until(
                EC.presence_of_element_located((By.XPATH, '//div[contains(@class, "multiSearchRestaurantCard")]'))
            )
            sleep(2)
            location_span = WebDriverWait(driver, 40).until(
                EC.visibility_of_element_located((By.XPATH, "//span[@data-test='icLocation']"))
            )
            # Get the sibling <div> element that contains the location text
            metro_element = location_span.find_element(By.XPATH, "following-sibling::div")
            metro_name = metro_element.text
            logger.info(f"[SEARCH] Find the Metro Name {metro_name}")
            search_success = True
        except Exception as e:
            search_attempt += 1
            logger.error(f"[SEARCH] Attempt {search_attempt} failed for MetroId {metro} Page {page_num}. Exception: {e}")
            try:
                driver.quit()
            except Exception:
                pass
            sleep(random.randint(2, 4))
    if not search_success:
        logger.error(f"[SEARCH] Skipping search page for Page {page_num} after {max_search_attempts} attempts.")
        break
    
    
    restaurant_urls = []
    while True:          
        restaurant_cards = driver.find_elements(By.XPATH, '//div[contains(@class, "multiSearchRestaurantCard")]')
        logger.info(f"[SEARCH] Found {len(restaurant_cards)} restaurant cards on MetroId {metro} Page {page_num}.")
        
        # Assuming restaurant_cards is already retrieved
        for i, card in enumerate(restaurant_cards):
            # Scroll to the position of the card
            driver.execute_script("arguments[0].scrollIntoView(true);", card)
            
            # Wait a bit for content to load after scrolling to the card
            WebDriverWait(driver, 5).until(
                EC.presence_of_element_located((By.XPATH, './/a[@data-test="res-card-name"]'))  # Modify as per your needs
            )
            # Get the URL from the card (you can modify this method as needed)
            url = get_restaurant_url_from_card(card)
            if url:
                if url in processed_links:
                    logger.info(f"[SEARCH] Skipping already processed restaurant: {url}")
                else:
                    restaurant_urls.append(url)
                    logger.info(f"[SEARCH] Accepted restaurant: {url}")
            else:
                logger.warning("[SEARCH] Could not extract URL from a card.")
                
            # You can add a small delay if needed
            sleep(0.5)  # Adjust as necessary
        try:
            next_page_elem = driver.find_element(By.XPATH, '//a[@aria-label="Go to the next page"]')
            next_page_elem.click()
            sleep(4)
            body = driver.find_element(By.TAG_NAME, "body")
            ActionChains(driver).move_to_element(body).perform()
            logger.info(f"[SEARCH] Moving to next page: {page_num + 1}")
            page_num += 1
        except Exception:
            logger.info("[SEARCH] No next page found. Stopping pagination.")
            break
    driver.quit()
    # Process each restaurant detail page.
    for res_url in restaurant_urls:
        if res_url in processed_links:
            logger.info(f"[DETAIL] Skipping already processed restaurant: {res_url}")
            continue
        logger.info(f"[PROCESS] Processing restaurant: {res_url} (MetroId {metro} Page {page_num})")
        success = False
        max_attempts = 4
        attempt = 0
        while attempt < max_attempts and not success:
            try:
                service = Service(chromedriver_path)
                driver = webdriver.Chrome(service=service, options=options)
                driver.get(res_url)
                name = wait_for_header(driver)
                if name == "NaN":
                    raise Exception("Restaurant name not found")
                rating = extract_rating(driver)
                phone = extract_phone(driver)
                website = extract_website(driver)
                price = extract_price(driver)
                cuisine = extract_cuisine(driver)
                address = extract_address(driver)
                hours = extract_hours(driver)
                fixed_hours = hours.replace("–", "-").replace("—", "-")
                success = True
            except Exception as e:
                attempt += 1
                logger.error(f"[PROCESS] Attempt {attempt} failed for {res_url}. Exception: {e}")
                try:
                    driver.quit()
                except Exception:
                    pass
                sleep(random.randint(1, 3))
        if not success:
            logger.error(f"[PROCESS] All attempts failed for {res_url}. Saving data as NaN for this restaurant.")
            name = rating = phone = website = price = cuisine = address = hours = "NaN"
        data_row = [name, res_url, phone, website, rating, price, cuisine, address, fixed_hours, metro, metro_name]
        file_exists = os.path.exists(csv_file_name)
        with open(csv_file_name, mode='a', newline='', encoding='utf-8') as file:
            writer = csv.writer(file)
            if not file_exists:
                writer.writerow(header)
            writer.writerow(data_row)
        logger.info(f"[PROCESS] Data for restaurant appended to {csv_file_name}.")
        processed_links.add(res_url)
        try:
            driver.quit()
        except Exception:
            pass
        sleep(random.randint(1, 3))

logger.info("=== Scraping complete. ===")
