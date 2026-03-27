# Login Shopee
from selenium import webdriver
from selenium.webdriver.chrome.options import Options

options = Options()

# 👉 DÙNG PROFILE RIÊNG
options.add_argument(r"--user-data-dir=C:\selenium-profile")

# fix crash
options.add_argument("--remote-debugging-port=9222")
options.add_argument("--no-sandbox")
options.add_argument("--disable-dev-shm-usage")

options.add_argument("--start-maximized")

driver = webdriver.Chrome(options=options)

driver.get("https://subaccount.shopee.com/chat-distribution/shops")

print("✅ DONE")

# Login drive
import os
import time
import pandas as pd
from datetime import datetime
from pydrive2.auth import GoogleAuth
from pydrive2.drive import GoogleDrive

DOWNLOAD_DIR = r"C:\Download"  # folder chrome tải file
BASE_FOLDER_NAME = r"Weup-nvq/Dữ liệu đối soát/Shopee"
def get_latest_file():
    files = [f for f in os.listdir(DOWNLOAD_DIR) if f.endswith(".xlsx")]

    if not files:
        raise Exception("❌ Không có file XLSX nào")

    files = sorted(
        files,
        key=lambda x: os.path.getmtime(os.path.join(DOWNLOAD_DIR, x)),
        reverse=True
    )

    return os.path.join(DOWNLOAD_DIR, files[0])

def extract_date_range(file_path):
    filename = os.path.basename(file_path)

    # Order.all.20260322_20260325.xlsx
    date_range = filename.split(".")[2]  # lấy phần 20260322_20260325

    return date_range

gauth = GoogleAuth()
gauth.LoadClientConfigFile(r"D:\Weup\Automation\Step_1\Shopee\client_secret_16263756206-s1lbrsvp2tegplkti9hpkfqno4d4tvob.apps.googleusercontent.com.json")
gauth.LocalWebserverAuth()
drive = GoogleDrive(gauth)

def get_or_create_folder(parent_id, folder_name):
    query = f"'{parent_id}' in parents and title='{folder_name}' and mimeType='application/vnd.google-apps.folder' and trashed=false"
    file_list = drive.ListFile({'q': query}).GetList()
    
    if file_list:
        return file_list[0]['id']
    
    folder = drive.CreateFile({
        'title': folder_name,
        'mimeType': 'application/vnd.google-apps.folder',
        'parents': [{'id': parent_id}]
    })
    folder.Upload()
    
    return folder['id']

def build_folder_path(base_path):
    parent_id = 'root'
    
    for folder in base_path.split("/"):
        parent_id = get_or_create_folder(parent_id, folder)
    
    return parent_id

def upload_file(file_path, folder_id, name_file):
    file = drive.CreateFile({
        'title': name_file,
        'parents': [{'id': folder_id}]
    })
    
    file.SetContentFile(file_path)
    file.Upload()
    
    print("✅ Upload thành công")

