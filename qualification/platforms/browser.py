"""Run from the repository root. Chrome on Linux is not ChromeOS evidence."""
import sys
from pathlib import Path
from threading import Thread
from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from http.server import ThreadingHTTPServer
from chromebook import DeviceCheck

options = webdriver.ChromeOptions()
options.add_argument("--headless=new")
with ThreadingHTTPServer(("127.0.0.1", 0), DeviceCheck) as server, webdriver.Chrome(options=options) as driver:
    Thread(target=server.serve_forever, daemon=True).start()
    try:
        print(driver.capabilities["browserVersion"], driver.capabilities["platformName"])
        for w, h in [(1366, 768), (768, 1024), (390, 844)]:
            driver.set_window_size(w, h)
            driver.get(f"http://127.0.0.1:{server.server_port}/")
            wait = WebDriverWait(driver, 30)
            wait.until(lambda d: d.find_element(By.ID, "health").text.startswith("ok"))
            wait.until(lambda d: d.find_elements(By.CSS_SELECTOR, "#research-proposals li"))
            assert driver.find_element(By.TAG_NAME, "h1").text == "Hive Mind"
            print("Dashboard and proposals loaded", driver.get_window_size())
        driver.get(f"http://127.0.0.1:{server.server_port}/device-check")
        wait.until(lambda d: d.find_element(By.ID, "result").text ==
                   "Dashboard passed, ChromeOS unconfirmed")
        print("Device harness renders and refuses a ChromeOS claim on Linux")
    finally:
        server.shutdown()
