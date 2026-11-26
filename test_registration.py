"""Selenium WebDriver test suite for the Student Registration Form.
Each test method is one test case (TCxx). The docstring's first line is the title shown in the report."""
import os
import re
import time
import unittest
from datetime import date, timedelta

from selenium.webdriver.common.by import By
from selenium.webdriver.common.keys import Keys
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.support.ui import Select, WebDriverWait

import config

SLOW = float(os.getenv("SLOW", "0"))          # seconds to pause after each action (handy for live demos)
FIELDS = ["firstName", "lastName", "email", "phone", "dob", "gender", "course", "password", "confirmPassword", "terms"]
VALID = dict(firstName="Aarav", lastName="Sharma", email="aarav.sharma@example.com", phone="9876543210",
             dob="2005-04-12", gender="Male", course="B.Tech Computer Science",
             password="Secure@123", confirmPassword="Secure@123", terms=True)


def years_ago(n):
    return (date.today() - timedelta(days=365 * n)).isoformat()


class StudentRegistrationTests(unittest.TestCase):
    browser_info = "unknown"

    # ---------- fixtures ----------
    @classmethod
    def setUpClass(cls):
        cls.d = config.make_driver()
        caps = cls.d.capabilities
        StudentRegistrationTests.browser_info = f"{caps.get('browserName', '?').title()} {caps.get('browserVersion', '')}".strip()
        cls.wait = WebDriverWait(cls.d, 8)

    @classmethod
    def tearDownClass(cls):
        cls.d.quit()

    def setUp(self):
        self.d.get(config.FORM_URL)
        self.d.execute_script("localStorage.clear()")
        self.wait.until(EC.visibility_of_element_located((By.ID, "regForm")))

    def tearDown(self):
        self.shot_b64 = self.d.get_screenshot_as_base64()      # picked up by the report generator

    # ---------- helpers ----------
    def el(self, element_id):
        return self.d.find_element(By.ID, element_id)

    def pause(self):
        if SLOW:
            time.sleep(SLOW)

    def type(self, field, value):
        e = self.el(field)
        e.clear()
        e.send_keys(value, Keys.TAB)                           # TAB blurs the field so validation fires
        self.pause()

    def set_date(self, value):
        self.d.execute_script(
            "const e=arguments[0];e.value=arguments[1];e.dispatchEvent(new Event('input',{bubbles:true}));"
            "e.dispatchEvent(new Event('change',{bubbles:true}));", self.el("dob"), value)
        self.pause()

    def click_label(self, for_id):
        self.d.find_element(By.CSS_SELECTOR, f"label[for='{for_id}']").click()
        self.pause()

    def err(self, field):
        return self.el(f"err-{field}").text.strip()

    def submit(self):
        self.el("submitBtn").click()
        self.pause()

    def success_visible(self):
        return self.el("successPanel").is_displayed()

    def register(self, **overrides):
        """Fill the form with valid data (overridden/omitted via kwargs) and press submit.
        Pass a field as '' or None to leave it empty / unchosen."""
        data = {**VALID, **overrides}
        for f in ("firstName", "lastName", "email", "phone", "password", "confirmPassword"):
            if data[f]:
                self.type(f, data[f])
        if data["dob"]:
            self.set_date(data["dob"])
        if data["gender"]:
            self.click_label("gender" + data["gender"])
        if data["course"]:
            Select(self.el("course")).select_by_visible_text(data["course"])
        if data["terms"]:
            self.click_label("terms")
        self.submit()

    # ---------- test cases ----------
    def test_tc01_page_loads(self):
        """Registration page loads with the correct title and heading"""
        self.assertIn("Student Registration", self.d.title)
        self.assertEqual(self.d.find_element(By.TAG_NAME, "h1").text, "Student registration")

    def test_tc02_all_fields_present(self):
        """All form fields and both buttons are displayed"""
        for fid in ["firstName", "lastName", "email", "phone", "dob", "course", "password", "confirmPassword",
                    "genderMale", "genderFemale", "genderOther", "submitBtn", "resetBtn"]:
            self.assertTrue(self.d.find_element(By.ID, fid).is_enabled(), f"{fid} not found/enabled")
        self.assertTrue(self.el("firstName").is_displayed())

    def test_tc03_valid_registration(self):
        """Valid data registers successfully and shows an enrollment number"""
        self.register()
        self.wait.until(EC.visibility_of_element_located((By.ID, "successPanel")))
        self.assertIn("Aarav", self.el("successMessage").text)
        self.assertRegex(self.el("enrollmentId").text, r"^SR-\d{4}-\d{5}$")
        self.assertFalse(self.el("regForm").is_displayed())

    def test_tc04_empty_form_shows_all_errors(self):
        """Submitting an empty form shows an error under every field"""
        self.submit()
        for f in FIELDS:
            self.assertTrue(self.err(f), f"No error message for '{f}'")
        self.assertFalse(self.success_visible())
        self.assertIn("Fix 10 fields", self.el("formStatus").text)

    def test_tc05_each_required_field_blocks_submit(self):
        """Leaving any single required field empty blocks registration"""
        for f in FIELDS:
            self.d.get(config.FORM_URL)
            self.register(**{f: None})
            self.assertTrue(self.err(f), f"Missing error when '{f}' left empty")
            self.assertFalse(self.success_visible(), f"Form submitted with '{f}' empty")

    def test_tc06_invalid_emails_rejected(self):
        """Malformed email addresses are rejected"""
        for bad in ["plainaddress", "@no-user.com", "user@", "user@domain", "user name@x.com", "a@b.c"]:
            self.type("email", bad)
            self.assertIn("valid email", self.err("email"), f"Accepted bad email: {bad}")

    def test_tc07_valid_emails_accepted(self):
        """Well-formed email addresses are accepted"""
        for good in ["a.b@c.co", "user+tag@mail.example.org", "student_01@college.edu.in"]:
            self.type("email", good)
            self.assertEqual(self.err("email"), "", f"Rejected valid email: {good}")

    def test_tc08_invalid_phone_rejected(self):
        """Phone numbers that are not 10 digits starting 6-9 are rejected"""
        for bad in ["12345", "98765abcde", "5876543210", "abcdefghij", "987654321"]:
            self.type("phone", bad)
            self.assertTrue(self.err("phone"), f"Accepted bad phone: {bad}")
        self.type("phone", "9876543210")
        self.assertEqual(self.err("phone"), "")

    def test_tc09_name_rules(self):
        """Names reject digits, symbols and single letters but allow hyphen/apostrophe"""
        for bad in ["A4ron", "A", "<b>x</b>", "   ", "Ra$hi"]:
            self.type("firstName", bad)
            self.assertTrue(self.err("firstName"), f"Accepted bad name: {bad!r}")
        for good in ["Mary-Anne", "O'Neil", "Aarav"]:
            self.type("firstName", good)
            self.assertEqual(self.err("firstName"), "", f"Rejected valid name: {good}")

    def test_tc10_name_max_length(self):
        """First name field stops accepting characters after 30"""
        self.el("firstName").send_keys("A" * 45)
        self.assertEqual(len(self.el("firstName").get_attribute("value")), 30)

    def test_tc11_weak_passwords_rejected(self):
        """Passwords missing length, case, digit or symbol are rejected"""
        for bad in ["Sh0rt!", "alllowercase1!", "ALLUPPERCASE1!", "NoDigits!!x", "NoSpecial123"]:
            self.type("password", bad)
            self.assertIn("Password needs", self.err("password"), f"Accepted weak password: {bad}")
        self.type("password", "Secure@123")
        self.assertEqual(self.err("password"), "")

    def test_tc12_password_strength_meter(self):
        """Strength meter shows Weak, Fair, Good and Strong correctly"""
        for pw, label in [("abc", "Weak"), ("abcd1234", "Fair"), ("Abcdefg1", "Good"), ("Secure@123", "Strong")]:
            e = self.el("password")
            e.clear()
            e.send_keys(pw)
            self.assertEqual(self.el("strengthLabel").text, label, f"Wrong label for {pw}")

    def test_tc13_password_mismatch(self):
        """Mismatching confirm-password is flagged, matching one is accepted"""
        self.type("password", "Secure@123")
        self.type("confirmPassword", "Different@123")
        self.assertIn("match", self.err("confirmPassword"))
        self.type("confirmPassword", "Secure@123")
        self.assertEqual(self.err("confirmPassword"), "")

    def test_tc14_show_hide_password(self):
        """Show/Hide button toggles password visibility"""
        self.assertEqual(self.el("password").get_attribute("type"), "password")
        self.el("togglePassword").click()
        self.assertEqual(self.el("password").get_attribute("type"), "text")
        self.assertEqual(self.el("togglePassword").text, "Hide")
        self.el("togglePassword").click()
        self.assertEqual(self.el("password").get_attribute("type"), "password")

    def test_tc15_future_dob_rejected(self):
        """Future date of birth is rejected"""
        self.set_date((date.today() + timedelta(days=30)).isoformat())
        self.assertIn("future", self.err("dob"))

    def test_tc16_age_limit(self):
        """Applicants under 16 are rejected; 17 and over are accepted"""
        self.set_date(years_ago(15))
        self.assertIn("at least 16", self.err("dob"))
        self.set_date(years_ago(17))
        self.assertEqual(self.err("dob"), "")

    def test_tc17_terms_required(self):
        """Registration is blocked until terms are accepted"""
        self.register(terms=False)
        self.assertIn("Accept", self.err("terms"))
        self.assertFalse(self.success_visible())

    def test_tc18_error_clears_after_correction(self):
        """Error message disappears once the field is corrected"""
        self.submit()
        self.assertTrue(self.err("email"))
        self.type("email", "fixed@example.com")
        self.assertEqual(self.err("email"), "")
        self.assertIn("valid", self.el("f-email").get_attribute("class"))

    def test_tc19_reset_button_clears_form(self):
        """Clear form button empties every field and removes errors"""
        self.register(email="bad-email")
        self.el("resetBtn").click()
        time.sleep(0.3)
        for f in ["firstName", "lastName", "email", "phone", "password", "confirmPassword"]:
            self.assertEqual(self.el(f).get_attribute("value"), "", f"{f} not cleared")
        self.assertEqual(self.el("course").get_attribute("value"), "")
        self.assertFalse(self.el("genderMale").is_selected())
        self.assertEqual(self.err("email"), "")

    def test_tc20_live_id_card_preview(self):
        """Student ID card preview updates as the user types"""
        self.type("firstName", "Aarav")
        self.type("lastName", "Sharma")
        Select(self.el("course")).select_by_visible_text("MBA")
        self.assertEqual(self.el("cardName").text, "Aarav Sharma")
        self.assertEqual(self.el("cardInitials").text, "AS")
        self.assertEqual(self.el("cardCourse").text, "MBA")

    def test_tc21_injection_inputs_rejected(self):
        """SQL and script injection strings are rejected by validation"""
        self.type("firstName", "'; DROP TABLE students;--")
        self.assertTrue(self.err("firstName"))
        self.type("email", "<img src=x onerror=alert(1)>@x.com")
        self.assertTrue(self.err("email"))
        self.type("lastName", "<script>alert(1)</script>")
        self.assertTrue(self.err("lastName"))

    def test_tc22_duplicate_email_blocked(self):
        """Same email cannot register twice"""
        self.register()
        self.wait.until(EC.visibility_of_element_located((By.ID, "successPanel")))
        self.el("newRegistration").click()
        self.wait.until(EC.visibility_of_element_located((By.ID, "regForm")))
        self.type("email", VALID["email"])
        self.assertIn("already registered", self.err("email"))

    def test_tc23_register_another_student(self):
        """'Register another student' returns a blank form"""
        self.register()
        self.wait.until(EC.visibility_of_element_located((By.ID, "successPanel")))
        self.el("newRegistration").click()
        self.wait.until(EC.visibility_of_element_located((By.ID, "regForm")))
        self.assertEqual(self.el("firstName").get_attribute("value"), "")
        self.assertFalse(self.success_visible())

    def test_tc24_keyboard_tab_order(self):
        """Tab key moves focus from first name to last name to email"""
        self.el("firstName").click()
        self.el("firstName").send_keys(Keys.TAB)
        self.assertEqual(self.d.switch_to.active_element.get_attribute("id"), "lastName")
        self.d.switch_to.active_element.send_keys(Keys.TAB)
        self.assertEqual(self.d.switch_to.active_element.get_attribute("id"), "email")

    def test_tc25_responsive_mobile_layout(self):
        """Layout has no horizontal scroll at phone width (375px)"""
        try:
            self.d.set_window_size(375, 800)
            time.sleep(0.4)
            overflow = self.d.execute_script("return document.documentElement.scrollWidth - document.documentElement.clientWidth")
            self.assertLessEqual(overflow, 1, f"Page overflows by {overflow}px on mobile")
        finally:
            self.d.set_window_size(1366, 900)


if __name__ == "__main__":
    unittest.main(verbosity=2)
