import csv
import random
import os
import sys
from time import sleep
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium import webdriver
from urllib.parse import urlparse, parse_qs, unquote, quote_plus

# ========================
# CONFIGURATION
# ========================
BROWSER_URL = "PROXYURLHERE.COM"
options = webdriver.ChromeOptions()
options.headless = False  # Set to True for headless mode

# Disable images (and similar content) to save bandwidth.
prefs = {"profile.managed_default_content_settings.images": 2}
options.add_experimental_option("prefs", prefs)

# CSV file configuration (do NOT delete an existing CSV)
csv_file_name = "yelp.csv"
processed_yelp_links = set()
header = ["Name", "Yelp URL", "Phone", "Website", "Rating", "Price Range", "Address",
          "Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun", "Location"]

# If CSV exists, load already processed Yelp URLs (assumed to be in column index 1)
if os.path.exists(csv_file_name):
    with open(csv_file_name, mode='r', newline='', encoding='utf-8') as f:
        reader = csv.reader(f)
        next(reader, None)  # Skip header if present.
        for row in reader:
            if len(row) > 1:
                processed_yelp_links.add(row[1])

# ========================
# Utility functions for detail page extraction.
# ========================
def get_text(driver, xpath, description="element"):
    try:
        text = driver.find_element(By.XPATH, xpath).text.strip()
        print(f"[DETAIL] Found {description}: {text}")
        return text
    except Exception as ex:
        print(f"[DETAIL] WARNING: Could not get {description} using xpath '{xpath}'. Exception: {ex}")
        return "NaN"

def get_day_hours(driver, day):
    try:
        xpath = f'//table[contains(@class, "hours-table")]//tr[th//p[text()="{day}"]]/td//p'
        hours = driver.find_element(By.XPATH, xpath).text.strip()
        print(f"[DETAIL] {day} hours: {hours}")
        return hours
    except Exception as ex:
        print(f"[DETAIL] WARNING: Could not get hours for {day}. Exception: {ex}")
        return "NaN"

def wait_for_header(driver):
    # Method 1: Try the container method.
    try:
        print("[HEADER] Trying container method...")
        container = WebDriverWait(driver, 40).until(
            EC.presence_of_element_located((By.XPATH, '//div[@data-testid="photoHeader"]'))
        )
        driver.execute_script("arguments[0].scrollIntoView(true);", container)
        header_elem = container.find_element(By.XPATH, './/h1[contains(@class, "y-css-olzveb")]')
        header_text = header_elem.text.strip()
        print("[HEADER] Container method found header:", header_text)
        return header_text
    except Exception as e:
        print("[HEADER] Container method failed:", e)
    # Method 2: Fallback to any <h1>.
    try:
        print("[HEADER] Falling back to generic <h1> method...")
        header_elem = WebDriverWait(driver, 40).until(
            EC.presence_of_element_located((By.XPATH, '//h1[contains(@class, "y-css-olzveb")]'))
        )
        header_text = header_elem.text.strip()
        print("[HEADER] Generic <h1> method found header:", header_text)
        return header_text
    except Exception as e:
        print("[HEADER] Generic <h1> method failed:", e)
    # Method 3: Click "Check Other Times" and retry.
    try:
        print("[HEADER] Trying to click 'Check Other Times' button...")
        check_other = driver.find_element(By.XPATH, '//button[.//span[contains(translate(text(), "ABCDEFGHIJKLMNOPQRSTUVWXYZ", "abcdefghijklmnopqrstuvwxyz"), "check other times")]]')
        print("[HEADER] 'Check Other Times' button found. Clicking it.")
        check_other.click()
        sleep(2)
        print("[HEADER] Retrying container method after clicking...")
        container = WebDriverWait(driver, 40).until(
            EC.presence_of_element_located((By.XPATH, '//div[@data-testid="photoHeader"]'))
        )
        driver.execute_script("arguments[0].scrollIntoView(true);", container)
        header_elem = container.find_element(By.XPATH, './/h1[contains(@class, "y-css-olzveb")]')
        header_text = header_elem.text.strip()
        print("[HEADER] After clicking, container method found header:", header_text)
        return header_text
    except Exception as e2:
        print("[HEADER] ERROR: Still could not get business header after clicking 'Check Other Times'. Exception:", e2)
    return "NaN"

def extract_phone(driver):
    try:
        xpath = '//div[@data-testid="cookbook-island"]//p[contains(text(), "Phone number")]/following-sibling::p'
        phone_text = driver.find_element(By.XPATH, xpath).text.strip()
        print(f"[DETAIL] Found Phone: {phone_text}")
        return phone_text
    except Exception as ex:
        print(f"[DETAIL] WARNING: Could not extract Phone using xpath '{xpath}'. Exception: {ex}")
        return "NaN"

def extract_address(driver):
    try:
        xpath = '//div[@data-testid="cookbook-island"]//p[contains(@class, "bomhy")]'
        address_text = driver.find_element(By.XPATH, xpath).text.strip()
        print(f"[DETAIL] Found Address: {address_text}")
        return address_text
    except Exception as ex:
        print(f"[DETAIL] WARNING: Could not extract Address using xpath '{xpath}'. Exception: {ex}")
        return "NaN"

def extract_website(driver):
    try:
        xpath = '//section[contains(@class, "y-css-1790tv2")]//a[starts-with(@href, "/biz_redir") and .//span[@aria-label="Business website"]]'
        elem = driver.find_element(By.XPATH, xpath)
        href = elem.get_attribute("href")
        parsed = urlparse(href)
        qs = parse_qs(parsed.query)
        if 'url' in qs:
            website_url = unquote(qs['url'][0])
            print(f"[DETAIL] Extracted Website URL: {website_url}")
            return website_url
        else:
            print("[DETAIL] Website URL not found in query parameters.")
            return "NaN"
    except Exception as ex:
        print(f"[DETAIL] WARNING: Could not extract Website URL. Exception: {ex}")
        return "NaN"

# ========================
# Read city list from file (citylist.txt)
# Each line should be in the format: "City Name State"
# For example: "Los Angeles California"
# ========================
with open('citylist.txt', 'r', encoding='utf-8') as f:
    cities = [line.strip() for line in f if line.strip()]

# ========================
# Loop through each city.
# ========================
for city_line in cities:
    # Parse city and state (assumes last token is the state)
    tokens = city_line.split()
    if len(tokens) < 2:
        print(f"Skipping invalid city line: {city_line}")
        continue
    state = tokens[-1]
    city = " ".join(tokens[:-1])
    location_query = f"{city}, {state}, United States"
    encoded_location = quote_plus(location_query)
    print("\n=== Processing city:", location_query, "===")
    
    # Pagination: Continue until two consecutive pages return no target listings.
    consecutive_empty_pages = 0
    offset = 0

    while consecutive_empty_pages < 2:
        search_url = f"https://www.yelp.com/search?find_desc=Reservations&find_loc={encoded_location}&rez_covers=2&rez_date=2025-02-27&attrs=OnlineReservations&rez_time=1900&start={offset}"
        print(f"\n[SEARCH] Processing search page with offset {offset}")
        print(f"[SEARCH] URL searched: {search_url}")
        
        # Retry mechanism for loading the search results page.
        max_search_attempts = 3
        search_attempt = 0
        search_success = False
        while search_attempt < max_search_attempts and not search_success:
            try:
                driver = webdriver.Remote(command_executor=BROWSER_URL, options=options)
                driver.get(search_url)
                WebDriverWait(driver, 40).until(
                    EC.presence_of_element_located((By.XPATH, '//li[contains(@class, "y-css-mhg9c5")]'))
                )
                search_success = True
            except Exception as e:
                search_attempt += 1
                print(f"[SEARCH] Attempt {search_attempt} failed for city {location_query} at offset {offset}. Exception: {e}")
                try:
                    driver.quit()
                except Exception:
                    pass
                sleep(random.randint(2, 4))
        if not search_success:
            print(f"[SEARCH] Skipping search page at offset {offset} for city {location_query} after {max_search_attempts} attempts.")
            consecutive_empty_pages += 1
            offset += 10
            continue

        # Extract business listings from the current search results page.
        lis = driver.find_elements(By.XPATH, '//li[contains(@class, "y-css-mhg9c5")]')
        filtered_urls = []
        page_has_target_listing = False
        print(f"[SEARCH] Found {len(lis)} <li> elements; filtering for target elements...")
        
        for li in lis:
            try:
                # Check for "Reserve", "Check Other Times", or time-slot elements.
                reserve_elements = li.find_elements(By.XPATH,
                    './/a[.//span[contains(translate(text(), "ABCDEFGHIJKLMNOPQRSTUVWXYZ", "abcdefghijklmnopqrstuvwxyz"), "reserve")]]'
                )
                check_other_elements = li.find_elements(By.XPATH,
                    './/button[.//span[contains(translate(text(), "ABCDEFGHIJKLMNOPQRSTUVWXYZ", "abcdefghijklmnopqrstuvwxyz"), "check other times")]]'
                )
                time_slot_elements = li.find_elements(By.XPATH,
                    './/a[contains(@href, "checkout")] | .//button[contains(@class, "slot__09f24__VpAGB")]'
                )
                if reserve_elements or check_other_elements or time_slot_elements:
                    page_has_target_listing = True
                    url_elem = li.find_element(By.XPATH, './/h3/a[contains(@href, "/biz/")]')
                    url = url_elem.get_attribute("href")
                    # Remove query parameters for Yelp URLs.
                    if "yelp.com" in url:
                        url = url.split('?')[0]
                    # Count this listing as present even if already processed.
                    if url in processed_yelp_links:
                        print(f"[SEARCH] Skipping already processed listing: {url}")
                    else:
                        print(f"[SEARCH] Accepted listing: {url}")
                        filtered_urls.append(url)
                else:
                    print("[SEARCH] Skipping a listing (target elements not found).")
            except Exception as ex:
                print("[SEARCH] Exception when filtering a listing:", ex)
        
        driver.quit()
        sleep(2)
        
        if not page_has_target_listing:
            consecutive_empty_pages += 1
            print(f"[SEARCH] No target listings on page with offset {offset}. Consecutive empty pages: {consecutive_empty_pages}")
        else:
            consecutive_empty_pages = 0
        
        # Process each accepted business listing on this search page.
        for biz_url in filtered_urls:
            # Double-check if this business URL is already processed.
            if biz_url in processed_yelp_links:
                print(f"[DETAIL] Skipping already processed business: {biz_url}")
                continue

            print(f"\n[PROCESS] Processing business: {biz_url} for location: {location_query}")
            success = False
            max_attempts = 4
            attempt = 0
            while attempt < max_attempts and not success:
                try:
                    driver = webdriver.Remote(command_executor=BROWSER_URL, options=options)
                    driver.get(biz_url)
                    name = wait_for_header(driver)
                    if name == "NaN":
                        raise Exception("Business header not found")
                    rating_elem = driver.find_element(By.XPATH, '//div[@role="img" and contains(@aria-label, "star rating")]')
                    rating_label = rating_elem.get_attribute("aria-label")
                    rating = rating_label.split(" ")[0]
                    print(f"[DETAIL] Rating extracted: {rating}")
                    website = extract_website(driver)
                    phone = extract_phone(driver)
                    address = extract_address(driver)
                    price_range = get_text(driver, '//span[contains(@class, "priceRange")]', "Price Range")
                    days = ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"]
                    hours = {}
                    for d in days:
                        hours[d] = get_day_hours(driver, d)
                    success = True
                except Exception as e:
                    print(f"[PROCESS] Attempt {attempt+1} failed for {biz_url}. Exception: {e}")
                    attempt += 1
                    try:
                        driver.quit()
                    except Exception:
                        pass
                    sleep(random.randint(1, 3))
            if not success:
                print(f"[PROCESS] All attempts failed for {biz_url}. Saving data as NaN for this business.")
                name = "NaN"
                rating = "NaN"
                website = "NaN"
                phone = "NaN"
                address = "NaN"
                price_range = "NaN"
                hours = {d: "NaN" for d in ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"]}
            data_row = [
                name,
                biz_url,
                phone,
                website,
                rating,
                price_range,
                address,
                hours.get("Mon", "NaN"),
                hours.get("Tue", "NaN"),
                hours.get("Wed", "NaN"),
                hours.get("Thu", "NaN"),
                hours.get("Fri", "NaN"),
                hours.get("Sat", "NaN"),
                hours.get("Sun", "NaN"),
                location_query  # Append the location info.
            ]
            file_exists = os.path.exists(csv_file_name)
            with open(csv_file_name, mode='a', newline='', encoding='utf-8') as file:
                writer = csv.writer(file)
                if not file_exists:
                    writer.writerow(header)
                writer.writerow(data_row)
            print(f"[PROCESS] Data for business appended to {csv_file_name}.")
            processed_yelp_links.add(biz_url)
            try:
                driver.quit()
            except Exception:
                pass
            sleep(random.randint(1, 3))
        
        offset += 10
    print(f"=== Completed processing city: {location_query} ===")
    
print("\n=== Scraping complete. ===")
