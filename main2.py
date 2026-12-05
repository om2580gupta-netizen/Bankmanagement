import json
import random
import string
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, List, Optional

import streamlit as st
import streamlit.components.v1 as components

DATA_FILE = Path("data.json")
MAX_TRANSACTION_LIMIT = 100_000_000_000  # ₹10,000 Crore (supports millions & billions)


class Bank:
    """JSON-backed bank management engine with PIN verification and private user logs."""

    def __init__(self, file_path: Path = DATA_FILE) -> None:
        self.file_path = file_path
        self.data: List[Dict[str, Any]] = self._load_data()

    def reload(self) -> None:
        self.data = self._load_data()

    def _load_data(self) -> List[Dict[str, Any]]:
        if not self.file_path.exists():
            self.file_path.write_text("[]", encoding="utf-8")
            return []
        try:
            content = self.file_path.read_text(encoding="utf-8").strip()
            if not content:
                return []
            loaded = json.loads(content)
            return loaded if isinstance(loaded, list) else []
        except (json.JSONDecodeError, OSError):
            return []

    def _save_data(self) -> None:
        self.file_path.write_text(json.dumps(self.data, indent=4), encoding="utf-8")

    @staticmethod
    def _generate_account_number() -> str:
        digits = random.choices(string.digits, k=3)
        alpha = random.choices(string.ascii_letters, k=2)
        special = random.choices("~!@#$%^&*", k=1)
        chars = digits + alpha + special
        random.shuffle(chars)
        return "".join(chars)

    @staticmethod
    def _normalize_pin(pin: Any) -> str:
        return str(pin).strip()

    @staticmethod
    def _now_str() -> str:
        return datetime.now().strftime("%d %b %Y, %I:%M %p")

    @staticmethod
    def _is_valid_email(email: str) -> bool:
        parts = email.strip().split("@")
        return (
            len(parts) == 2
            and bool(parts[0])
            and "." in parts[1]
            and not parts[1].startswith(".")
            and not parts[1].endswith(".")
        )

    @staticmethod
    def _is_valid_phone(phone: str) -> bool:
        digits_only = "".join(ch for ch in phone.strip() if ch.isdigit())
        return 7 <= len(digits_only) <= 15

    def get_user_by_account(self, account_no: str) -> Optional[Dict[str, Any]]:
        clean_acc = account_no.strip()
        for record in self.data:
            if str(record.get("account no", "")).strip() == clean_acc:
                record.setdefault("transactions", [])
                return record
        return None

    def authenticate(self, account_no: str, pin: str) -> Optional[Dict[str, Any]]:
        user = self.get_user_by_account(account_no)
        if user and self._normalize_pin(user.get("pin", "")) == self._normalize_pin(pin):
            return user
        return None

    def create_account(
        self,
        name: str,
        age: int,
        phone: str,
        email: str,
        pin: str,
    ) -> tuple[bool, str, Optional[Dict[str, Any]]]:
        clean_name = name.strip()
        clean_phone = phone.strip()
        clean_email = email.strip()
        clean_pin = self._normalize_pin(pin)

        if not clean_name:
            return False, "Full name is required.", None
        if age < 18:
            return False, "Applicant must be at least 18 years old.", None
        if not self._is_valid_phone(clean_phone):
            return False, "Please enter a valid contact number (7 to 15 digits).", None
        if not self._is_valid_email(clean_email):
            return False, "Please enter a valid email address.", None
        if not (clean_pin.isdigit() and len(clean_pin) == 4):
            return False, "Security PIN must be a 4-digit number.", None

        existing_accounts = {str(r.get("account no", "")) for r in self.data}
        acc_no = self._generate_account_number()
        while acc_no in existing_accounts:
            acc_no = self._generate_account_number()

        new_user: Dict[str, Any] = {
            "name": clean_name,
            "age": int(age),
            "phone": clean_phone,
            "email": clean_email,
            "pin": clean_pin,
            "account no": acc_no,
            "balance": 0,
            "transactions": [
                {
                    "time": self._now_str(),
                    "type": "Account Opened",
                    "amount": 0,
                    "balance_after": 0,
                }
            ],
        }
        self.data.append(new_user)
        self._save_data()
        return True, "Anivexx account opened successfully.", new_user

    def deposit_money(self, account_no: str, pin: str, amount: int) -> tuple[bool, str]:
        user = self.authenticate(account_no, pin)
        if not user:
            return False, "Invalid Account Number or 4-digit PIN."
        if amount <= 0:
            return False, "Deposit amount must be greater than ₹0."
        if amount > MAX_TRANSACTION_LIMIT:
            return False, f"Maximum single deposit limit is ₹{MAX_TRANSACTION_LIMIT:,}."

        new_bal = int(user.get("balance", 0)) + int(amount)
        user["balance"] = new_bal
        user.setdefault("transactions", []).insert(
            0,
            {
                "time": self._now_str(),
                "type": "Deposit",
                "amount": int(amount),
                "balance_after": new_bal,
            },
        )
        self._save_data()
        return True, f"₹{amount:,} credited to {user['account no']}! Current balance: ₹{new_bal:,}"

    def withdraw_money(self, account_no: str, pin: str, amount: int) -> tuple[bool, str]:
        user = self.authenticate(account_no, pin)
        if not user:
            return False, "Invalid Account Number or 4-digit PIN."
        if amount <= 0:
            return False, "Withdrawal amount must be greater than ₹0."

        current_bal = int(user.get("balance", 0))
        if current_bal < amount:
            return False, f"Insufficient balance in {user['account no']}. Available: ₹{current_bal:,}"

        new_bal = current_bal - int(amount)
        user["balance"] = new_bal
        user.setdefault("transactions", []).insert(
            0,
            {
                "time": self._now_str(),
                "type": "Withdrawal",
                "amount": int(amount),
                "balance_after": new_bal,
            },
        )
        self._save_data()
        return True, f"₹{amount:,} debited from {user['account no']}! Remaining balance: ₹{new_bal:,}"

    def update_details(
        self,
        account_no: str,
        pin: str,
        name: str = "",
        age_input: str = "",
        email: str = "",
        phone: str = "",
        new_pin: str = "",
    ) -> tuple[bool, str]:
        user = self.authenticate(account_no, pin)
        if not user:
            return False, "Current PIN verification failed. No changes saved."

        if name.strip():
            user["name"] = name.strip()

        if age_input.strip():
            try:
                parsed_age = int(age_input.strip())
            except ValueError:
                return False, "Age must be a valid number."
            if parsed_age < 18:
                return False, "Age must be at least 18."
            user["age"] = parsed_age

        if email.strip():
            if not self._is_valid_email(email):
                return False, "Please enter a valid email address."
            user["email"] = email.strip()

        if phone.strip():
            if not self._is_valid_phone(phone):
                return False, "Please enter a valid phone number."
            user["phone"] = phone.strip()

        if new_pin.strip():
            clean_new_pin = self._normalize_pin(new_pin)
            if not (clean_new_pin.isdigit() and len(clean_new_pin) == 4):
                return False, "New PIN must be a 4-digit number."
            user["pin"] = clean_new_pin

        user.setdefault("transactions", []).insert(
            0,
            {
                "time": self._now_str(),
                "type": "Profile Updated",
                "amount": 0,
                "balance_after": int(user.get("balance", 0)),
            },
        )
        self._save_data()
        return True, "Account profile updated successfully."

    def delete_user(self, account_no: str, pin: str) -> tuple[bool, str]:
        user = self.authenticate(account_no, pin)
        if not user:
            return False, "PIN verification failed. Account remains active."

        self.data.remove(user)
        self._save_data()
        return True, "Account permanently closed."


# ---------------------------------------------------------------------------
# Page Setup & Minimal Ambient Background + Glassmorphism Animations
# ---------------------------------------------------------------------------
st.set_page_config(
    page_title="Anivexx Private Bank",
    page_icon="💠",
    layout="centered",
    initial_sidebar_state="collapsed",
)

st.markdown(
    """
    <style>
        @import url('https://fonts.googleapis.com/css2?family=Plus+Jakarta+Sans:wght@400;500;600;700;800&display=swap');

        #MainMenu, header, footer, [data-testid="stSidebar"], [data-testid="collapsedControl"] {
            display: none !important;
        }

        html, body, [class*="css"] {
            font-family: 'Plus Jakarta Sans', sans-serif;
        }

        .block-container {
            max-width: 860px !important;
            padding-top: 2rem !important;
            padding-bottom: 3.2rem !important;
            position: relative;
            z-index: 2;
        }

        .stApp {
            background:
                radial-gradient(circle at 14% 12%, rgba(56, 189, 248, 0.22), transparent 40%),
                radial-gradient(circle at 86% 16%, rgba(16, 185, 129, 0.18), transparent 42%),
                radial-gradient(circle at 50% 92%, rgba(99, 102, 241, 0.20), transparent 48%),
                linear-gradient(150deg, #030712 0%, #081226 50%, #040916 100%);
            color: #f8fafc;
            overflow-x: hidden;
        }

        .bg-grid {
            position: fixed;
            inset: 0;
            background-image:
                linear-gradient(rgba(148, 163, 184, 0.045) 1px, transparent 1px),
                linear-gradient(90deg, rgba(148, 163, 184, 0.045) 1px, transparent 1px);
            background-size: 48px 48px;
            mask-image: radial-gradient(ellipse at center, rgba(0, 0, 0, 0.85) 35%, transparent 82%);
            -webkit-mask-image: radial-gradient(ellipse at center, rgba(0, 0, 0, 0.85) 35%, transparent 82%);
            pointer-events: none;
            z-index: 0;
            animation: gridMove 26s linear infinite;
        }

        @keyframes gridMove {
            0% { transform: translate3d(0, 0, 0); }
            100% { transform: translate3d(48px, 48px, 0); }
        }

        .orb-one {
            position: fixed;
            top: -90px;
            left: -80px;
            width: 360px;
            height: 360px;
            border-radius: 50%;
            background: radial-gradient(circle, rgba(56, 189, 248, 0.26), transparent 70%);
            filter: blur(32px);
            pointer-events: none;
            z-index: 0;
            animation: auroraDriftA 14s ease-in-out infinite alternate;
        }

        .orb-two {
            position: fixed;
            bottom: -100px;
            right: -70px;
            width: 400px;
            height: 400px;
            border-radius: 50%;
            background: radial-gradient(circle, rgba(16, 185, 129, 0.22), transparent 70%);
            filter: blur(34px);
            pointer-events: none;
            z-index: 0;
            animation: auroraDriftB 16s ease-in-out infinite alternate;
        }

        .particle {
            position: fixed;
            border-radius: 50%;
            background: radial-gradient(circle, rgba(186, 230, 253, 0.65), transparent 70%);
            pointer-events: none;
            z-index: 0;
            animation: particleFloat 11s ease-in-out infinite;
        }

        .p1 { width: 6px; height: 6px; top: 22%; left: 16%; animation-delay: 0s; }
        .p2 { width: 8px; height: 8px; top: 68%; left: 12%; animation-delay: 2.5s; }
        .p3 { width: 5px; height: 5px; top: 30%; right: 18%; animation-delay: 4s; }
        .p4 { width: 7px; height: 7px; top: 74%; right: 15%; animation-delay: 1.5s; }

        @keyframes auroraDriftA {
            0% { transform: translate(0, 0) scale(1); }
            100% { transform: translate(65px, 50px) scale(1.15); }
        }

        @keyframes auroraDriftB {
            0% { transform: translate(0, 0) scale(1); }
            100% { transform: translate(-65px, -50px) scale(1.12); }
        }

        @keyframes particleFloat {
            0%, 100% { transform: translateY(0px) scale(1); opacity: 0.35; }
            50% { transform: translateY(-28px) scale(1.35); opacity: 0.9; }
        }

        @keyframes viewEnter {
            0% {
                opacity: 0;
                transform: translateY(20px) scale(0.985);
            }
            100% {
                opacity: 1;
                transform: translateY(0) scale(1);
            }
        }

        @keyframes lightSweep {
            0% { transform: translateX(-140%) skewX(-22deg); }
            55%, 100% { transform: translateX(260%) skewX(-22deg); }
        }

        @keyframes cardFloat {
            0%, 100% { transform: translateY(0px); }
            50% { transform: translateY(-4px); }
        }

        .brand-card {
            position: relative;
            overflow: hidden;
            text-align: center;
            background: linear-gradient(
                135deg,
                rgba(255, 255, 255, 0.12) 0%,
                rgba(37, 99, 235, 0.18) 50%,
                rgba(16, 185, 129, 0.14) 100%
            );
            backdrop-filter: blur(26px) saturate(165%);
            -webkit-backdrop-filter: blur(26px) saturate(165%);
            border: 1px solid rgba(255, 255, 255, 0.2);
            border-radius: 26px;
            padding: 1.7rem 1.5rem;
            margin-bottom: 1.35rem;
            box-shadow: 0 24px 50px rgba(0, 0, 0, 0.44);
            animation: viewEnter 0.55s cubic-bezier(0.22, 1, 0.36, 1) both;
        }

        .brand-card::after {
            content: "";
            position: absolute;
            top: 0;
            left: 0;
            width: 42%;
            height: 100%;
            background: linear-gradient(90deg, transparent, rgba(255, 255, 255, 0.16), transparent);
            animation: lightSweep 5.5s ease-in-out infinite;
            pointer-events: none;
        }

        .brand-title {
            font-size: 2.2rem;
            font-weight: 800;
            letter-spacing: -0.03em;
            margin: 0;
            background: linear-gradient(90deg, #ffffff 0%, #7dd3fc 50%, #6ee7b7 100%);
            -webkit-background-clip: text;
            -webkit-text-fill-color: transparent;
        }

        .brand-tagline {
            color: #cbd5e1;
            font-size: 0.94rem;
            margin: 0.3rem 0 0 0;
        }

        .glass-stage {
            position: relative;
            overflow: hidden;
            background: linear-gradient(155deg, rgba(255, 255, 255, 0.095), rgba(15, 23, 42, 0.58));
            backdrop-filter: blur(26px) saturate(165%);
            -webkit-backdrop-filter: blur(26px) saturate(165%);
            border: 1px solid rgba(255, 255, 255, 0.17);
            border-radius: 24px;
            padding: 1.8rem 1.9rem;
            margin-top: 0.65rem;
            box-shadow: 0 24px 55px rgba(0, 0, 0, 0.44);
            animation: viewEnter 0.45s cubic-bezier(0.22, 1, 0.36, 1) both;
            transition: border-color 0.3s ease, box-shadow 0.3s ease;
        }

        .glass-stage:hover {
            border-color: rgba(125, 211, 252, 0.32);
            box-shadow: 0 28px 60px rgba(14, 165, 233, 0.14);
        }

        .stage-heading {
            font-size: 1.36rem;
            font-weight: 700;
            color: #ffffff;
            margin: 0 0 0.25rem 0;
        }

        .stage-sub {
            color: #94a3b8;
            font-size: 0.9rem;
            margin: 0 0 1.2rem 0;
        }

        .virtual-card {
            position: relative;
            overflow: hidden;
            background: linear-gradient(
                135deg,
                rgba(37, 99, 235, 0.38) 0%,
                rgba(14, 165, 233, 0.25) 48%,
                rgba(16, 185, 129, 0.30) 100%
            );
            backdrop-filter: blur(24px) saturate(175%);
            -webkit-backdrop-filter: blur(24px) saturate(175%);
            border: 1px solid rgba(255, 255, 255, 0.26);
            border-radius: 24px;
            padding: 1.6rem 1.8rem;
            margin-bottom: 1.15rem;
            box-shadow: 0 22px 48px rgba(0, 0, 0, 0.44);
            animation: viewEnter 0.48s cubic-bezier(0.22, 1, 0.36, 1) both, cardFloat 6s ease-in-out 0.6s infinite;
        }

        .virtual-card::after {
            content: "";
            position: absolute;
            top: 0;
            left: 0;
            width: 38%;
            height: 100%;
            background: linear-gradient(90deg, transparent, rgba(255, 255, 255, 0.18), transparent);
            animation: lightSweep 7s ease-in-out infinite;
            pointer-events: none;
        }

        .vc-top {
            display: flex;
            justify-content: space-between;
            align-items: center;
            margin-bottom: 1.1rem;
        }

        .vc-chip {
            font-size: 0.76rem;
            font-weight: 700;
            letter-spacing: 0.08em;
            text-transform: uppercase;
            color: #a7f3d0;
            background: rgba(16, 185, 129, 0.18);
            border: 1px solid rgba(110, 231, 183, 0.38);
            padding: 0.25rem 0.7rem;
            border-radius: 999px;
        }

        .vc-balance-label {
            font-size: 0.8rem;
            text-transform: uppercase;
            letter-spacing: 0.08em;
            color: #cbd5e1;
            margin: 0;
        }

        .vc-balance {
            font-size: 2.25rem;
            font-weight: 800;
            letter-spacing: -0.02em;
            color: #ffffff;
            margin: 0.15rem 0 1rem 0;
            word-break: break-word;
        }

        .vc-footer {
            display: flex;
            justify-content: space-between;
            align-items: center;
            flex-wrap: wrap;
            gap: 0.75rem;
            padding-top: 0.8rem;
            border-top: 1px solid rgba(255, 255, 255, 0.16);
            font-size: 0.92rem;
            color: #e2e8f0;
        }

        .vc-acc {
            font-family: ui-monospace, SFMono-Regular, Menlo, monospace;
            font-weight: 700;
            color: #7dd3fc;
            letter-spacing: 0.06em;
        }

        .nav-shell {
            background: rgba(255, 255, 255, 0.06);
            backdrop-filter: blur(22px) saturate(155%);
            -webkit-backdrop-filter: blur(22px) saturate(155%);
            border: 1px solid rgba(255, 255, 255, 0.14);
            border-radius: 18px;
            padding: 0.45rem;
            margin: 0.75rem 0 1rem 0;
            box-shadow: 0 12px 30px rgba(0, 0, 0, 0.28);
            animation: viewEnter 0.5s cubic-bezier(0.22, 1, 0.36, 1) both;
        }

        div[data-testid="stHorizontalBlock"] .stButton > button {
            background: rgba(255, 255, 255, 0.05) !important;
            color: #cbd5e1 !important;
            border: 1px solid rgba(255, 255, 255, 0.1) !important;
            border-radius: 13px !important;
            font-weight: 600 !important;
            font-size: 0.86rem !important;
            padding: 0.58rem 0.5rem !important;
            box-shadow: none !important;
            transition: all 0.25s cubic-bezier(0.22, 1, 0.36, 1) !important;
        }

        div[data-testid="stHorizontalBlock"] .stButton > button:hover {
            background: rgba(56, 189, 248, 0.18) !important;
            color: #ffffff !important;
            border-color: rgba(125, 211, 252, 0.45) !important;
            transform: translateY(-2px);
        }

        div[data-testid="stHorizontalBlock"] .stButton > button[kind="primary"] {
            background: linear-gradient(135deg, #2563eb 0%, #0ea5e9 55%, #10b981 100%) !important;
            color: #ffffff !important;
            border: 1px solid rgba(255, 255, 255, 0.28) !important;
            box-shadow: 0 8px 22px rgba(14, 165, 233, 0.34) !important;
        }

        .stTextInput input, .stNumberInput input {
            background: rgba(10, 17, 32, 0.6) !important;
            border: 1px solid rgba(255, 255, 255, 0.15) !important;
            border-radius: 13px !important;
            color: #ffffff !important;
            padding: 0.62rem 0.85rem !important;
            transition: all 0.22s ease !important;
        }

        .stTextInput input:focus, .stNumberInput input:focus {
            border-color: #38bdf8 !important;
            box-shadow: 0 0 0 3px rgba(56, 189, 248, 0.24) !important;
            background: rgba(10, 17, 32, 0.88) !important;
            transform: translateY(-1px);
        }

        .stFormSubmitButton > button, .stButton > button[kind="primary"] {
            background: linear-gradient(135deg, #2563eb 0%, #0ea5e9 50%, #10b981 100%) !important;
            background-size: 200% 200% !important;
            color: #ffffff !important;
            font-weight: 700 !important;
            border: 1px solid rgba(255, 255, 255, 0.25) !important;
            border-radius: 14px !important;
            padding: 0.7rem 1.3rem !important;
            box-shadow: 0 12px 26px rgba(14, 165, 233, 0.28) !important;
            transition: all 0.3s cubic-bezier(0.22, 1, 0.36, 1) !important;
        }

        .stFormSubmitButton > button:hover, .stButton > button[kind="primary"]:hover {
            background-position: 100% 0% !important;
            transform: translateY(-2px) scale(1.008);
            box-shadow: 0 16px 34px rgba(16, 185, 129, 0.38) !important;
        }

        .created-hero {
            text-align: center;
            background: linear-gradient(
                145deg,
                rgba(16, 185, 129, 0.16) 0%,
                rgba(56, 189, 248, 0.14) 52%,
                rgba(15, 23, 42, 0.68) 100%
            );
            border: 1px solid rgba(110, 231, 183, 0.42);
            border-radius: 22px;
            padding: 1.5rem 1.4rem;
            margin-bottom: 1.1rem;
            animation: viewEnter 0.45s cubic-bezier(0.22, 1, 0.36, 1) both, cardFloat 5.5s ease-in-out 0.5s infinite;
        }

        .created-name {
            font-size: 1.35rem;
            font-weight: 800;
            color: #ffffff;
            margin: 0.2rem 0 0.3rem 0;
        }

        .created-hint {
            color: #cbd5e1;
            font-size: 0.9rem;
            margin: 0;
        }

        .tx-item {
            display: flex;
            justify-content: space-between;
            align-items: center;
            background: rgba(255, 255, 255, 0.05);
            border: 1px solid rgba(255, 255, 255, 0.1);
            border-radius: 15px;
            padding: 0.85rem 1.1rem;
            margin-bottom: 0.6rem;
            animation: viewEnter 0.4s cubic-bezier(0.22, 1, 0.36, 1) both;
            transition: transform 0.22s ease, border-color 0.22s ease, background 0.22s ease;
        }

        .tx-item:hover {
            transform: translateX(6px);
            background: rgba(255, 255, 255, 0.08);
            border-color: rgba(125, 211, 252, 0.38);
        }

        .tx-title {
            font-weight: 700;
            color: #f8fafc;
            font-size: 0.95rem;
        }

        .tx-time {
            font-size: 0.78rem;
            color: #94a3b8;
        }

        .tx-plus {
            font-weight: 800;
            color: #34d399;
            font-size: 1rem;
        }

        .tx-minus {
            font-weight: 800;
            color: #fb7185;
            font-size: 1rem;
        }

        .tx-neutral {
            font-weight: 700;
            color: #7dd3fc;
            font-size: 0.92rem;
        }
    </style>
    <div class="bg-grid"></div>
    <div class="orb-one"></div>
    <div class="orb-two"></div>
    <div class="particle p1"></div>
    <div class="particle p2"></div>
    <div class="particle p3"></div>
    <div class="particle p4"></div>
    """,
    unsafe_allow_html=True,
)


def render_copy_account_box(account_no: str) -> None:
    """Renders a sleek glass box with one-click clipboard copy button."""
    safe_acc = account_no.replace("\\", "\\\\").replace("'", "\\'")
    components.html(
        f"""
        <div style="
            display: flex;
            align-items: center;
            justify-content: space-between;
            gap: 12px;
            background: rgba(10, 18, 36, 0.78);
            border: 1px solid rgba(110, 231, 183, 0.45);
            border-radius: 16px;
            padding: 14px 18px;
            font-family: 'Plus Jakarta Sans', sans-serif;
            color: #f8fafc;
            box-shadow: 0 10px 28px rgba(0, 0, 0, 0.32);
        ">
            <div>
                <div style="font-size: 11px; text-transform: uppercase; letter-spacing: 0.08em; color: #94a3b8;">
                    Anivexx Account ID
                </div>
                <div style="font-family: ui-monospace, SFMono-Regular, Menlo, monospace; font-size: 22px; font-weight: 800; color: #6ee7b7; letter-spacing: 0.08em; margin-top: 2px;">
                    {account_no}
                </div>
            </div>
            <button id="copyBtn" onclick="
                navigator.clipboard.writeText('{safe_acc}');
                const btn = document.getElementById('copyBtn');
                btn.innerText = '✓ Copied!';
                btn.style.background = 'linear-gradient(135deg, #10b981, #059669)';
                btn.style.transform = 'scale(1.05)';
                setTimeout(() => {{
                    btn.innerText = '📋 Copy ID';
                    btn.style.background = 'linear-gradient(135deg, #2563eb, #0ea5e9)';
                    btn.style.transform = 'scale(1)';
                }}, 2200);
            " style="
                background: linear-gradient(135deg, #2563eb, #0ea5e9);
                color: #ffffff;
                border: 1px solid rgba(255,255,255,0.25);
                border-radius: 12px;
                padding: 10px 18px;
                font-weight: 700;
                font-size: 14px;
                cursor: pointer;
                transition: all 0.22s ease;
            ">
                📋 Copy ID
            </button>
        </div>
        """,
        height=88,
    )


# ---------------------------------------------------------------------------
# Session State Initialization & Fresh Data Sync
# ---------------------------------------------------------------------------
if "bank" not in st.session_state:
    st.session_state.bank = Bank(DATA_FILE)

bank: Bank = st.session_state.bank
bank.reload()

if "screen" not in st.session_state:
    st.session_state.screen = "welcome"

if "logged_in_account" not in st.session_state:
    st.session_state.logged_in_account = None

if "newly_created_user" not in st.session_state:
    st.session_state.newly_created_user = None

if "prefill_account" not in st.session_state:
    st.session_state.prefill_account = ""

if "dash_tab" not in st.session_state:
    st.session_state.dash_tab = "Deposit"

if "flash_message" not in st.session_state:
    st.session_state.flash_message = None

if "error_message" not in st.session_state:
    st.session_state.error_message = None

if st.session_state.logged_in_account:
    active_user = bank.get_user_by_account(st.session_state.logged_in_account)
    if active_user:
        st.session_state.screen = "dashboard"
    else:
        st.session_state.logged_in_account = None
        st.session_state.screen = "welcome"

# Brand Header
st.markdown(
    """
    <div class="brand-card">
        <p class="brand-title">Anivexx Private Bank</p>
        <p class="brand-tagline">Next-generation digital wealth management, high-limit settlements & PIN-guarded vaults</p>
    </div>
    """,
    unsafe_allow_html=True,
)


# ===========================================================================
# VIEW 1: WELCOME GATEWAY
# ===========================================================================
if st.session_state.screen == "welcome":
    st.markdown(
        '<div class="glass-stage" style="text-align:center;">'
        '<p class="stage-heading">Welcome to Anivexx Banking Portal</p>'
        '<p class="stage-sub">Sign in with your Account Number and 4-digit PIN, or open a new account.</p>',
        unsafe_allow_html=True,
    )
    b1, b2 = st.columns(2)
    if b1.button("🔐 Sign In", type="primary", use_container_width=True):
        st.session_state.screen = "signin"
        st.rerun()
    if b2.button("✨ Create Account", use_container_width=True):
        st.session_state.screen = "create"
        st.rerun()
    st.markdown("</div>", unsafe_allow_html=True)


# ===========================================================================
# VIEW 2: CREATE ACCOUNT INTERFACE
# ===========================================================================
elif st.session_state.screen == "create":
    st.markdown(
        '<div class="glass-stage">'
        '<p class="stage-heading">✨ Create Anivexx Account</p>'
        '<p class="stage-sub">Minimum age 18. A unique account ID and 4-digit PIN security are required.</p>',
        unsafe_allow_html=True,
    )
    with st.form("create_account_form"):
        c1, c2 = st.columns(2)
        name = c1.text_input("Full Name", placeholder="Enter your full name")
        age = c2.number_input("Age", min_value=1, max_value=120, value=18, step=1)

        c3, c4 = st.columns(2)
        phone = c3.text_input("Contact Number", placeholder="10-digit mobile number")
        email = c4.text_input("Email Address", placeholder="you@domain.com")

        pin = st.text_input("Set 4-Digit Security PIN", type="password", max_chars=4, placeholder="4 digits")
        submitted = st.form_submit_button("Open Account", use_container_width=True)

    if submitted:
        ok, msg, created = bank.create_account(name, int(age), phone, email, pin)
        if ok and created:
            st.session_state.newly_created_user = created
            st.session_state.prefill_account = created["account no"]
            st.session_state.screen = "created_success"
            st.rerun()
        else:
            st.error(msg)

    st.write("")
    if st.button("← Back to Portal", use_container_width=True):
        st.session_state.screen = "welcome"
        st.rerun()
    st.markdown("</div>", unsafe_allow_html=True)


# ===========================================================================
# VIEW 3: ACCOUNT CREATED SUCCESS + COPY ID + SIGN IN
# ===========================================================================
elif st.session_state.screen == "created_success":
    created = st.session_state.newly_created_user or {}
    acc_no = str(created.get("account no", ""))

    st.markdown(
        f"""
        <div class="glass-stage">
            <div class="created-hero">
                <div style="font-size: 2.1rem;">💠</div>
                <p class="created-name">Welcome to Anivexx — {created.get("name", "")}</p>
                <p class="created-hint">Copy your Account Number below and sign in with your 4-digit PIN.</p>
            </div>
        """,
        unsafe_allow_html=True,
    )

    render_copy_account_box(acc_no)
    st.balloons()

    st.write("")
    s1, s2 = st.columns([2, 1])
    if s1.button("🔐 Proceed to Sign In →", type="primary", use_container_width=True):
        st.session_state.prefill_account = acc_no
        st.session_state.screen = "signin"
        st.rerun()
    if s2.button("New Account", use_container_width=True):
        st.session_state.screen = "create"
        st.rerun()

    st.markdown("</div>", unsafe_allow_html=True)


# ===========================================================================
# VIEW 4: SIGN IN INTERFACE
# ===========================================================================
elif st.session_state.screen == "signin":
    st.markdown(
        '<div class="glass-stage">'
        '<p class="stage-heading">🔐 Anivexx Client Sign In</p>'
        '<p class="stage-sub">Enter your Account Number and 4-digit PIN to access your account.</p>',
        unsafe_allow_html=True,
    )
    with st.form("signin_form"):
        acc_input = st.text_input(
            "Account Number",
            value=st.session_state.prefill_account,
            placeholder="Enter account number",
        )
        pin_input = st.text_input("4-Digit PIN", type="password", max_chars=4, placeholder="••••")
        login_btn = st.form_submit_button("Sign In", use_container_width=True)

    if login_btn:
        user = bank.authenticate(acc_input, pin_input)
        if not user:
            st.error("Invalid Account Number or PIN.")
        else:
            st.session_state.logged_in_account = user["account no"]
            st.session_state.prefill_account = ""
            st.session_state.dash_tab = "Deposit"
            st.session_state.flash_message = None
            st.session_state.error_message = None
            st.session_state.screen = "dashboard"
            st.rerun()

    st.write("")
    if st.button("Need an account? Create Account →", use_container_width=True):
        st.session_state.screen = "create"
        st.rerun()
    st.markdown("</div>", unsafe_allow_html=True)


# ===========================================================================
# VIEW 5: PERSONAL BANKING DASHBOARD
# ===========================================================================
elif st.session_state.screen == "dashboard":
    user = bank.get_user_by_account(st.session_state.logged_in_account or "")
    if not user:
        st.session_state.logged_in_account = None
        st.session_state.screen = "welcome"
        st.rerun()

    st.markdown(
        f"""
        <div class="virtual-card">
            <div class="vc-top">
                <span class="vc-chip">● Active Anivexx Vault</span>
                <span style="color:#e2e8f0;font-weight:700;">ANIVEXX BANK</span>
            </div>
            <p class="vc-balance-label">Available Balance</p>
            <p class="vc-balance">₹{int(user.get("balance", 0)):,}</p>
            <div class="vc-footer">
                <span>Account Holder: <strong>{user.get("name")}</strong></span>
                <span>Account ID: <span class="vc-acc">{user.get("account no")}</span></span>
            </div>
        </div>
        """,
        unsafe_allow_html=True,
    )

    if st.session_state.flash_message:
        st.success(st.session_state.flash_message)
        st.session_state.flash_message = None

    if st.session_state.error_message:
        st.error(st.session_state.error_message)
        st.session_state.error_message = None

    DASH_TABS = [
        ("Deposit", "💳 Deposit"),
        ("Withdraw", "💸 Withdraw"),
        ("History", "📜 My History"),
        ("Profile", "🪪 Profile"),
        ("Update", "⚙️ Update"),
        ("Close", "🗑️ Close"),
        ("Logout", "🚪 Sign Out"),
    ]

    st.markdown('<div class="nav-shell">', unsafe_allow_html=True)
    cols = st.columns(len(DASH_TABS))
    for i, (key, label) in enumerate(DASH_TABS):
        btn_type = "primary" if st.session_state.dash_tab == key else "secondary"
        if cols[i].button(label, key=f"dtab_{key}", type=btn_type, use_container_width=True):
            if key == "Logout":
                st.session_state.logged_in_account = None
                st.session_state.flash_message = None
                st.session_state.error_message = None
                st.session_state.screen = "welcome"
                st.rerun()
            else:
                st.session_state.dash_tab = key
                st.rerun()
    st.markdown("</div>", unsafe_allow_html=True)

    tab = st.session_state.dash_tab

    # --- 1. Deposit ---
    if tab == "Deposit":
        st.markdown(
            '<div class="glass-stage">'
            '<p class="stage-heading">💳 Deposit Money</p>'
            f'<p class="stage-sub">Enter Account Number, any amount up to ₹{MAX_TRANSACTION_LIMIT:,}, and verify with 4-digit PIN.</p>',
            unsafe_allow_html=True,
        )
        with st.form("dash_deposit_form", clear_on_submit=False):
            target_acc = st.text_input("Account Number", value=str(user.get("account no", "")))
            d1, d2 = st.columns([2, 1])
            amount = d1.number_input(
                "Deposit Amount (₹)",
                min_value=1,
                max_value=MAX_TRANSACTION_LIMIT,
                value=1000,
                step=1000,
            )
            pin_auth = d2.text_input("4-Digit PIN", type="password", max_chars=4, placeholder="••••")
            submit_dep = st.form_submit_button("Authorize & Deposit", use_container_width=True)

        if submit_dep:
            ok, msg = bank.deposit_money(target_acc, pin_auth, int(amount))
            if ok:
                st.session_state.flash_message = msg
            else:
                st.session_state.error_message = msg
            st.rerun()
        st.markdown("</div>", unsafe_allow_html=True)

    # --- 2. Withdraw ---
    elif tab == "Withdraw":
        st.markdown(
            '<div class="glass-stage">'
            '<p class="stage-heading">💸 Withdraw Money</p>'
            f'<p class="stage-sub">Current session balance: <strong>₹{int(user.get("balance", 0)):,}</strong> · Enter Account Number & PIN.</p>',
            unsafe_allow_html=True,
        )
        with st.form("dash_withdraw_form", clear_on_submit=False):
            target_acc = st.text_input("Account Number", value=str(user.get("account no", "")))
            w1, w2 = st.columns([2, 1])
            amount = w1.number_input(
                "Withdrawal Amount (₹)",
                min_value=1,
                max_value=MAX_TRANSACTION_LIMIT,
                value=500,
                step=500,
            )
            pin_auth = w2.text_input("4-Digit PIN", type="password", max_chars=4, placeholder="••••")
            submit_wdr = st.form_submit_button("Authorize & Withdraw", use_container_width=True)

        if submit_wdr:
            ok, msg = bank.withdraw_money(target_acc, pin_auth, int(amount))
            if ok:
                st.session_state.flash_message = msg
            else:
                st.session_state.error_message = msg
            st.rerun()
        st.markdown("</div>", unsafe_allow_html=True)

    # --- 3. Personal Transaction History ONLY ---
    elif tab == "History":
        st.markdown(
            '<div class="glass-stage">'
            '<p class="stage-heading">📜 Personal Transaction History</p>'
            '<p class="stage-sub">Showing activity exclusively for your signed-in account.</p>',
            unsafe_allow_html=True,
        )
        tx_list = user.get("transactions", [])
        if not tx_list:
            st.info("No transactions recorded yet.")
        else:
            for tx in tx_list:
                tx_type = tx.get("type", "Activity")
                amt = int(tx.get("amount", 0))
                bal_after = int(tx.get("balance_after", 0))
                t_str = tx.get("time", "")

                if tx_type == "Deposit":
                    amt_html = f'<span class="tx-plus">+ ₹{amt:,}</span>'
                elif tx_type == "Withdrawal":
                    amt_html = f'<span class="tx-minus">- ₹{amt:,}</span>'
                else:
                    amt_html = '<span class="tx-neutral">Account Event</span>'

                st.markdown(
                    f"""
                    <div class="tx-item">
                        <div>
                            <div class="tx-title">{tx_type}</div>
                            <div class="tx-time">{t_str} · Balance After: ₹{bal_after:,}</div>
                        </div>
                        <div>{amt_html}</div>
                    </div>
                    """,
                    unsafe_allow_html=True,
                )
        st.markdown("</div>", unsafe_allow_html=True)

    # --- 4. Profile & Copy Account ID ---
    elif tab == "Profile":
        st.markdown(
            '<div class="glass-stage">'
            '<p class="stage-heading">🪪 Account Information</p>'
            '<p class="stage-sub">Copy your account number or inspect your registered profile.</p>',
            unsafe_allow_html=True,
        )
        render_copy_account_box(str(user.get("account no", "")))
        st.write("")
        st.table(
            [
                {
                    "Name": user.get("name"),
                    "Age": user.get("age"),
                    "Phone": user.get("phone"),
                    "Email": user.get("email"),
                    "Account No": user.get("account no"),
                    "Balance": f"₹{int(user.get('balance', 0)):,}",
                }
            ]
        )
        st.markdown("</div>", unsafe_allow_html=True)

    # --- 5. Update Profile ---
    elif tab == "Update":
        st.markdown(
            '<div class="glass-stage">'
            '<p class="stage-heading">⚙️ Update Account Details</p>'
            '<p class="stage-sub">Leave any field blank to keep unchanged. Current PIN is required to save.</p>',
            unsafe_allow_html=True,
        )
        with st.form("dash_update_form", clear_on_submit=True):
            u1, u2 = st.columns(2)
            new_name = u1.text_input("New Name", placeholder="Optional")
            new_age = u2.text_input("New Age", placeholder="Optional")

            u3, u4 = st.columns(2)
            new_email = u3.text_input("New Email", placeholder="Optional")
            new_phone = u4.text_input("New Phone", placeholder="Optional")

            p1, p2 = st.columns(2)
            new_pin = p1.text_input("New 4-Digit PIN", type="password", max_chars=4, placeholder="Optional")
            current_pin = p2.text_input("Current 4-Digit PIN (Required)", type="password", max_chars=4, placeholder="••••")

            save_btn = st.form_submit_button("Verify & Save Changes", use_container_width=True)

        if save_btn:
            ok, msg = bank.update_details(
                account_no=user["account no"],
                pin=current_pin,
                name=new_name,
                age_input=new_age,
                email=new_email,
                phone=new_phone,
                new_pin=new_pin,
            )
            if ok:
                st.session_state.flash_message = msg
            else:
                st.session_state.error_message = msg
            st.rerun()
        st.markdown("</div>", unsafe_allow_html=True)

    # --- 6. Close Account ---
    elif tab == "Close":
        st.markdown(
            '<div class="glass-stage">'
            '<p class="stage-heading">🗑️ Close Account</p>'
            '<p class="stage-sub">Verify your 4-digit PIN and confirm to permanently close this account.</p>',
            unsafe_allow_html=True,
        )
        with st.form("dash_close_form", clear_on_submit=True):
            confirm_pin = st.text_input("Enter 4-Digit PIN", type="password", max_chars=4, placeholder="••••")
            confirm_chk = st.checkbox("I confirm permanent closure of this account.")
            del_btn = st.form_submit_button("Close Account", use_container_width=True)

        if del_btn:
            if not confirm_chk:
                st.warning("Please check the confirmation box first.")
            else:
                ok, msg = bank.delete_user(user["account no"], confirm_pin)
                if ok:
                    st.session_state.logged_in_account = None
                    st.session_state.flash_message = None
                    st.session_state.error_message = None
                    st.session_state.screen = "welcome"
                    st.rerun()
                else:
                    st.error(msg)
        st.markdown("</div>", unsafe_allow_html=True)