import csv
from datetime import datetime
import json
import time
import os
import pandas as pd
import requests
from selenium import webdriver
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.common.desired_capabilities import DesiredCapabilities
from selenium.webdriver.common.by import By

# Enable performance logging
caps = DesiredCapabilities.CHROME
caps["goog:loggingPrefs"] = {"performance": "ALL"}


options = webdriver.ChromeOptions()
options.headless = False  # Set to True for headless mode
prefs = {"profile.managed_default_content_settings.images": 2}
options.add_experimental_option("prefs", prefs)

BROWSER_URL = "https://brd-customer-hl_e4ac7718-zone-scraping_browser1:t1krulxcrxg9@brd.superproxy.io:9515"

driver = webdriver.Remote(command_executor=BROWSER_URL, options=options)

# Open the website
url = "https://www.arte-international.com/en/designs"

driver.get("https://www.arte-international.com/en/designs")
time.sleep(3)  # wait for JS to load

# Track seen wire:ids and collected links
seen_wire_ids = set()
collected_links = set()

# Load existing links from file if available
if os.path.exists("arte_links.txt"):
    with open("arte_links.txt", "r", encoding="utf-8") as f:
        collected_links.update([line.strip() for line in f if line.strip()])
        
# Track URL changes and wire:ids
last_url = driver.current_url
scroll_attempts = 0
max_scroll_attempts = 5

while scroll_attempts < max_scroll_attempts:
    current_url = driver.current_url

    # If the URL changed, scrape links
    if current_url != last_url:
        print(f"🔄 URL changed to: {current_url}")
        time.sleep(0.5)  # Allow content to load

        # Find all Livewire-loaded containers (grid divs)
        grid_divs = driver.find_elements(By.CSS_SELECTOR, "div.grid.grid-cols-2")

        new_grids = []
        for div in grid_divs:
            wire_id = div.get_attribute("wire:id")
            if wire_id and wire_id not in seen_wire_ids:
                seen_wire_ids.add(wire_id)
                new_grids.append(div)

        # Scrape links from new grid divs
        for grid in new_grids:
            try:
                a_tags = grid.find_elements(By.CLASS_NAME, "hover-image-link")
                new_links = []

                for tag in a_tags:
                    href = tag.get_attribute("href")
                    if href and href not in collected_links:
                        collected_links.add(href)
                        new_links.append(href)

                # Append new links to file
                if new_links:
                    with open("arte_links.txt", "a", encoding="utf-8") as f:
                        for link in new_links:
                            f.write(link + "\n")

                print(f"✅ New wire:id={grid.get_attribute('wire:id')}, added {len(new_links)} links.")
            except Exception as e:
                print(f"❌ Error extracting from wire:id={grid.get_attribute('wire:id')}: {e}")

        last_url = current_url  # Update the last URL
        scroll_attempts = 0  # Reset scroll attempts

     # Scroll down to load more content
    driver.execute_script("window.scrollBy(0, window.innerHeight);")
    time.sleep(0.5)  # Allow time for page to load more content
    scroll_attempts += 1

    # Optional: Add delay if the page load is slow
    time.sleep(1)

print(f"Done. Total unique links: {len(collected_links)}")
driver.quit()