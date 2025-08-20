from datetime import datetime
import time
import pandas as pd
from selenium import webdriver
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.common.desired_capabilities import DesiredCapabilities
from selenium.webdriver.common.by import By
import re

from bs4 import BeautifulSoup
import pandas as pd
import time
# Enable performance logging
caps = DesiredCapabilities.CHROME
caps["goog:loggingPrefs"] = {"performance": "ALL"}


# Configure Chrome options
chrome_options = Options()
# chrome_options.add_argument("--headless")  # Run in headless mode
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

# Fields to extract from table rows
FIELDS = [
    "Product category",
    "Composition",
    "Description",
    "Dimensions",
    "Pattern repeat",
    "Adhesive",
    "How to paste",
    "Light resistance",
    "How to remove",
    "Fire retardant EU",
    "Fire retardant US",
    "Maintenance",
    "Spec sheet",
    "IMO",
]

# Read URLs from txt file
with open("arte_links.txt", "r", encoding="utf-8") as f:
    urls = [line.strip() for line in f if line.strip()]

# Data collector
data_rows = []

for url in urls:
    driver.get(url)
    time.sleep(2)  # wait for JS to load
    soup = BeautifulSoup(driver.page_source, "html.parser")

    # Extract product name (first h1)
    product_name = soup.find("h1").get_text(strip=True) if soup.find("h1") else ""

    section = soup.find("section", id="reference-viewer")
    img_tag = section.find("img") if section else None
    main_image = img_tag["src"] if img_tag else ""
    
    #Extract available colors
    small_tags = soup.select('small.block.text-center')
    small_texts = [tag.get_text(strip=True) for tag in small_tags]
    # Get all values from odd indexes (i = 1, 3, 5, ...)
    detail_values = [small_texts[i] for i in range(0, len(small_texts), 2)]
    text_only_values = [val for val in detail_values if re.search(r'[a-zA-Z]', val)]

    # Join them into a single string
    available_colours = ", ".join(text_only_values)
    
    details = {}
    for field in FIELDS:
        # Match text in <td> with strip and ignore surrounding spaces
        td = soup.find("td", string=re.compile(rf"^\s*{re.escape(field)}\s*$", re.IGNORECASE))
        if td and td.find_next_sibling("td"):
            details[field] = td.find_next_sibling("td").get_text(strip=True)
        else:
            details[field] = ""

    # Append row
    row = {
        "Product Name": product_name,
        "Main Image": main_image,
        "All available colours": available_colours,
        **details
    }
    data_rows.append(row)
    print(f"✅ Scraped: {product_name}")

# Save to CSV
df = pd.DataFrame(data_rows)
df.to_csv("arte_products.csv", index=False, encoding="utf-8-sig")
print("🎉 Done. Data saved to arte_products.csv")

driver.quit()