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

# ------------------------
# Logging Configuration
# ------------------------
logger = logging.getLogger()
logger.setLevel(logging.DEBUG)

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

# ------------------------
# CONFIGURATION
# ------------------------
BROWSER_URL = "https://brd-customer-hl_4e45e047-zone-scraping_browser_opentable:ux1lp1jc2fu7@brd.superproxy.io:9515"
options = webdriver.ChromeOptions()
options.headless = False  # Set to True for headless mode
prefs = {"profile.managed_default_content_settings.images": 2}
options.add_experimental_option("prefs", prefs)

csv_file_name = "opentable.csv"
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

def extract_detail(driver, label):
    try:
        xpath = f"//div[.//span[contains(text(), '{label}')]]//div[contains(@class, '-XkftahGV5Y-')]"
        return get_text(driver, xpath, label)
    except Exception as ex:
        logger.warning(f"Could not extract {label}. Exception: {ex}")
        return "NaN"

def wait_for_header(driver):
    try:
        header_elem = WebDriverWait(driver, 40).until(
            EC.presence_of_element_located((By.XPATH, '//h1[contains(@class, "E-vwXONV9nc-")]'))
        )
        header_text = header_elem.text.strip()
        logger.info(f"Found restaurant name: {header_text}")
        return header_text
    except Exception as ex:
        logger.warning(f"Could not get restaurant name. Exception: {ex}")
        return "NaN"

def extract_phone(driver):
    try:
        xpath = '//div[.//span[contains(@data-test, "icPhone")]]//div[contains(@class, "-XkftahGV5Y-")]'
        return get_text(driver, xpath, "Phone")
    except Exception as ex:
        logger.warning(f"Could not extract Phone. Exception: {ex}")
        return "NaN"

def extract_website(driver):
    try:
        xpath = '//div[.//span[contains(@data-test, "icNewWindow")]]//a'
        element = WebDriverWait(driver, 20).until(
            EC.presence_of_element_located((By.XPATH, xpath))
        )
        website_url = element.get_attribute("href")
        logger.info(f"Extracted Website URL: {website_url}")
        return website_url
    except Exception as ex:
        logger.warning(f"Could not extract Website. Exception: {ex}")
        return "NaN"

def extract_rating(driver):
    try:
        xpath = '//div[contains(@class, "tSiVMQB9es0-")]'
        return get_text(driver, xpath, "Rating")
    except Exception as ex:
        logger.warning(f"Could not extract Rating. Exception: {ex}")
        return "NaN"

def extract_address(driver):
    try:
        xpath = '//div[.//span[contains(text(), "Location")]]//p'
        return get_text(driver, xpath, "Address")
    except Exception as ex:
        logger.warning(f"Could not extract Address. Exception: {ex}")
        return "NaN"

def extract_price(driver):
    return extract_detail(driver, "Price")

def extract_cuisine(driver):
    return extract_detail(driver, "Cuisines")

def extract_hours(driver):
    return extract_detail(driver, "Hours of operation")

def get_restaurant_url_from_card(card):
    """
    Extracts the restaurant URL from a restaurant card.
    Tries several strategies:
      1. Look for an anchor with data-test "res-card-name".
      2. Look for any anchor whose href starts with "https://www.opentable.com/r/".
    """
    try:
        link_elem = card.find_element(By.XPATH, './/a[@data-test="res-card-name"]')
        url = link_elem.get_attribute("href").split('?')[0]
        logger.debug(f"Found URL with primary xpath: {url}")
        return url
    except Exception as ex:
        logger.debug(f"Primary xpath failed: {ex}. Trying fallback: href starts-with search.")
        try:
            link_elem = card.find_element(By.XPATH, './/a[starts-with(@href, "https://www.opentable.com/r/")]')
            url = link_elem.get_attribute("href").split('?')[0]
            logger.debug(f"Found URL with href starts-with fallback: {url}")
            return url
        except Exception as ex2:
            logger.error(f"Failed to extract restaurant URL from card. Card HTML: {card.get_attribute('outerHTML')[:300]} ... Exception: {ex2}")
            return None

# ------------------------
# MAIN LOOP: Process metroIds and pages.
# ------------------------
metro_start = 2
metro_end = 110

for metro in range(metro_start, metro_end + 1):
    page_num = 1
    search_url = f"https://www.opentable.com/s?dateTime=2025-02-27T19%3A00%3A00&covers=2&metroId={metro}"
    logger.info(f"=== Processing MetroId: {metro}, Page: {page_num} ===")
    
    while True:
        logger.info(f"[SEARCH] Loading search page: {search_url}")
        max_search_attempts = 3
        search_attempt = 0
        search_success = False
        while search_attempt < max_search_attempts and not search_success:
            try:
                driver = webdriver.Remote(command_executor=BROWSER_URL, options=options)
                driver.get(search_url)
                WebDriverWait(driver, 40).until(
                    EC.presence_of_element_located((By.XPATH, '//div[contains(@class, "multiSearchRestaurantCard")]'))
                )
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
            logger.error(f"[SEARCH] Skipping search page for MetroId {metro} Page {page_num} after {max_search_attempts} attempts.")
            break

        restaurant_cards = driver.find_elements(By.XPATH, '//div[contains(@class, "multiSearchRestaurantCard")]')
        logger.info(f"[SEARCH] Found {len(restaurant_cards)} restaurant cards on MetroId {metro} Page {page_num}.")
        restaurant_urls = []
        for card in restaurant_cards:
            url = get_restaurant_url_from_card(card)
            if url:
                if url in processed_links:
                    logger.info(f"[SEARCH] Skipping already processed restaurant: {url}")
                else:
                    restaurant_urls.append(url)
                    logger.info(f"[SEARCH] Accepted restaurant: {url}")
            else:
                logger.warning("[SEARCH] Could not extract URL from a card.")
        driver.quit()
        sleep(2)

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
                    driver = webdriver.Remote(command_executor=BROWSER_URL, options=options)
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
            data_row = [name, res_url, phone, website, rating, price, cuisine, address, hours, metro, page_num]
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
        
        # Check for "Next page" button.
        try:
            driver = webdriver.Remote(command_executor=BROWSER_URL, options=options)
            driver.get(search_url)
            next_page_elem = driver.find_element(By.XPATH, '//a[@aria-label="Go to the next page"]')
            next_url = next_page_elem.get_attribute("href")
            driver.quit()
            if next_url:
                search_url = next_url
                page_num += 1
                logger.info(f"[SEARCH] Moving to next page: {page_num}")
                sleep(2)
                continue
            else:
                logger.info("[SEARCH] No next page link found.")
                break
        except Exception as ex:
            logger.info(f"[SEARCH] No next page found for MetroId {metro} Page {page_num}. Exception: {ex}")
            try:
                driver.quit()
            except Exception:
                pass
            break

logger.info("=== Scraping complete. ===")
