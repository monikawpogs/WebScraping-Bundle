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


# Configure Chrome options
chrome_options = Options()
chrome_options.add_argument("--headless")  # Run in headless mode
chrome_options.add_argument("--disable-gpu")
chrome_options.add_argument("--window-size=1920x1080")
chrome_options.add_argument("--no-sandbox")
chrome_options.add_argument("--disable-dev-shm-usage")
chrome_options.add_argument("--disable-web-security")
chrome_options.add_argument("--ignore-certificate-errors")
chrome_options.add_argument("user-agent=Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36")
chrome_options.add_experimental_option("excludeSwitches", ["enable-logging", "enable-automation"])
chrome_options.add_experimental_option("useAutomationExtension", False)

chrome_options.add_experimental_option("prefs", {
    "download.default_directory": "/invalid/directory",  # This should be an invalid path
    "download.prompt_for_download": False,  # Disable download prompt
    "download.directory_upgrade": False,
    "safebrowsing.enabled": True,
    "download_restrictions": 3,
})


# Initialize WebDriver
driver = webdriver.Chrome(options=chrome_options)

# Open the website
url = "https://wholesale.banking.societegenerale.com/en/prime-services-indices/"
driver.get(url)

# Wait for network requests to complete
time.sleep(5)

# Extract the request URL for the CSV file from network logs
logs = driver.get_log("performance")

csv_url = None

for entry in logs:
    try:
        log_data = json.loads(entry["message"])  # Convert log to JSON
        request_url = log_data["message"]["params"]["request"]["url"]  # Extract URL

        if "index_website_daily.csv?q=" in request_url:
            csv_url = request_url
            break
    except (KeyError, json.JSONDecodeError):
        continue

driver.quit()


def parse_date(date_str):
    try:
        return datetime.strptime(date_str, "%d/%m/%Y")  # Try day/month/year
    except ValueError:
        return datetime.strptime(date_str, "%Y-%m-%d")  # Try year-month-day
    
# Function to get the last date from the local CSV file
def get_last_date(local_file):
    if not os.path.exists(local_file):
        return None  # No existing file, no last date

    with open(local_file, "r", newline="", encoding="utf-8") as f:
        reader = csv.reader(f)
        rows = list(reader)
        if rows:
            last_date_str = rows[-1][0]  # Get last date from first column
            return parse_date(last_date_str)  # Convert to datetime object
    return None

# Fetch and analyze CSV data
local_csv_file = "result1.csv"

    
if csv_url:
    response = requests.get(csv_url)
    lines = response.text.splitlines()
    reader = csv.reader(lines)

    last_date = get_last_date(local_csv_file)
    new_rows = []

    for row in reader:
        try:
            row_date = parse_date(row[0])
            if last_date is None or row_date > last_date:  # Check if it's newer
                new_rows.append(row[:2])  # Store first two columns
        except ValueError:
            continue  # Skip invalid date formats

    # Append new rows to the local file
    if new_rows:
        with open(local_csv_file, "a", newline="", encoding="utf-8") as f:
            writer = csv.writer(f)
            writer.writerows(new_rows)

        print(f"Added {len(new_rows)} new rows to {local_csv_file}.")
    else:
        print("No new rows found. File is up to date.")
else:
    print("CSV URL not found!")