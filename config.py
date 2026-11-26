"""Shared settings and WebDriver factory. Nothing here needs administrator rights:
Selenium Manager (built into Selenium 4.6+) downloads the matching driver into your
user profile cache the first time you run the tests."""
import os
from pathlib import Path
from selenium import webdriver

ROOT = Path(__file__).resolve().parent
FORM_URL = (ROOT / "registration_form" / "index.html").as_uri()   # file:// URL, no web server needed
REPORT_DIR = ROOT / "reports"


def make_driver(browser=None, headless=None):
    browser = (browser or os.getenv("BROWSER", "chrome")).lower()
    headless = headless if headless is not None else os.getenv("HEADLESS", "0") == "1"
    if browser == "firefox":
        opts = webdriver.FirefoxOptions()
        if headless:
            opts.add_argument("-headless")
        driver = webdriver.Firefox(options=opts)
    elif browser == "edge":
        opts = webdriver.EdgeOptions()
        if headless:
            opts.add_argument("--headless=new")
        driver = webdriver.Edge(options=opts)
    else:
        opts = webdriver.ChromeOptions()
        if headless:
            opts.add_argument("--headless=new")
        opts.add_argument("--disable-search-engine-choice-screen")
        driver = webdriver.Chrome(options=opts)
    driver.set_window_size(1366, 900)
    return driver
