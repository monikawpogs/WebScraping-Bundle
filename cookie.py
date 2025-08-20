import time
import requests
from selenium import webdriver
from selenium.webdriver.chrome.options import Options

# Configure Chrome options
chrome_options = Options()
# chrome_options.add_argument("--headless")
chrome_options.add_argument("--disable-gpu")
chrome_options.add_argument("--window-size=1920x1080")
chrome_options.add_argument("--no-sandbox")
chrome_options.add_argument("--disable-dev-shm-usage")
chrome_options.add_argument("--disable-web-security")
chrome_options.add_argument("--ignore-certificate-errors")
chrome_options.add_argument("user-agent=Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36")
chrome_options.add_experimental_option("excludeSwitches", ["enable-logging", "enable-automation"])
chrome_options.add_experimental_option("useAutomationExtension", False)

# Initialize WebDriver
driver = webdriver.Chrome(options=chrome_options)

# Navigate to the target URL (this is the page that leads to the download)
driver.get("https://www.rbnz.govt.nz/statistics/series/exchange-and-interest-rates/wholesale-interest-rates")

# Wait until the page is fully loaded (optional)
time.sleep(20)

# Get cookies from the driver
cookies = driver.get_cookies()

# Close the WebDriver as we no longer need it
driver.quit()

# Prepare cookies for the request
cookie_dict = {cookie['name']: cookie['value'] for cookie in cookies}

# Download URL (direct download link)
download_url = "https://www.rbnz.govt.nz/-/media/project/sites/rbnz/files/statistics/series/b/b2/hb2-daily.xlsx"

# Set up headers (simulate a browser request)
headers = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/134.0.0.0 Safari/537.36",
    "Accept": "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
}

# Send a GET request to download the file, using cookies for session
response = requests.get(download_url, headers=headers, cookies=cookie_dict)

# Check if the request was successful
if response.status_code == 200:
    print("File content fetched successfully!")
    
    # Save the content to a file
    with open("hb2-daily.xlsx", "wb") as file:
        file.write(response.content)
else:
    print(f"Failed to fetch the file. Status code: {response.status_code}")
