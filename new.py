import time
import io
import pandas as pd
from selenium import webdriver
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.common.by import By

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

# Target URL (Excel file)
target_url = "https://www.rbnz.govt.nz/-/media/project/sites/rbnz/files/statistics/series/b/b2/hb2-daily.xlsx"

# Open the URL
driver.get(target_url)
time.sleep(10)  # Wait for the page to load

# Check if the content is an Excel file (in this case we expect binary data)
excel_content = driver.execute_script("""
    return fetch(arguments[0])
        .then(response => response.arrayBuffer())  // Get the binary content
        .then(data => new Uint8Array(data));  // Convert the ArrayBuffer to a byte array
""", target_url)

if excel_content:
    print("✅ Successfully fetched the binary content of the Excel file!")
    print("First few bytes of content:", excel_content[:20])
    # Convert the binary content into a byte stream
    excel_bytes = bytes(excel_content)
    excel_data = io.BytesIO(excel_bytes)

    try:
        # Try reading the Excel file from the byte stream
        df = pd.read_excel(excel_data, engine='openpyxl')
        print("Available Sheets:", df.columns)

        # Display first few rows
        print(df.head())

    except Exception as e:
        print(f"❌ Error reading the Excel file: {e}")

else:
    print("❌ Failed to fetch the Excel file content.")

# Close Selenium
driver.quit()
