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
BASE_FOLDER_NAME = r"Weup-nvq/Dữ liệu đối soát/Sandbox/Sandbox"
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
# ===== GET LATEST FILE =====
def get_latest_file(download_dir):
    files = [f for f in os.listdir(download_dir) if f.endswith(".xlsx")]
    if not files:
        raise Exception(f"❌ Không có file XLSX nào trong {download_dir}")
    files.sort(key=lambda x: os.path.getmtime(os.path.join(download_dir, x)), reverse=True)
    return os.path.join(download_dir, files[0])


# ===== GET OR CREATE FOLDER TRÊN DRIVE =====
def get_or_create_folder(parent_id, folder_name, retries=3, delay=5):
    for attempt in range(retries):
        try:
            query = (
                f"'{parent_id}' in parents and title='{folder_name}' "
                f"and mimeType='application/vnd.google-apps.folder' and trashed=false"
            )
            file_list = drive.ListFile({'q': query}).GetList()
            if file_list:
                folder_id = file_list[0]['id']
                logger.info("[FOLDER] Already exists: %s | ID: %s", folder_name, folder_id)
                return folder_id

            # Nếu chưa có thì tạo mới
            folder = drive.CreateFile({
                'title': folder_name,
                'mimeType': 'application/vnd.google-apps.folder',
                'parents': [{'id': parent_id}]
            })
            folder.Upload()
            logger.info("[FOLDER] Created successfully: %s | ID: %s", folder_name, folder['id'])
            return folder['id']
        except Exception as e:
            logger.warning("[WARN] Attempt %s to get/create folder failed: %s", attempt+1, str(e))
            time.sleep(delay)
    raise Exception(f"❌ Không thể tạo/get folder '{folder_name}' trên Drive sau {retries} lần")


# ===== BUILD FOLDER PATH =====
def build_folder_path(base_path):
    parent_id = 'root'
    for folder in base_path.split("/"):
        parent_id = get_or_create_folder(parent_id, folder)
    return parent_id


# ===== UPLOAD FILE VỚI RESUMABLE UPLOAD =====
def upload_file(file_path, folder_id, retries=3, delay=5):
    name_file = os.path.basename(file_path)
    for attempt in range(retries):
        try:
            file_drive = drive.CreateFile({
                'title': name_file,
                'parents': [{'id': folder_id}]
            })
            file_drive.SetContentFile(file_path)
            file_drive.Upload()  # sửa ở đây, bỏ {'resumable': True}
            logger.info("[SUCCESS] File uploaded: %s", name_file)
            return
        except Exception as e:
            logger.warning("[WARN] Attempt %s to upload file failed: %s", attempt+1, str(e))
            time.sleep(delay)
    raise Exception(f"❌ Không thể upload file '{name_file}' sau {retries} lần")


# ===== HÀM CHÍNH =====
def upload_latest_order_to_drive(BASE_FOLDER_NAME, DOWNLOAD_DIR):
    try:
        # Lấy file mới nhất
        file_path = get_latest_file(DOWNLOAD_DIR)
        logger.info("[FILE] Latest file found: %s", file_path)

        # Build folder trên Drive
        folder_id = build_folder_path(BASE_FOLDER_NAME)

        # Upload file giữ nguyên tên
        upload_file(file_path, folder_id)

        return file_path, f"{BASE_FOLDER_NAME}/{os.path.basename(file_path)}"

    except Exception as e:
        logger.error("[ERROR] Upload failed: %s", str(e))
        return None, None
    
def click(xpath, name=""):
    logger.info("Clicking element: %s", name)
    el = wait.until(EC.presence_of_element_located((By.XPATH, xpath)))

    driver.execute_script("""
        arguments[0].scrollIntoView({block:'center'});
        arguments[0].click();
    """, el)

    time.sleep(1)

driver = webdriver.Chrome(options=options)
wait = WebDriverWait(driver, 30)

# ===== OPEN SHOPEE =====
logger.info("Navigating to Shopee seller dashboard...")
driver.get("https://weup.sandbox.com.vn/marketing/thu-kho-tac-nghiep")
time.sleep(2)
# ================= SELENIUM COMMON =================
click("//input[contains(@class,'class-custom-input')]", "Chọn khoảng thời gian")
click("//*[contains(text(),'30 ngày trước')]", "Chọn 30 ngày trước")
click("//button[.//span[normalize-space()='Tìm kiếm']]", "Tìm kiếm")
click("//div[contains(@class,'button-icon')]//span[contains(@class,'anticon-down')]", "Mở tìm kiếm")
click("//nz-select-top-control[.//nz-select-placeholder[contains(text(),'Đơn vị vận chuyển')]]",
      "Chọn đơn vị vận chuyển")
click("//div[contains(@class,'ant-select-item-option-content') and normalize-space()='SPX Express']",
      "Chọn SPX Express")
click("//button[.//span[normalize-space()='Tìm kiếm']]", "Tìm kiếm")
click("//button[.//span[normalize-space()='Chức năng khác']]", "Chức năng khác")
click("//li[.//span[normalize-space(text())='Export excel kiểu 2']]", "Export excel kiểu 2")

upload_latest_order_to_drive(BASE_FOLDER_NAME, DOWNLOAD_DIR)