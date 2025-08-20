from selenium import webdriver
from selenium.webdriver.chrome.service import Service
from selenium.webdriver.common.by import By
from selenium.webdriver.chrome.options import Options
from bs4 import BeautifulSoup
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.common.exceptions import TimeoutException, WebDriverException
import time


options = webdriver.ChromeOptions()
options.headless = False  # Set to True for headless mode
prefs = {"profile.managed_default_content_settings.images": 2}
options.add_experimental_option("prefs", prefs)


chromedriver_path = "D:\\chromedriver-win64\\chromedriver.exe"
# Path to your ChromeDriver
service = Service(chromedriver_path)  # Change path if needed
driver = webdriver.Chrome(service=service, options=options)

# Base URL
base_url = "https://ghasa.co.za/places/"
hotel_urls = ['https://ghasa.co.za/places/south-africa/western-cape/robertson-1/guest-houses/barry-house-on-riverton/#post_content',
                'https://ghasa.co.za/places/south-africa/kwazulu-natal/newcastle/guest-houses/camelot-guest-house/#post_content',
                'https://ghasa.co.za/places/south-africa/gauteng/akasia/guest-houses/casa-albergo-guest-house/#post_content',
                'https://ghasa.co.za/places/south-africa/gauteng/silver-lakes-golf-estate/guest-houses/casa-flora-guesthouse/#post_content',
                'https://ghasa.co.za/places/south-africa/gauteng/ninapark/guest-houses/casta-diva/#post_content',
                'https://ghasa.co.za/places/south-africa/western-cape/george/guest-houses/clementine-guesthouse/#post_content',
                'https://ghasa.co.za/places/south-africa/gauteng/sandton/guest-houses/dalberry-guest-house/#post_content']

# Helper function for retrying actions
def retry_action(action, retries=3, delay=2):
    attempt = 0
    while attempt < retries:
        try:
            return action()
        except (TimeoutException, WebDriverException) as e:
            print(f"Attempt {attempt + 1} failed: {e}. Retrying in {delay} seconds...")
            time.sleep(delay)
            attempt += 1
    raise Exception("Max retries reached. Action failed.")

# # Step 1: Get all hotel URLs
# for page_num in range(1, 48):  # Pages 1 to 48
#     url = base_url if page_num == 1 else f"{base_url}page/{page_num}/"
#     print(f"Scraping page: {url}")

#     # Use retry_action to open the page
#     retry_action(lambda: driver.get(url))

#     # Wait for the page to load
#     WebDriverWait(driver, 40).until(EC.presence_of_element_located((By.TAG_NAME, "body")))

#     soup = BeautifulSoup(driver.page_source, "html.parser")

#     # Find all "Read more" links
#     for link in soup.find_all("a", text="Read more..."):
#         hotel_urls.append(link["href"])

# print(f"Total hotels found: {len(hotel_urls)}")

# Step 2: Extract addresses from each hotel page
hotels_data = []

for hotel_url in hotel_urls:
    print(f"Scraping hotel: {hotel_url}")

    # Use retry_action to open the hotel page
    retry_action(lambda: driver.get(hotel_url))

    # Wait for the hotel page to load
    WebDriverWait(driver, 40).until(EC.presence_of_element_located((By.TAG_NAME, "body")))

    soup = BeautifulSoup(driver.page_source, "html.parser")

    # Find the street address
    address_tag = soup.find("span", itemprop="streetAddress")
    address = address_tag.text.strip() if address_tag else ""
    
     # Find the street address
    area_tag = soup.find("span", itemprop="addressLocality")
    area = area_tag.text.strip() if area_tag else ""
    
     # Find the street address
    region_tag = soup.find("span", itemprop="addressRegion")
    region = region_tag.text.strip() if region_tag else ""
    
     # Find the street address
    code_tag = soup.find("span", itemprop="postalCode")
    code = code_tag.text.strip() if code_tag else ""
    
     # Find the street address
    country_tag = soup.find("span", itemprop="addressCountry")
    country = country_tag.text.strip() if country_tag else ""
    
    phone_tag = soup.find("span", class_="geodir-i-phone")
    phone = phone_tag.find_next("a").text.strip() if phone_tag and phone_tag.find_next("a") else "phone"
    
    email_tag = soup.find("span", class_="geodir-i-email")
    email = email_tag.find_next("a").text.strip() if email_tag and email_tag.find_next("a") else "email"
    
    site_tag = soup.find("span", class_="geodir-i-website")
    site = site_tag.find_next("a")["href"] if site_tag and site_tag.find_next("a") else "site"
    
    name_tag = soup.find("h1", class_="entry-title")
    name = name_tag.text.strip() if name_tag else "name"
    
    
    print(phone)
    print(email)
    print(site)
    print(name)
    hotels_data.append({"property": name, "address": address + " " + area + " " + region + " " + code + " " + country, "area" : area, "region": region, "phone" : phone, "email": email, "site": site})

# Close the browser
driver.quit()


# Save data to CSV (Optional)
import pandas as pd
df = pd.DataFrame(hotels_data)
df.to_csv("hotels_add.csv", index=False)
print("Data saved to hotels_add.csv")
