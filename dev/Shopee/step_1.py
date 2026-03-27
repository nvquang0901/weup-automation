# ===== STANDARD LIB =====
import os
import time
import logging
from datetime import datetime, timedelta

# ===== DATA =====
import pandas as pd

# ===== LOGGING CONFIGURATION =====
# Create logs directory if it doesn't exist
log_dir = 'logs'
if not os.path.exists(log_dir):
    os.makedirs(log_dir)

# Configure logging with UTF-8 encoding for both file and console
file_handler = logging.FileHandler('logs/automation.log', encoding='utf-8')
stream_handler = logging.StreamHandler()

# For Windows console, set encoding to utf-8
if hasattr(stream_handler.stream, 'reconfigure'):
    stream_handler.stream.reconfigure(encoding='utf-8')

formatter = logging.Formatter('%(asctime)s - %(levelname)s - %(message)s')
file_handler.setFormatter(formatter)
stream_handler.setFormatter(formatter)

logger = logging.getLogger(__name__)
logger.setLevel(logging.INFO)
logger.addHandler(file_handler)
logger.addHandler(stream_handler)

# ===== GOOGLE DRIVE =====
from pydrive2.auth import GoogleAuth
from pydrive2.drive import GoogleDrive

# ===== SELENIUM =====
from selenium import webdriver
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.common.by import By
from selenium.webdriver.common.action_chains import ActionChains
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC

# ===== EXTRA =====
from dateutil.relativedelta import relativedelta

DOWNLOAD_DIR = r"C:\Download"  # folder chrome tải file
BASE_FOLDER_NAME = r"Weup-nvq/Dữ liệu đối soát/Shopee"
PASSWORD = "Abc123456@"
# ===== CONFIG CHROME =====
options = Options()
options.add_argument(r"--user-data-dir=C:\selenium-profile")
options.add_argument("--start-maximized")
options.add_argument("--remote-debugging-port=9222")
options.add_argument("--no-sandbox")
options.add_argument("--disable-dev-shm-usage")

# ===== LOGIN GOOGLE DRIVE =====
gauth = GoogleAuth()
gauth.LoadClientConfigFile(
    r"D:\Weup\Automation\Step_1\Shopee\client_secret_16263756206-s1lbrsvp2tegplkti9hpkfqno4d4tvob.apps.googleusercontent.com.json"
)
logger.info("Loading Google Drive authentication...")
gauth.LocalWebserverAuth()
drive = GoogleDrive(gauth)
logger.info("[SUCCESS] Google Drive authenticated and ready")


shops = [
    ("nhasachazbook", "//*[contains(text(),'nhasachazbook')]/following::button[.//span[text()='Chi tiết']][1]"),
    ("weupbook_doanhnhan", "//tr[.//text()[contains(.,'weupbook_doanhnhan')]]//button[.//span[text()='Chi tiết']]"),
    ("weupbook", "//tr[.//td[normalize-space()='weupbook']]//button[.//span[normalize-space()='Chi tiết']]")
]

# ================= FILE =================
def get_latest_file(download_dir):
    files = [f for f in os.listdir(download_dir) if f.endswith(".xlsx")]
    if not files:
        logger.error("No XLSX files found in download directory: %s", download_dir)
        raise Exception("❌ Không có file XLSX nào")

    files.sort(key=lambda x: os.path.getmtime(os.path.join(download_dir, x)), reverse=True)
    return os.path.join(download_dir, files[0])


def extract_date_range(file_path):
    filename = os.path.basename(file_path)
    try:
        logger.debug("Extracting date range from filename: %s", filename)
        return filename.split(".")[2]
    except Exception as e:
        logger.error("Filename format error: %s", filename)
        raise Exception(f"❌ Filename không đúng format: {filename}")


# ================= GOOGLE DRIVE =================
def get_or_create_folder(parent_id, folder_name):
    try:
        query = (
            f"'{parent_id}' in parents and title='{folder_name}' "
            f"and mimeType='application/vnd.google-apps.folder' and trashed=false"
        )

        file_list = drive.ListFile({'q': query}).GetList()

        # ===== EXIST =====
        if file_list:
            folder_id = file_list[0]['id']
            logger.info("[FOLDER] Already exists: %s | ID: %s", folder_name, folder_id)
            return folder_id

        # ===== CREATE =====
        logger.info("[FOLDER] Creating new: %s", folder_name)

        folder = drive.CreateFile({
            'title': folder_name,
            'mimeType': 'application/vnd.google-apps.folder',
            'parents': [{'id': parent_id}]
        })
        folder.Upload()

        logger.info("[FOLDER] Created successfully: %s | ID: %s", folder_name, folder['id'])

        return folder['id']

    except Exception as e:
        logger.error("[ERROR] Error creating folder %s: %s", folder_name, str(e))
        raise


def build_folder_path(base_path):
    parent_id = 'root'
    for folder in base_path.split("/"):
        parent_id = get_or_create_folder(parent_id, folder)
    return parent_id


def upload_file(file_path, folder_id, name_file):
    logger.info("Uploading file: %s", file_path)
    file = drive.CreateFile({
        'title': name_file,
        'parents': [{'id': folder_id}]
    })
    file.SetContentFile(file_path)
    file.Upload()
    logger.info("[SUCCESS] File uploaded successfully: %s", name_file)


# ================= SELENIUM COMMON =================
def click(xpath, name=""):
    logger.info("Clicking element: %s", name)
    el = wait.until(EC.presence_of_element_located((By.XPATH, xpath)))

    driver.execute_script("""
        arguments[0].scrollIntoView({block:'center'});
        arguments[0].click();
    """, el)

    time.sleep(1)


def handle_password_popup(password):
    try:
        logger.info("Handling password popup...")
        password_input = WebDriverWait(driver, 3).until(
            EC.presence_of_element_located((By.XPATH, "//input[@type='password']"))
        )
        password_input.clear()
        password_input.send_keys(password)

        confirm_btn = WebDriverWait(driver, 3).until(
            EC.element_to_be_clickable((By.XPATH, "//button[.//span[text()='Xác nhận']]"))
        )
        driver.execute_script("arguments[0].click();", confirm_btn)

        logger.info("[SUCCESS] Password entered successfully")
        time.sleep(2)
    except Exception as e:
        logger.debug("[SKIP] No password popup found: %s", str(e))


def switch_iframe(xpath):
    try:
        logger.info("Switching to iframe...")
        iframe = wait.until(EC.presence_of_element_located((By.XPATH, xpath)))
        driver.switch_to.frame(iframe)
        logger.info("[SUCCESS] Switched to iframe successfully")
    except Exception as e:
        logger.debug("[SKIP] No iframe found: %s", str(e))


# ================= BUSINESS LOGIC =================
def open_finance_section(section="doanh thu", password=PASSWORD):
    try:
        logger.info("Opening finance section: %s", section)
        mapping = {
            "doanh thu": "//ul[contains(@class,'sidebar-submenu')]//a[contains(@href,'income')]",
            "so du tk": "//ul[contains(@class,'sidebar-submenu')]//a[contains(@href,'wallet')]"
        }

        section_key = section.lower().strip()

        if section_key not in mapping:
            logger.error("Invalid finance section: %s", section)
            raise Exception(f"[ERROR] Section không hợp lệ: {section}")


        # click submenu (KHÔNG nối XPath nữa)
        click(mapping[section_key], section.title())

        time.sleep(2)

        # ===== Popup mật khẩu =====
        handle_password_popup(password)

        # ===== iframe =====
        try:
            iframe = wait.until(EC.presence_of_element_located((
                By.XPATH, "//iframe[contains(@src,'income') or contains(@src,'wallet')]"
            )))
            driver.switch_to.frame(iframe)
            logger.info("[SUCCESS] Switched to iframe successfully")
        except Exception as e:
            logger.debug("[SKIP] No iframe found: %s", str(e))

        logger.info("[SUCCESS] Finance section UI ready: %s", section)

    except Exception as e:
        logger.error("[ERROR] Error opening finance section %s: %s", section, str(e))


def click_date_range():
    try:
        logger.info("Clicking date range selector...")
        click("//div[contains(@class,'date-range-btn')]", "Chọn khoảng thời gian")
    except Exception as e:
        logger.error("Error clicking date range: %s", str(e))


def upload_latest_order_to_drive(BASE_FOLDER_NAME, DOWNLOAD_DIR, name_file, shop_name):
    try:
        # ===== GET FILE =====
        file_path = get_latest_file(DOWNLOAD_DIR)
        logger.info("[FILE] Latest file found: %s", file_path)

        # ===== EXTRACT DATE =====
        date_folder_name = extract_date_range(file_path)

        # ===== BUILD FOLDER =====
        base_folder_id = build_folder_path(BASE_FOLDER_NAME)

        # 👉 TẠO FOLDER SHOP
        shop_folder_id = get_or_create_folder(base_folder_id, shop_name)

        # 👉 (OPTION) nếu vẫn muốn chia theo date thì giữ dòng này
        date_folder_id = get_or_create_folder(shop_folder_id, date_folder_name)

        # ===== UPLOAD =====
        upload_file(file_path, date_folder_id, name_file=name_file)

        logger.info("[SUCCESS] Upload completed for file: %s", name_file)

        return file_path, f"{BASE_FOLDER_NAME}/{shop_name}/{date_folder_name}"

    except Exception as e:
        logger.error("[ERROR] Error during upload: %s", str(e))
        return None, None

for shop_name, xpath in shops:
# ===== INIT DRIVER =====
    driver = webdriver.Chrome(options=options)
    wait = WebDriverWait(driver, 30)

    # ===== OPEN SHOPEE =====
    logger.info("Navigating to Shopee seller dashboard...")
    driver.get("https://banhang.shopee.vn/portal/shop")
    time.sleep(4)
    click(xpath, f"Chi tiết shop {shop_name}")
    time.sleep(3)
    # ===== CHECK LOGIN =====
    if "login" in driver.current_url:
        logger.warning("[ALERT] Not logged in to Shopee - manual login required")
        input("Please login and press Enter...")
        logger.info("[SUCCESS] Manual login completed")
    else:
        logger.info("[SUCCESS] Already logged into Shopee")
        
    time.sleep(3)
    # ===== Lấy order =====
    click("//ul[contains(@class,'sidebar-submenu')]//span[normalize-space()='Tất cả']", "Tất cả (Quản lý đơn hàng)")

    click("//div[@data-testid='l1-tab-all']", "Tab Tất cả")

    click("//button[.//span[normalize-space()='Xuất']]", "Xuất")

    #click("//label[normalize-space()='Khoảng thời gian']/following::div[contains(@class,'eds-selector')][1]", "Chọn khoảng thời gian")

    logger.info("[WAIT] Waiting for Shopee to process export...")
    #click("//div[contains(@class,'eds-modal__footer')]//button[.//span[normalize-space()='Xuất']]", "Xuất (Xuất Tất cả Đơn hàng)")

    click("//i[contains(@class,'eds-modal__close')]", "Nút X") # Test bỏ qua phần export file
    click("//button[.//span[text()='Lịch sử Xuất Báo cáo']]", "Lịch sử Xuất Báo cáo")  # Test bỏ qua phần export file

    #time.sleep(150) # Test bỏ qua phần export file
    logger.info("[SUCCESS] Shopee export completed, starting file download...")

    logger.info("Downloading orders file...")
    click(".//button[.//span[normalize-space()='Tải về']]", "Tải về")

    logger.info("Uploading orders to Google Drive...")
    upload_latest_order_to_drive(
        BASE_FOLDER_NAME=BASE_FOLDER_NAME,
        DOWNLOAD_DIR=DOWNLOAD_DIR,
        name_file="orders.xlsx",
        shop_name=shop_name
    )

    # ===== Lấy income =====
    logger.info("[SUCCESS] Orders processing completed")

    logger.info("=" * 50)
    logger.info("Processing Income data...")
    logger.info("=" * 50)
    click("//span[normalize-space()='Tài Chính']/ancestor::div[contains(@class,'sidebar-menu-item')]", "Tài Chính")

    open_finance_section(section="doanh thu")

    click("//div[contains(@class,'date-range-btn')]", "Chọn khoảng thời gian")

    click("//li[normalize-space()='Trong vòng 3 tháng trước']", "Chọn Trong vòng 3 tháng trước")

    logger.info("[WAIT] Waiting for Shopee to process income export...")

    #click("//button[@data-click='export_excel']", "Xuất")
    #time.sleep(150)  # có thể giảm nếu file nhỏ
    click("//button[contains(@class,'report-exporter-toggle') and @data-click='generate_excel']", "Hiển thị danh sách tải") # test

    logger.info("[SUCCESS] Shopee income export completed, starting file download...")

    logger.info("Downloading income file...")
    click("//button[.//span[normalize-space()='Tải về']]", "Tải về")

    logger.info("Uploading income to Google Drive...")
    upload_latest_order_to_drive(
        BASE_FOLDER_NAME=BASE_FOLDER_NAME,
        DOWNLOAD_DIR=DOWNLOAD_DIR,
        name_file="incomes.xlsx",
        shop_name=shop_name
    )

    # ===== Lấy balance =====
    logger.info("[SUCCESS] Income processing completed")

    logger.info("=" * 50)
    logger.info("Processing Balance data...")
    logger.info("=" * 50)
    open_finance_section(section="so du tk")

    click("//div[contains(@class,'date-range-btn')]", "Chọn khoảng thời gian")

    click("//li[normalize-space()='Trong vòng 3 tháng trước']", "Chọn Trong vòng 3 tháng trước")

    logger.info("[WAIT] Waiting for Shopee to process balance export...")

    #click("//button[.//span[text()='Xuất']]", "Xuất")
    click("//button[@data-click='latest_report']", "Danh sách tải xuống") # test
    #time.sleep(150)  # có thể giảm nếu file nhỏ

    logger.info("[SUCCESS] Shopee balance export completed, starting file download...")

    logger.info("Downloading balance file...")
    click("//button[.//span[normalize-space()='Tải về']]", "Tải về")

    logger.info("Uploading balance to Google Drive...")
    upload_latest_order_to_drive(
        BASE_FOLDER_NAME=BASE_FOLDER_NAME,
        DOWNLOAD_DIR=DOWNLOAD_DIR,
        name_file="balance.xlsx",
        shop_name=shop_name
    )
    logger.info("[SUCCESS] Balance processing completed")
    logger.info("=" * 50)
    logger.info("All automation tasks completed successfully!")
    logger.info("=" * 50)
    logger.info("[SUCCESS] Done with shop: %s", shop_name)

logger.info("========= All Shopee shops completed ==========")