import json
import random
import string
from pathlib import Path

import streamlit as st

DATABASE = Path("data.json")


class Bank:
    def __init__(self):
        self.data = []
        if DATABASE.exists() and DATABASE.read_text().strip():
            self.data = json.loads(DATABASE.read_text())
        # Older records used "accountno"; use one key everywhere
        for user in self.data:
            if "accountno" in user:
                user["accountNo."] = user.pop("accountno")

    def save(self):
        DATABASE.write_text(json.dumps(self.data, indent=2))

    def generate_account(self):
        existing = {str(u["accountNo."]) for u in self.data}
        while True:
            chars = (random.choices(string.digits, k=5)
                     + random.choices(string.ascii_letters, k=4)
                     + random.choices("!@#$%^&*", k=3))
            random.shuffle(chars)
            number = "".join(chars)
            if number not in existing:
                return number

    def find(self, account, pin):
        for user in self.data:
            if str(user["accountNo."]) == account.strip() and str(user["pin"]) == pin:
                return user
        return None

    @staticmethod
    def validate(name, age, phone, email, pin):
        if not name.strip():
            return "Name is required."
        if age < 18:
            return "You must be at least 18 years old."
        if not (phone.isdecimal() and len(phone) == 10):
            return "Phone number must be 10 digits."
        if "@" not in email:
            return "Enter a valid email address."
        if not (pin.isdecimal() and len(pin) == 4):
            return "PIN must be exactly 4 digits."
        return None

    def create(self, name, age, phone, email, pin):
        error = self.validate(name, age, phone, email, pin)
        if error:
            return False, error
        number = self.generate_account()
        self.data.append({"name": name.strip(), "age": age, "phone": phone,
                          "email": email.strip(), "pin": pin,
                          "accountNo.": number, "balance": 0})
        self.save()
        return True, number

    def deposit(self, user, amount):
        if not 0 < amount <= 10000:
            return False, "Deposit must be between 1 and 10,000."
        user["balance"] += amount
        self.save()
        return True, f"Deposited ₹{amount}. New balance: ₹{user['balance']}"

    def withdraw(self, user, amount):
        if amount <= 0:
            return False, "Amount must be more than 0."
        if amount > user["balance"]:
            return False, "Insufficient balance."
        user["balance"] -= amount
        self.save()
        return True, f"Withdrew ₹{amount}. New balance: ₹{user['balance']}"

    def update(self, user, name, age, phone, email, pin):
        pin = pin or str(user["pin"])  # blank means keep the old PIN
        error = self.validate(name, age, phone, email, pin)
        if error:
            return False, error
        user.update(name=name.strip(), age=age, phone=phone,
                    email=email.strip(), pin=pin)
        self.save()
        return True, "Details updated."

    def delete(self, user):
        self.data.remove(user)
        self.save()


STYLE = """
<style>
.stApp {
  background:
    radial-gradient(circle 260px at 10% 22%, #7dd3fc 0 55%, transparent 100%),
    radial-gradient(circle 320px at 92% 70%, #c4b5fd 0 50%, transparent 100%),
    radial-gradient(circle 220px at 72% 6%, #99f6e4 0 50%, transparent 100%),
    linear-gradient(160deg, #e0f2fe, #f5f3ff 55%, #ecfeff);
  background-attachment: fixed; color: #0f2742;
}
header[data-testid="stHeader"] { background: transparent; }
.block-container { max-width: 820px; padding-top: 3.5rem; }
.glass, div[data-testid="stForm"], div[role="radiogroup"] {
  background: linear-gradient(140deg, rgba(255,255,255,.62), rgba(255,255,255,.28));
  backdrop-filter: blur(22px) saturate(180%); -webkit-backdrop-filter: blur(22px) saturate(180%);
  border: 1px solid rgba(255,255,255,.85);
  box-shadow: 0 14px 40px rgba(30,64,120,.16), inset 0 1px 1px #fff,
              inset 0 -8px 20px rgba(255,255,255,.25);
}
.glass { border-radius: 26px; padding: 1.2rem 1.6rem; text-align: center; }
.glass h1 { font-size: 1.6rem; padding: 0; color: #0f2742; }
.glass p { margin: .2rem 0 0; color: #47617d; }
.brand { text-align: center; font-size: 1.7rem; font-weight: 700; }
div[data-testid="stForm"] { border-radius: 28px; padding: 1.8rem; }

/* menu bar made of tiles */
div[data-testid="stElementContainer"]:has(div[role="radiogroup"]),
div[data-testid="stRadio"] { width: 100% !important; }
div[role="radiogroup"] {
  display: grid !important; grid-template-columns: repeat(6, 1fr);
  gap: 6px; padding: 8px; border-radius: 24px; width: 100%;
}
div[role="radiogroup"] label {
  margin: 0 !important; padding: 10px 4px !important; border-radius: 18px;
  justify-content: center; text-align: center; cursor: pointer; transition: all .2s;
}
div[role="radiogroup"] label > div:first-child:not(:has(p)) { display: none; }
div[role="radiogroup"] label p { font-size: .85rem; font-weight: 600; white-space: pre-line; }
div[role="radiogroup"] label:hover { background: rgba(255,255,255,.7); transform: translateY(-3px); }
div[role="radiogroup"] label:has(input:checked) {
  background: linear-gradient(135deg, #0ea5e9, #6366f1);
  box-shadow: 0 8px 20px rgba(79,70,229,.35), inset 0 1px 1px rgba(255,255,255,.6);
}
div[role="radiogroup"] label:has(input:checked) p { color: #fff !important; }
@media (max-width: 640px) { div[role="radiogroup"] { grid-template-columns: repeat(3, 1fr); } }

.stApp h1, .stApp label p, .stApp [data-testid="stMarkdownContainer"],
.stApp [data-testid="stMetricValue"] { color: #0f2742; }
div[data-testid="stTextInputRootElement"], div[data-testid="stNumberInputContainer"] {
  background: rgba(255,255,255,.65) !important;
  border: 1px solid rgba(80,120,170,.28) !important; border-radius: 14px;
}
div[data-testid="stTextInputRootElement"] *, div[data-testid="stNumberInputContainer"] * {
  background-color: transparent !important; color: #0f2742 !important;
}
div[data-testid="stElementContainer"]:has(div[data-testid="stFormSubmitButton"]),
div[data-testid="stFormSubmitButton"], div[data-testid="stFormSubmitButton"] button { width: 100% !important; }
div[data-testid="stFormSubmitButton"] button {
  border: 0; border-radius: 999px; background: linear-gradient(135deg, #0ea5e9, #6366f1);
}
div[data-testid="stFormSubmitButton"] button p { color: #fff !important; font-weight: 600; }
label[data-testid="stRadioOption"] > div > div:not([data-testid="stMarkdownContainer"]) { display: none !important; }
label[data-testid="stRadioOption"] > div, label[data-testid="stRadioOption"] p { width: 100%; justify-content: center; text-align: center; }
</style>
"""


def show(result):
    ok, message = result
    (st.success if ok else st.error)(message)


def login_fields():
    account = st.text_input("Account number")
    pin = st.text_input("PIN", type="password", max_chars=4)
    return account, pin


st.set_page_config(page_title="AquaBank", page_icon="💧", layout="centered")
st.markdown(STYLE, unsafe_allow_html=True)
bank = Bank()

PAGES = {
    "Create account": ("✨", "Open a new account in under a minute."),
    "Deposit": ("💰", "Add up to ₹10,000 per transaction."),
    "Withdraw": ("💸", "Take money out of your available balance."),
    "My details": ("👤", "View your balance and profile."),
    "Update details": ("✏️", "Change your profile or PIN."),
    "Delete account": ("🗑️", "Permanently close your account."),
}

st.markdown('<div class="brand">💧 AquaBank</div>', unsafe_allow_html=True)
SHORT = {"Create account": "Open", "Deposit": "Deposit", "Withdraw": "Withdraw",
         "My details": "Profile", "Update details": "Edit", "Delete account": "Close"}
menu = st.radio("Menu", list(PAGES), horizontal=True, label_visibility="collapsed",
                format_func=lambda page: f"{PAGES[page][0]}\n{SHORT[page]}")
icon, subtitle = PAGES[menu]
st.markdown(f'<div class="glass"><h1>{icon} {menu}</h1><p>{subtitle}</p></div>',
            unsafe_allow_html=True)

if menu == "Create account":
    with st.form("create"):
        name = st.text_input("Name")
        age = st.number_input("Age", min_value=1, max_value=120, value=18)
        phone = st.text_input("Phone number", max_chars=10)
        email = st.text_input("Email")
        pin = st.text_input("4-digit PIN", type="password", max_chars=4)
        submitted = st.form_submit_button("Create account")
    if submitted:
        ok, result = bank.create(name, age, phone, email, pin)
        if ok:
            st.success("Account created. Save your account number:")
            st.code(result)
        else:
            st.error(result)

elif menu in ("Deposit", "Withdraw"):
    with st.form(menu):
        account, pin = login_fields()
        amount = st.number_input("Amount (₹)", min_value=1, step=100)
        submitted = st.form_submit_button(menu)
    if submitted:
        user = bank.find(account, pin)
        if user is None:
            st.error("Wrong account number or PIN.")
        else:
            action = bank.deposit if menu == "Deposit" else bank.withdraw
            show(action(user, amount))

elif menu == "My details":
    with st.form("details"):
        account, pin = login_fields()
        submitted = st.form_submit_button("Show details")
    if submitted:
        user = bank.find(account, pin)
        if user is None:
            st.error("Wrong account number or PIN.")
        else:
            st.metric("Balance", f"₹{user['balance']}")
            for key in ("name", "age", "phone", "email", "accountNo."):
                st.write(f"**{key}:** `{user[key]}`")

elif menu == "Update details":
    st.caption("Fill only what you want to change. Account number and balance are fixed.")
    with st.form("update"):
        account, pin = login_fields()
        name = st.text_input("New name")
        age = st.number_input("New age", min_value=1, max_value=120, value=None)
        phone = st.text_input("New phone number", max_chars=10)
        email = st.text_input("New email")
        new_pin = st.text_input("New PIN", type="password", max_chars=4)
        submitted = st.form_submit_button("Update")
    if submitted:
        user = bank.find(account, pin)
        if user is None:
            st.error("Wrong account number or PIN.")
        else:
            show(bank.update(user,
                             name or user["name"],
                             user["age"] if age is None else age,
                             phone or str(user["phone"]),
                             email or user["email"],
                             new_pin))

else:
    with st.form("delete"):
        account, pin = login_fields()
        confirm = st.checkbox("I really want to delete my account")
        submitted = st.form_submit_button("Delete account")
    if submitted:
        user = bank.find(account, pin)
        if user is None:
            st.error("Wrong account number or PIN.")
        elif not confirm:
            st.warning("Tick the confirmation box first.")
        else:
            bank.delete(user)
            st.success("Account deleted.")
