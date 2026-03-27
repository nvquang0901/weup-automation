# Login drive

from selenium import webdriver
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
import time
from datetime import datetime, timedelta
import os
import pandas as pd
from pydrive2.auth import GoogleAuth
from pydrive2.drive import GoogleDrive
from datetime import datetime
from dateutil.relativedelta import relativedelta
from selenium.webdriver.common.by import By
from selenium.webdriver.support import expected_conditions as EC
import time


# ===== CONFIG =====
DATE_PICKER = "//div[contains(@class,'eds-daterange-picker-panel')]"
LEFT_CAL = DATE_PICKER + "//div[contains(@class,'body-left')]"
RIGHT_CAL = DATE_PICKER + "//div[contains(@class,'body-right')]"

# ===== CONFIG PROFILE RIÊNG =====
options = Options()
options.add_argument(r"--user-data-dir=C:\selenium-profile")  # profile riêng
options.add_argument("--start-maximized")
options.add_argument("--remote-debugging-port=9222")
options.add_argument("--no-sandbox")
options.add_argument("--disable-dev-shm-usage")

# ===== INIT DRIVER & WAIT =====
driver = webdriver.Chrome(options=options)
wait = WebDriverWait(driver, 30)

# ===== OPEN SHOPEE =====
# driver.get("https://subaccount.shopee.com/chat-distribution/shops")
driver.get("https://banhang.shopee.vn/")
time.sleep(4)  # chờ page load

# ===== CHECK LOGIN =====
if "login" in driver.current_url:
    print("❌ Chưa login Shopee → login thủ công 1 lần")
    input("👉 Login xong nhấn Enter...")
else:
    print("✅ Đã login Shopee")

# ===== FUNCTION CLICK CHUẨN =====
def click(xpath, name=""):
    print(f"👉 Click: {name}")
    
    el = wait.until(EC.presence_of_element_located((By.XPATH, xpath)))
    
    driver.execute_script("""
        arguments[0].scrollIntoView({block:'center'});
        arguments[0].click();
    """, el)
    
    time.sleep(1)

time.sleep(3)
click("//ul[contains(@class,'sidebar-submenu')]//span[normalize-space()='Tất cả']", "Tất cả (Quản lý đơn hàng)")

click("//div[@data-testid='l1-tab-all']", "Tab Tất cả")

click("//button[.//span[normalize-space()='Xuất']]", "Xuất")

click("//label[normalize-space()='Khoảng thời gian']/following::div[contains(@class,'eds-selector')][1]", "Chọn khoảng thời gian")

# ===== CLICK XUẤT =====
#click("//div[contains(@class,'eds-modal__footer')]//button[.//span[normalize-space()='Xuất']]", "Xuất (Xuất Tất cả Đơn hàng)")

print("Cần thủ công để test")
time.sleep(5)


print("⏳ Chờ Shopee xử lý export...")
#time.sleep(150)
print("✅ Shopee đã xử lý export xong, bắt đầu tải file...")
click(".//button[.//span[normalize-space()='Tải về']]", "Tải về")
file_path = get_latest_file()
print("📥 File:", file_path)

date_folder_name = extract_date_range(file_path)
date_folder_name_path = BASE_FOLDER_NAME + "/" + date_folder_name
print("📁 Folder name in gg drive:", date_folder_name_path)

# build folder path
base_folder_id = build_folder_path(BASE_FOLDER_NAME)
date_folder_id = get_or_create_folder(base_folder_id, date_folder_name)

upload_file(file_path, date_folder_id, name_file="order.xlsx")