# Automated Testing of a Student Registration Form (Selenium WebDriver)

A complete college project: a polished registration form, 25 automated test cases, and a
self-generated HTML report with screenshots. **No administrator rights are needed anywhere.**

## Quick start (Windows / macOS / Linux)
1. Install Python 3.9+ from python.org. On Windows choose **"Install just for me"** (untick "for all users")
   and tick **"Add python.exe to PATH"**. No admin prompt appears.
2. Open this folder in a terminal and run:
   ```
   python -m pip install --user -r requirements.txt
   python run_tests.py --open
   ```
   (Windows: or just double-click `run_tests.bat`.)
3. Selenium Manager downloads the right browser driver into your user cache automatically.
   You only need Chrome, Edge or Firefox already installed (Edge comes with Windows).

## Useful options
| Command | What it does |
|---|---|
| `python run_tests.py` | Chrome with a visible window |
| `python run_tests.py --browser edge` | Use `chrome`, `edge` or `firefox` |
| `python run_tests.py --headless` | No window, fastest |
| `python run_tests.py --slow 0.6` | Slow motion, great for live demos / viva |
| `python run_tests.py --open` | Opens the HTML report afterwards |

Open the form yourself by double-clicking `registration_form/index.html` (no web server needed).

## Project structure
```
registration_form/index.html   The application under test (HTML + CSS + JS)
config.py                      Driver factory (Chrome / Edge / Firefox) and paths
test_registration.py           25 Selenium test cases (unittest)
run_tests.py                   Runner + HTML/CSV report generator
reports/                       Output: latest_report.html, latest_results.csv, timestamped copies
```

## Test cases
| ID | Checks |
|---|---|
| TC01-02 | Page loads, title/heading, all fields and buttons present |
| TC03 | Valid registration succeeds and shows enrollment number (SR-YYYY-NNNNN) |
| TC04-05 | Empty form shows 10 errors; each required field individually blocks submit |
| TC06-07 | Invalid / valid email formats |
| TC08 | Phone: length, letters, first digit |
| TC09-10 | Name rules and 30-character limit |
| TC11-13 | Password rules, strength meter, confirm-password match |
| TC14 | Show / hide password toggle |
| TC15-16 | Future date of birth, minimum age 16 |
| TC17 | Terms must be accepted |
| TC18-19 | Errors clear after fixing; Clear form resets everything |
| TC20 | Live student ID card preview |
| TC21 | SQL / script injection strings rejected |
| TC22-23 | Duplicate email blocked; Register another student |
| TC24-25 | Keyboard tab order; mobile layout without horizontal scroll |

## Selenium concepts demonstrated (for your viva)
- Locators: `By.ID`, `By.CSS_SELECTOR`, `By.TAG_NAME`
- Actions: `send_keys`, `click`, `Select` dropdowns, key presses (`Keys.TAB`)
- Explicit waits: `WebDriverWait` + `expected_conditions`
- JavaScript execution: setting a date input and clearing `localStorage`
- Test fixtures: `setUpClass`, `setUp`, `tearDown`, `tearDownClass`
- Positive, negative, boundary-value and security testing; data-driven loops
- Screenshots per test and automated reporting

## Adding your own test
Add a method named `test_tc26_something` to `StudentRegistrationTests`. Use `self.register(...)` to fill the
form, then `assert...` on `self.err("field")` or `self.success_visible()`. The report picks it up automatically.

## Troubleshooting
- **"No module named selenium"**: run `python -m pip install --user -r requirements.txt`.
- **Driver download blocked** (college network/proxy): try `--browser edge` or connect to a hotspot once; the driver is cached afterwards.
- **Browser not found**: install Chrome, Edge or Firefox for your user account, or pick another with `--browser`.
