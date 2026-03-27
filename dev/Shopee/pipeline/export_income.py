import time
import datetime
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.common.action_chains import ActionChains

wait = WebDriverWait(driver, 10)

# ================= HÀM HỖ TRỢ =================
def click(xpath, name=""):
    """
    Click vào element bằng JavaScript và scroll vào giữa màn hình
    """
    try:
        print(f"👉 Click: {name}")
        el = wait.until(EC.presence_of_element_located((By.XPATH, xpath)))
        driver.execute_script("""
            arguments[0].scrollIntoView({block:'center'});
            arguments[0].click();
        """, el)
        time.sleep(1)
    except Exception as e:
        print(f"❌ Lỗi khi click {name}:", e)

def open_revenue_section(password="Abc123456@"):
    """
    Mở UI Doanh Thu, nhập mật khẩu nếu có và switch iframe nếu cần
    """
    try:
        # Click menu Doanh Thu
        revenue_xpath = "//li[contains(@class,'ps_menu_finance')]//span[text()='Doanh Thu']"
        click(revenue_xpath, "Doanh Thu")
        time.sleep(2)

        # Popup mật khẩu
        try:
            password_input = WebDriverWait(driver, 3).until(
                EC.presence_of_element_located((By.XPATH, "//input[@type='password']"))
            )
            password_input.clear()
            password_input.send_keys(password)
            confirm_btn = WebDriverWait(driver, 3).until(
                EC.element_to_be_clickable((By.XPATH, "//button[.//span[text()='Xác nhận']]"))
            )
            driver.execute_script("arguments[0].click();", confirm_btn)
            print("✅ Đã xác nhận popup mật khẩu")
            time.sleep(2)
        except:
            print("⏭️ Không có popup mật khẩu hoặc đã nhập trước đó")

        # Switch vào iframe Doanh Thu nếu có
        try:
            iframe = wait.until(EC.presence_of_element_located(
                (By.XPATH, "//iframe[contains(@src,'revenue')]")
            ))
            driver.switch_to.frame(iframe)
            print("✅ Đã switch vào iframe Doanh Thu")
        except:
            print("⏭️ Không cần switch iframe")

        print("✅ UI Doanh Thu đã load xong")

    except Exception as e:
        print("❌ Lỗi khi mở Doanh Thu:", e)

def click_date_range_button():
    """
    Click vào nút hiển thị khoảng thời gian
    """
    try:
        date_range_xpath = "//div[contains(@class,'date-range-btn')]"
        click(date_range_xpath, "Chọn khoảng thời gian")
    except Exception as e:
        print("❌ Lỗi khi click nút khoảng thời gian:", e)

def hover_day_tab():
    """
    Hover chuột vào tab 'Chọn ngày' trong dropdown calendar
    """
    try:
        day_tab_xpath = "//li[contains(text(),'Chọn ngày')]"
        day_tab = wait.until(EC.presence_of_element_located((By.XPATH, day_tab_xpath)))
        ActionChains(driver).move_to_element(day_tab).perform()
        print("👉 Hover: Chọn ngày")
        time.sleep(1)
    except Exception as e:
        print("❌ Lỗi khi hover vào tab Chọn ngày:", e)

# ================= MAIN FLOW =================
open_revenue_section()
click_date_range_button()
hover_day_tab()

# ===== Chọn ngày hôm nay =====
today = datetime.datetime.today()
day = today.day
day_xpath = f"//div[contains(@class,'eds-daterange-picker-panel__body-left')]//span[text()='{day}']"
click(day_xpath, f"Chọn ngày hôm nay ({day})")

# ===== Quay về tháng trước =====
prev_month_xpath = "//div[contains(@class,'eds-picker-header')]//i[contains(@class,'eds-picker-header__prev')][2]"
click(prev_month_xpath, "Prev tháng trước")

# ===== Chọn ngày tương ứng trong tháng trước =====
click(day_xpath, f"Chọn ngày tháng trước ({day})")

# ===== Click Xuất =====
export_xpath = "//button[@data-click='export_excel']"
click(export_xpath, "Xuất")

# ===== Chờ xử lý & tải file =====
print("⏳ Chờ Shopee xử lý export...")
time.sleep(200)  # hoặc tăng nếu file lớn

download_xpath = "//button[.//span[normalize-space()='Tải về']]"
click(download_xpath, "Tải về")

file_path = get_latest_file()
print("📥 File:", file_path)

# ===== Xử lý Google Drive =====
date_folder_name = extract_date_range(file_path)
date_folder_name_path = BASE_FOLDER_NAME + "/" + date_folder_name
print("📁 Folder name in gg drive:", date_folder_name_path)

base_folder_id = build_folder_path(BASE_FOLDER_NAME)
date_folder_id = get_or_create_folder(base_folder_id, date_folder_name)

upload_file(file_path, date_folder_id, name_file="income.xlsx")
print("✅ Hoàn tất upload file lên Google Drive")