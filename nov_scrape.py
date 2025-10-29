import os
import time
from pathlib import Path

from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC

# config
START_URL = "https://uarb.novascotia.ca/fmi/webd/UARB15"
SEARCH_TYPE_VALUE = "Electricity"
MATTER_TITLE_PREFIX = "E-ANT-C-08:"  # note the colon from your screenshot
MAX_DOWNLOADS = 2

DOWNLOAD_DIR = str(Path.cwd() / "ns_downloads")
os.makedirs(DOWNLOAD_DIR, exist_ok=True)


def make_driver(download_dir: str):
    chrome_opts = Options()
    chrome_opts.add_argument("--window-size=1400,900")
    prefs = {
        "download.default_directory": download_dir,
        "download.prompt_for_download": False,
        "download.directory_upgrade": True,
        "plugins.always_open_pdf_externally": True,
    }
    chrome_opts.add_experimental_option("prefs", prefs)

    driver = webdriver.Chrome(options=chrome_opts)
    return driver


def safe_click(driver, el):
    try:
        el.click()
    except Exception:
        driver.execute_script("arguments[0].click();", el)


def finished_download_count(download_dir):
    # ignore in-progress .crdownload
    return len([
        f for f in os.listdir(download_dir)
        if not f.endswith(".crdownload")
    ])


# load page, choose Type = Electricity, run Search
from selenium.webdriver.common.keys import Keys

def select_type_and_search(driver):
    wait = WebDriverWait(driver, 30)

    driver.get(START_URL)
    
    type_field = wait.until(
        EC.presence_of_element_located(
            (By.XPATH, "/html/body/div[1]/div/div[2]/div[2]/div/div/div/div/div[2]/div/div/div[1]/div/div[6]/div/div[1]")
        )
    )

    # Scroll that field into view
    driver.execute_script(
        "arguments[0].scrollIntoView({block:'center'});",
        type_field
    )
    
    safe_click(driver, type_field)

    driver.execute_script(
        "arguments[0].setAttribute('contenteditable','true'); arguments[0].innerText = 'Electricity';",
        type_field
    )

    type_field.send_keys(Keys.ENTER)

    time.sleep(0.5)


    all_buttons = wait.until(
        EC.presence_of_all_elements_located(
            (By.CSS_SELECTOR, "button.fm-widget.v-widget.text.fm-widget-text.inner_border")
        )
    )
    search_button = all_buttons[0]

    driver.execute_script(
        "arguments[0].scrollIntoView({block:'center'});",
        search_button
    )
    safe_click(driver, search_button)

    wait.until(
        EC.presence_of_element_located(
            (
                By.XPATH,
                f"//div[contains(@class,'v-label') "
                f"and starts-with(normalize-space(.), '{MATTER_TITLE_PREFIX}')]"
            )
        )
    )


# click the E-ANT-C-08 matter card

def open_target_matter(driver):
    wait = WebDriverWait(driver, 30)

    matter_block = wait.until(
        EC.element_to_be_clickable(
            (
                By.XPATH,
                f"//div[contains(@class,'v-label') "
                f"and starts-with(normalize-space(.), '{MATTER_TITLE_PREFIX}')]"
            )
        )
    )

    # scroll and click it
    driver.execute_script(
        "arguments[0].scrollIntoView({block:'center'});", matter_block
    )
    safe_click(driver, matter_block)

    # wait for the detail page to load tabs like "Exhibits – 15"
    wait.until(
        EC.presence_of_element_located(
            (
                By.XPATH,
                "//button[contains(., 'Exhibits')]"
            )
        )
    )



# go to the Exhibits tab
def open_exhibits_tab(driver):
    wait = WebDriverWait(driver, 20)

    exhibits_button = wait.until(
        EC.element_to_be_clickable(
            (
                By.XPATH,
                "//button[contains(., 'Exhibits')]"
            )
        )
    )

    driver.execute_script(
        "arguments[0].scrollIntoView({block:'center'});", exhibits_button
    )
    safe_click(driver, exhibits_button)

    wait.until(
        EC.presence_of_element_located(
            (
                By.XPATH,
                "//button[contains(., 'GO GET IT') or contains(., 'Go Get It') or contains(., 'GET IT')]"
            )
        )
    )


# download exhibits

def download_exhibits(driver, max_files, download_dir):
    wait = WebDriverWait(driver, 30)

    buttons = wait.until(
        EC.presence_of_all_elements_located(
            (
                By.XPATH,
                "//button[contains(., 'GO GET IT') or "
                "contains(., 'Go Get It') or "
                "contains(., 'GET IT')]"
            )
        )
    )

    downloaded_so_far = 0

    for idx, b in enumerate(buttons, start=1):
        if downloaded_so_far >= max_files:
            print("Reached download limit before clicking next GO GET IT.")
            break

        print(f"[INFO] Clicking GO GET IT #{idx}")
        driver.execute_script(
            "arguments[0].scrollIntoView({block:'center'});", b
        )
        safe_click(driver, b)

        print("[INFO] Handling Export / Download / Close modals")
        handle_download_flow(driver, wait, download_dir)

        downloaded_so_far += 1
        print(f"[INFO] Completed {downloaded_so_far}/{max_files} exhibit downloads")

        if downloaded_so_far >= max_files:
            print("Reached download limit after this GO GET IT.")
            break

    # give Chrome time to finish writing files
    time.sleep(3)
    print("Exhibit download step complete.")
    
def handle_download_flow(driver, wait, download_dir):
    # click OK in "Export Field to File"
    ok_el = wait.until(
        EC.presence_of_element_located(
            (
                By.XPATH,
                "/html/body/div[2]/div[3]/div/div/div[3]/div/div/div[3]/div/div[3]/div"
            )
        )
    )
    driver.execute_script(
        "arguments[0].scrollIntoView({block:'center'});",
        ok_el
    )
    safe_click(driver, ok_el)

    # brief pause to allow next modal render
    time.sleep(0.4)

    # click the filename in "Download Files"
    download_el = wait.until(
        EC.presence_of_element_located(
            (
                By.XPATH,
                "/html/body/div[2]/div[3]/div/div/div[3]/div/div/div[3]/div/table/tbody/tr/td[3]/div"
            )
        )
    )
    driver.execute_script(
        "arguments[0].scrollIntoView({block:'center'});",
        download_el
    )
    safe_click(driver, download_el)

    # let Chrome actually start saving file
    time.sleep(2)

    # click close button in that same modal
    close_el = wait.until(
        EC.presence_of_element_located(
            (
                By.XPATH,
                "/html/body/div[2]/div[3]/div/div/div[3]/div/div/div[5]/div/div/div"
            )
        )
    )
    driver.execute_script(
        "arguments[0].scrollIntoView({block:'center'});",
        close_el
    )
    safe_click(driver, close_el)

    time.sleep(0.5)


def main():
    driver = make_driver(DOWNLOAD_DIR)
    try:
        # 1. go to site, pick Electricity, hit Search
        select_type_and_search(driver)

        # 2. click the container
        open_target_matter(driver)

        # 3. switch to the exhibits tab
        open_exhibits_tab(driver)

        # 4. download exhibits stop after limit
        download_exhibits(driver, MAX_DOWNLOADS, DOWNLOAD_DIR)

        print("Done. Check ns_downloads for files.")
    finally:
        driver.quit()


if __name__ == "__main__":
    main()
