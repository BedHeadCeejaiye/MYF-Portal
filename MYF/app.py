from datetime import date, datetime
import base64
import json
from pathlib import Path
import re
import urllib.request
from zoneinfo import ZoneInfo
import pandas as pd
import streamlit as st
import streamlit.components.v1 as components

# Web Page Configuration
LOGO = Path(__file__).with_name("images") / "logo.png"
st.set_page_config(
    page_title="Taytay Methodist Church",
    page_icon=str(LOGO) if LOGO.exists() else None,
    layout="wide",
)

PH_TIME = ZoneInfo("Asia/Manila")


def now_ph():
    return datetime.now(PH_TIME)


def today_ph():
    return now_ph().date()


def send_to_sheet(payload):
    """Send data to the Apps Script. Raises an error if the save is not confirmed."""
    req = urllib.request.Request(
        st.secrets["SCRIPT_URL"],
        data=json.dumps({**payload, "key": st.secrets["API_KEY"]}).encode("utf-8"),
        headers={"Content-Type": "application/json"},
    )
    with urllib.request.urlopen(req, timeout=30) as response:
        # A non-JSON reply (such as an error page) raises here
        result = json.loads(response.read().decode("utf-8"))
    if result.get("status") == "error":
        raise RuntimeError(result.get("message", "The script reported an error."))
    return result


SAVE_ERROR = (
    "We could not confirm that this was saved. "
    "Please ask a leader to check the records before trying again."
)


def read_sheet(tab="members"):
    """Read a tab through the Apps Script, so the Sheet can stay private."""
    rows = send_to_sheet({"action": "read", "tab": tab})["rows"]
    df = pd.DataFrame(rows[1:], columns=rows[0])
    if tab == "members":
        # Name the columns by position, in the order the Apps Script saves them
        names = [
            "Full Name", "Birthday", "Age", "Gender", "Membership Status", "Church",
            "Parent/Guardian Name", "Facebook Profile", "Contact Number", "Address",
            "Registration Date", "Profile Picture",
        ]
        df.columns = names[:len(df.columns)] + list(df.columns[len(names):])
    return df


def clean_text(value):
    """Trim extra spaces and stop Sheets from treating input as a formula."""
    return " ".join(value.split()).lstrip("=+@ ")


def name_key(value):
    return " ".join(str(value).split()).casefold()


def find_members(name):
    """Registered rows with this name. Returns None if the sheet cannot be read."""
    try:
        df = read_sheet()
        return df[df["Full Name"].map(name_key) == name_key(name)]
    except Exception:
        return None


def same_date(text, day):
    parsed = pd.to_datetime(text, errors="coerce")
    return pd.notna(parsed) and parsed.date() == day


def fix_contact(value):
    digits = re.sub(r"\D", "", re.sub(r"\.0$", "", value))
    if len(digits) == 10 and digits.startswith("9"):
        digits = "0" + digits
    if len(digits) == 11:
        return f"{digits[:4]}-{digits[4:7]}-{digits[7:]}"
    return value


def age_on(birthday, today):
    return today.year - birthday.year - ((today.month, today.day) < (birthday.month, birthday.day))


def photo_url(url):
    """Turn a Google Drive page link into a link that displays as a picture."""
    match = re.search(r"drive\.google\.com/.*?(?:/d/|[?&]id=)([A-Za-z0-9_-]+)", url)
    return f"https://drive.google.com/thumbnail?id={match.group(1)}&sz=w700" if match else url


def attendance_long(df):
    """One row per check-in: Full Name, Church, Date, Time."""
    rows = []
    # Columns are read by position (name, church, dates) because headers can be blank
    for name, church, *values in df.itertuples(index=False, name=None):
        for value in values:
            value = str(value).strip()
            if not value:
                continue
            when = pd.to_datetime(value, errors="coerce")
            ok = pd.notna(when)
            rows.append({
                "Full Name": name,
                "Church": church,
                "Date": when.date() if ok else None,
                "Time": when.strftime("%I:%M %p") if ok else value,
            })
    out = pd.DataFrame(rows, columns=["Full Name", "Church", "Date", "Time"])
    return out.sort_values("Date", ascending=False, na_position="last", ignore_index=True)


# Shared Church List
CHURCHES_LIST = [
    "Taytay Methodist Church",
    "Upper Javier Methodist Mission",
    "Baras Mission Methodist Church",
    "Halayhayin Peace Methodist Church",
    "Tanay Methodist Mission",
    "Higher Ground Methodist Church",
    "River of Life Methodist Church",
    "O Mira Gratia Evangelical Brethren Church",
]
    
# Verse of the Day
VERSES = [
    ("The Lord is a stronghold for the oppressed, a stronghold in times of trouble.", "Psalm 9:9"),
    ("Trust in the Lord with all your heart, and do not lean on your own understanding.", "Proverbs 3:5"),
    ("I can do all things through him who strengthens me.", "Philippians 4:13"),
    ("For God gave us a spirit not of fear but of power and love and self-control.", "2 Timothy 1:7"),
    ("Be strong and courageous. Do not be frightened, and do not be dismayed.", "Joshua 1:9"),
    ("The Lord is my shepherd; I shall not want.", "Psalm 23:1"),
    ("But seek first the kingdom of God and his righteousness.", "Matthew 6:33"),
]
verse, reference = VERSES[today_ph().toordinal() % len(VERSES)]

# Pictures go in the "images" folder beside app.py
IMAGES = Path(__file__).with_name("images")

# images/banner.jpg is shown as the banner picture
photo = IMAGES / "banner.jpg"
photo_html = ""
if photo.exists():
    encoded = base64.b64encode(photo.read_bytes()).decode()
    photo_html = f'<img class="banner" src="data:image/jpeg;base64,{encoded}" alt="Our fellowship">'

logo_html = ""
if LOGO.exists():
    logo_data = base64.b64encode(LOGO.read_bytes()).decode()
    logo_html = f'<img class="logo" src="data:image/png;base64,{logo_data}" alt="Church logo">'

theme_html = ""
theme_picture = IMAGES / "theme.jpg"
if theme_picture.exists():
    theme_data = base64.b64encode(theme_picture.read_bytes()).decode()
    theme_html = (
        '<div class="theme" id="theme">'
        f'<img src="data:image/jpeg;base64,{theme_data}" alt="Our 2027 theme: Jesus IRL">'
        '<div class="note"><p>Our theme for 2027: Sermon on the Mount</p><h2>JESUS IRL</h2><p><i>“In the same way, let your light shine before others, so that they may see your good works and give glory to your Father who is in heaven.”</i><br><b>Matthew 5:16 (ESV)</b></p></div></div>'
    )

# The banner fills the first screen, darkened so the white words stay readable
hero_bg = "#4a2c1a"
if photo.exists():
    hero_bg = (
        "linear-gradient(rgba(30,18,10,.7), rgba(30,18,10,0) 35%), "
        f"url(data:image/jpeg;base64,{encoded}) center / cover no-repeat"
    )

# Brown color scheme, the same in light and dark mode
nav_bg = "#efe2cc"
text_color = "#4a2c1a"

st.markdown(
    f"""
<style>
@import url("https://fonts.googleapis.com/css2?family=Bricolage+Grotesque:wght@600;800&display=swap");
@import url("https://fonts.googleapis.com/css2?family=Lora:ital@1&display=swap");
html {{ scroll-behavior: smooth; }}
.block-container {{ max-width: 100%; padding: 3.5rem 0 0 0; }}
.nav {{ display: flex; flex-wrap: wrap; align-items: center; justify-content: space-between; gap: 12px; padding: 12px 6%; background: {nav_bg}; border-bottom: 3px solid #8c4820; }}
.brand {{ display: flex; align-items: center; gap: 10px; font-weight: 800; color: {text_color}; }}
.brand img {{ width: 48px; height: 48px; border-radius: 50%; background: #ffffff; }}
.nav a {{ color: {text_color} !important; text-decoration: none !important; font-weight: 600; margin-left: 20px; }}
.theme {{ text-align: center; padding: 24px 16px 40px; }}
.theme img {{ width: 100%; max-width: 360px; border-radius: 16px; }}
.welcome, .welcome .big {{ color: {text_color}; }}
.banner {{ display: block; width: 100%; max-height: 500px; object-fit: contain; background: #4a2c1a; }}
.welcome {{ text-align: center; padding: 56px 20px; }}
.welcome .big {{ font-size: clamp(30px, 6vw, 52px); font-weight: 800; line-height: 1.2; }}
.welcome a {{ display: inline-block; margin-top: 24px; padding: 12px 36px; border-radius: 999px; background: #8c4820; color: #ffffff !important; text-decoration: none !important; font-weight: 700; }}
.verse {{ background: #4a2c1a; color: #ffffff; text-align: center; padding: 48px 8%; font-size: clamp(18px, 3vw, 26px); font-style: italic; }}
.verse span {{ display: block; margin-top: 12px; font-size: 14px; font-style: normal; font-weight: 700; letter-spacing: 2px; }}
[data-testid="stTabs"], .st-key-admin, .st-key-gallery {{ width: 100%; max-width: 900px; box-sizing: border-box; margin: 0 auto; padding: 32px 16px; }}
[data-testid="stForm"] {{ border-radius: 16px; padding: 24px; }}
[data-testid="stFormSubmitButton"] button {{ width: 100%; background: #8c4820; color: #ffffff; border: none; border-radius: 999px; }}
.footer {{ background: #4a2c1a; color: #ffffff; text-align: center; padding: 40px 20px; }}
/* Brown colors for the whole page, even without config.toml */
.stApp, [data-testid="stHeader"] {{ background: #e4d2b7; color: {text_color}; }}
[data-testid="stSidebar"] {{ background: #d6bf9e; }}
.stApp h1, .stApp h2, .stApp h3, .stApp label, .stApp label p, [data-testid="stSidebar"] p {{ color: {text_color}; }}
[data-testid="stTabs"] button p {{ color: {text_color}; }}
[data-testid="stTabs"] button[aria-selected="true"] p {{ color: #8c4820; font-weight: 700; }}
[data-baseweb="tab-highlight"] {{ background: #8c4820 !important; }}
.stApp [data-baseweb="input"], .stApp [data-baseweb="base-input"], .stApp [data-baseweb="textarea"], .stApp [data-baseweb="select"] > div, [data-testid="stFileUploaderDropzone"] {{ background: #d6bf9e; color: {text_color}; }}
.stApp input, .stApp textarea {{ color: {text_color} !important; -webkit-text-fill-color: {text_color}; }}
[data-baseweb="popover"] ul, [data-baseweb="popover"] li {{ background: #e4d2b7; color: {text_color}; }}
[data-testid="stFileUploaderDropzone"] * {{ color: {text_color}; }}
.stApp [data-testid="stFileUploaderDropzone"] button {{ background: #efe2cc; border-color: #8c4820; }}
[data-testid="stTab"] p {{ color: {text_color}; }}
[data-testid="stTab"][aria-selected="true"] p {{ color: #8c4820; font-weight: 700; }}
.react-aria-SelectionIndicator {{ background: #8c4820 !important; }}
[data-testid="stTextInputRootElement"], [data-testid="stSelectbox"] [role="group"], [data-testid="stDateInput"] [role="group"], [data-testid="stTextArea"] textarea {{ background: #efe2cc !important; border-color: #b39067 !important; }}
[data-testid="stForm"] {{ border-color: #b39067; }}
[data-testid="stFormSubmitButton"] button p {{ color: #ffffff !important; }}
[data-testid="stDateInput"] [role="group"] * {{ background: transparent !important; color: {text_color} !important; -webkit-text-fill-color: {text_color}; }}
[data-testid="stSelectbox"] svg, [data-testid="stTextInput"] button, [data-testid="stTextInput"] button span {{ color: {text_color} !important; }}
[data-testid="stTextArea"] div, [data-testid="stFileUploaderDropzone"] {{ border-color: #b39067 !important; }}
[data-testid="stDateInput"] div:not([role="group"] *):not(label *), [data-testid="stDateInput"] button {{ background-color: #efe2cc !important; border-color: #b39067 !important; color: {text_color} !important; }}
/* One color for every box */
[data-testid="stTextInputRootElement"], [data-testid="stDateInput"] [role="group"], [data-testid="stSelectbox"] [role="group"], [data-testid="stSelectbox"] [data-baseweb="select"] > div, [data-testid="stTextArea"] textarea, [data-testid="stFileUploaderDropzone"] {{ background: #efe2cc !important; border: 1px solid #b39067 !important; }}
[data-testid="stTextInputRootElement"] *, [data-testid="stSelectbox"] [role="group"] *, [data-testid="stSelectbox"] [data-baseweb="select"] > div * {{ background: transparent !important; }}
[data-testid="stButton"] button p {{ color: #ffffff !important; }}
[data-testid="stButton"] button {{ background: #8c4820; border: none; }}
/* Full-screen photo with the menu on top of it */
.hero {{ min-height: 85vh; display: flex; flex-direction: column; background: {hero_bg}; }}
.hero .nav {{ background: transparent; border: none; padding: 60px 5% 12px; }}
.hero .brand, .hero .nav a {{ color: #ffffff !important; }}
.stApp [data-testid="stHeader"] {{ background: transparent; }}
.block-container {{ padding-top: 0 !important; }}
/* Greeting and verse in one section */
.intro {{ background: #4a2c1a; color: #ffffff; text-align: center; padding: 32px 6%; }}
.intro .big {{ font-size: clamp(26px, 5vw, 44px); font-weight: 800; line-height: 1.2; }}
.intro .verse {{ background: none; padding: 14px 0 0; font-size: clamp(16px, 2.5vw, 22px); }}
.intro .verse span {{ margin-top: 6px; }}
/* Heading font */
.intro .big, .brand span, .stApp h2, .stApp h3 {{ font-family: "Bricolage Grotesque", sans-serif !important; }}
/* Forms in a soft card */
[data-testid="stTabs"] [role="tabpanel"] {{ background: #f6ecda; border-radius: 20px; padding: 24px; margin-top: 12px; box-shadow: 0 6px 20px rgba(74,44,26,.12); }}
.st-key-admin [data-testid="stTabs"] [role="tabpanel"] {{ background: transparent; box-shadow: none; padding: 16px 0; }}
/* Full-width check-in button */
[role="tabpanel"] [data-testid="stElementContainer"]:has([data-testid="stButton"]), [role="tabpanel"] [data-testid="stButton"], [role="tabpanel"] [data-testid="stButton"] button {{ width: 100% !important; }}
[role="tabpanel"] [data-testid="stButton"] button {{ border-radius: 999px; padding: 12px; }}
/* Even gallery photos */
.st-key-gallery img {{ width: 100%; aspect-ratio: 4 / 3; object-fit: cover; border-radius: 16px; }}
.theme {{ padding: 32px 16px 0; }}
.theme img {{ max-width: 320px; }}
/* Photo fades into the brown section */
.hero {{ position: relative; }}
.hero::after {{ content: ""; position: absolute; left: 0; right: 0; bottom: 0; height: 140px; background: linear-gradient(rgba(74,44,26,0), #4a2c1a); }}
.intro {{ margin-top: -1rem; }}
/* Poster and note side by side, stacked on phones */
.theme {{ display: flex; flex-wrap: wrap; justify-content: center; align-items: center; gap: 32px; }}
.theme img {{ width: min(320px, 100%); }}
.theme .note {{ max-width: 320px; font-size: 20px; color: {text_color}; }}
.theme .note h2 {{ font-size: 44px; margin: 0; padding: 0; }}
.footer .logo {{ display: block; width: 64px; height: 64px; margin: 0 auto 12px; border-radius: 50%; background: #ffffff; }}
/* The church name is a link but looks the same as before */
.nav .brand a {{ display: flex; align-items: center; gap: 10px; margin: 0; font-weight: 800; }}
/* Gentle hover on buttons and links */
[data-testid="stButton"] button, [data-testid="stFormSubmitButton"] button, [data-testid="stDownloadButton"] button, .nav a, .footer a {{ transition: background .2s, opacity .2s; }}
[data-testid="stButton"] button:hover, [data-testid="stFormSubmitButton"] button:hover {{ background: #6d3717 !important; }}
[data-testid="stDownloadButton"] button:hover, .nav a:hover, .footer a:hover {{ opacity: .75; }}
/* Soft glow of light behind the theme */
.theme {{ background: radial-gradient(ellipse at center, rgba(255,226,140,.75), rgba(255,226,140,0) 70%); padding: 48px 16px; }}
/* Serif verse */
.intro .verse, .theme .note i {{ font-family: "Lora", Georgia, serif; font-style: italic; }}
/* Small cross divider */
.theme::before, .footer::before {{ content: ""; display: block; flex-basis: 100%; width: 100%; height: 36px; margin-bottom: 8px; background: linear-gradient(#8c4820, #8c4820) center / 4px 36px no-repeat, linear-gradient(#8c4820, #8c4820) center 10px / 22px 4px no-repeat; }}
.footer::before {{ background: linear-gradient(#efe2cc, #efe2cc) center / 4px 36px no-repeat, linear-gradient(#efe2cc, #efe2cc) center 10px / 22px 4px no-repeat; margin-bottom: 20px; }}
/* Rounded section edges */
.intro {{ border-radius: 0 0 40px 40px; }}
.footer {{ border-radius: 40px 40px 0 0; }}
/* Gallery photos zoom a little */
.st-key-gallery [data-testid="stImage"] {{ overflow: hidden; border-radius: 16px; }}
.st-key-gallery img {{ transition: transform .3s; }}
.st-key-gallery img:hover {{ transform: scale(1.07); }}
/* Large pill tabs */
.stApp [role="tablist"] {{ gap: 12px; border: none; box-shadow: none; }}
.stApp [role="tab"] {{ flex: 1; justify-content: center; height: auto; padding: 12px 16px; border: 2px solid #8c4820; border-radius: 999px; }}
.stApp [role="tab"][aria-selected="true"] {{ background: #8c4820; }}
.stApp [role="tab"][aria-selected="true"] p {{ color: #ffffff !important; }}
.stApp [data-baseweb="tab-highlight"], .stApp [data-baseweb="tab-border"], .stApp .react-aria-SelectionIndicator {{ display: none; }}
</style>
<div class="hero" id="home">
<div class="nav">
<div class="brand"><a href="https://www.facebook.com/thetaytaymc" target="_blank">{logo_html}<span>Taytay Methodist Church</span></a></div>
<div><a href="#home" target="_self">home</a><a href="#theme" target="_self">theme</a><a href="#verse" target="_self">verse</a><a href="#join" target="_self">join</a></div>
</div>
</div>
<div class="intro" id="verse">
<div class="big">Hello, Kabataang Metodista!</div>
<div class="verse">“{verse}”<span>{reference}</span></div>
</div>
{theme_html}<div id="join"></div>
""",
    unsafe_allow_html=True,
)

tab_attendance, tab_register = st.tabs(
    ["Attendance Check-In", "Registration Form"]
)

def show_registration():

    if "reg_done" in st.session_state:
        st.success(st.session_state.pop("reg_done"))
    # A new number after each successful save gives an empty form
    n = st.session_state.setdefault("reg_n", 0)
    saved_name = None

    with st.form(f"registration_form_{n}"):
        col1, col2 = st.columns(2)

        with col1:
            full_name = st.text_input("Full Name:", key=f"name_{n}", placeholder="e.g., John Doe")
            birthday = st.date_input(
                "Birthday:",
                key=f"bday_{n}",
                value=None,
                min_value=date(1900, 1, 1),
                max_value=today_ph(),
                format="MM/DD/YYYY",
            )

            gender = st.selectbox(
                "Gender:",
                ["Male", "Female", "Other"],
                index=None,
                placeholder="Select Gender", key=f"gender_{n}",
            )
            membership_status = st.selectbox(
                "Membership Status:",
                ["Active Member", "First-Time Visitor"],
                index=None,
                placeholder="Select Status", key=f"status_{n}",
            )
            church = st.selectbox(
                "Church:",
                CHURCHES_LIST,
                index=None,
                placeholder="Select Church", key=f"church_{n}",
            )

            profile_image = st.file_uploader("Upload Profile Picture (max 5 MB):", key=f"photo_{n}", type=["jpg", "jpeg", "png"])

        with col2:
            parent_name = st.text_input(
                "Parent's / Guardian's Name:", key=f"parent_{n}", placeholder="e.g., Mary Doe"
            )
            fb_profile = st.text_input(
                "Facebook Profile Link or Name:",
                key=f"fb_{n}",
                placeholder="e.g., facebook.com/johndoe",
            )

            contact_number = st.text_input(
                "Contact Number:",
                key=f"contact_{n}",
                placeholder="0912-345-6789",
                max_chars=15,
            )

            address = st.text_area(
                "Complete Address:",
                key=f"address_{n}",
                height=100,
                placeholder="e.g., 123 Street Name, Barangay, City",
            )

        consent = st.checkbox(
            "I agree that church leaders may keep these details and my photo for fellowship records. "
            "If I am under 18, my parent or guardian also agrees.",
            key=f"consent_{n}",
        )

        submit_button = st.form_submit_button("Save Registration Details")

        if submit_button:
            clean_contact = "".join(filter(str.isdigit, contact_number))

            full_name = clean_text(full_name)
            if full_name == "":
                st.error("Please enter your **Full Name**.")
            elif not birthday:
                st.error("Please enter your **Birthday**.")
            elif profile_image is not None and profile_image.size > 5 * 1024 * 1024:
                st.error("Please choose a picture smaller than **5 MB**.")
            elif not gender:
                st.error("Please select your **Gender**.")
            elif not membership_status:
                st.error("Please select your **Membership Status**.")
            elif not church:
                st.error("Please select your **Church**.")
            elif parent_name.strip() == "":
                st.error("Please enter your **Parent's / Guardian's Name**.")
            elif fb_profile.strip() == "":
                st.error("Please enter your **Facebook Profile Link or Name**.")
            elif not clean_contact.startswith("09") or len(clean_contact) != 11:
                st.error(
                    "Please enter a valid **Contact Number**"
                )
            elif address.strip() == "":
                st.error("Please enter your **Complete Address**.")
            elif not consent:
                st.error("Please tick the **consent** box.")
            else:
                today = today_ph()
                computed_age = age_on(birthday, today)

                bday_str = birthday.strftime("%m/%d/%Y")
                current_now = now_ph().strftime("%m/%d/%Y %H:%M:%S")

                formatted_contact = (
                    f"'{clean_contact[:4]}-{clean_contact[4:7]}-{clean_contact[7:]}"
                )

                image_base64 = ""
                image_name = ""
                if profile_image is not None:
                    image_base64 = base64.b64encode(profile_image.getvalue()).decode("utf-8")
                    image_name = profile_image.name

                payload = {
                    "action": "register",
                    "fullName": full_name,
                    "birthday": bday_str,
                    "age": computed_age,
                    "gender": gender,
                    "status": membership_status,
                    "church": church,
                    "parentName": clean_text(parent_name),
                    "fbProfile": clean_text(fb_profile),
                    "contactNumber": formatted_contact,
                    "address": clean_text(address),
                    "registrationDate": current_now,
                    "imageBase64": image_base64,
                    "imageName": image_name,
                }

                found = find_members(full_name)
                if found is not None and any(
                    same_date(v, birthday) for v in found.get("Birthday", [])
                ):
                    st.warning("This name and birthday are already registered.")
                else:
                    try:
                        if send_to_sheet(payload).get("status") == "duplicate":
                            st.warning("This name and birthday are already registered.")
                        else:
                            saved_name = full_name
                            member_list.clear()
                    except Exception:
                        st.error(SAVE_ERROR)

    if saved_name:
        st.session_state["reg_done"] = f"Successfully registered {saved_name}!"
        st.session_state["reg_n"] += 1
        st.rerun()


@st.cache_data(ttl=60, show_spinner=False)
def member_list():
    df = read_sheet()
    return list(dict.fromkeys(zip(df["Full Name"], df["Church"])))


def show_attendance():

    try:
        people = dict(member_list())
    except Exception:
        people = {}
        st.warning("The member list could not be loaded.")

    not_listed = "My name isn't here"
    choice = st.selectbox(
        "Full Name:",
        [*people, not_listed],
        index=None,
        placeholder="Start typing your name...",
    )
    if choice == not_listed or not people:
        att_name = clean_text(st.text_input("Type your full name:"))
    else:
        att_name = choice or ""

    # Fill in the church of a registered member
    church = people.get(att_name)
    church_index = CHURCHES_LIST.index(church) if church in CHURCHES_LIST else None

    att_church = st.selectbox(
        "Church:",
        CHURCHES_LIST,
        index=church_index,
        placeholder="Select Church",
        key=f"att_church_{church_index}",
    )

    if st.button("Check-In", type="primary"):
        if not att_name:
            st.error("Please enter your **Full Name**.")
        elif not att_church:
            st.error("Please select your **Church**.")
        else:
            payload = {
                "action": "attendance",
                "fullName": att_name,
                "church": att_church,
                "attendanceDate": now_ph().strftime("%m/%d/%Y %H:%M:%S"),
            }
            try:
                if send_to_sheet(payload).get("status") == "duplicate":
                    st.warning(f"**{att_name}** has already checked in today!")
                else:
                    st.success(f"Attendance recorded for **{att_name}** from **{att_church}**!")
            except Exception:
                st.error(SAVE_ERROR)


def attendance_wide(df):
    """One row per person, dates running left to right, oldest first."""
    people = {}
    for row in df.sort_values("Date", na_position="last").to_dict("records"):
        person = people.setdefault(
            name_key(row["Full Name"]), {"Full Name": row["Full Name"], "Church": row["Church"]}
        )
        stamp = f"{row['Date']:%b %d, %Y} {row['Time']}" if pd.notna(row["Date"]) else row["Time"]
        person[f"Date {len(person) - 1}"] = stamp
    out = pd.DataFrame(list(people.values())).fillna("")
    return out.sort_values("Full Name", ignore_index=True) if people else out


def show_records():
    try:
        df_clean = read_sheet()
    except Exception as e:
        st.error(f"Could not read the Google Sheet: {e!r}")
        return

    if not df_clean.empty:
        if "Contact Number" in df_clean.columns:
            df_clean["Contact Number"] = df_clean["Contact Number"].map(fix_contact)
        if "Birthday" in df_clean.columns:
            # Age is worked out again so it does not go out of date
            born = pd.to_datetime(df_clean["Birthday"], errors="coerce")
            ages = [str(age_on(b, today_ph())) if pd.notna(b) else "" for b in born]
            old = df_clean["Age"] if "Age" in df_clean.columns else [""] * len(ages)
            df_clean["Age"] = [new or prev for new, prev in zip(ages, old)]

        if "Row No." not in df_clean.columns:
            df_clean.insert(0, "Row No.", range(1, 1 + len(df_clean)))

        member_names = df_clean["Full Name"].tolist() if "Full Name" in df_clean.columns else []

        if member_names:
            col_sel, _ = st.columns([1, 2])
            with col_sel:
                selected_member_name = st.selectbox(
                    "Search member name:",
                    list(dict.fromkeys(member_names)),
                    index=None,
                    placeholder="Select a member..."
                )

            if selected_member_name:
                selected_row = df_clean[df_clean["Full Name"] == selected_member_name]

                if not selected_row.empty:
                    if len(selected_row) > 1:
                        st.warning(f"{len(selected_row)} records share this name. Showing the latest; check the Master List.")
                    row_data = selected_row.iloc[-1]

                    st.write("")
                    col_img, col_info = st.columns([1, 2], gap="small")

                    with col_img:
                        img_url = row_data.get("Profile Picture", None)
                        if pd.notna(img_url) and str(img_url).startswith("http"):
                            st.image(photo_url(str(img_url)), caption=f"{selected_member_name}", width=340)
                        else:
                            st.info("No profile picture uploaded.")

                    with col_info:
                        st.markdown(f"### {row_data.get('Full Name', 'N/A')}")
                        st.write(f"**Status:** {row_data.get('Membership Status', 'N/A')}  |  **Church:** {row_data.get('Church', 'N/A')}")
                        st.write(f"**Birthday:** {row_data.get('Birthday', 'N/A')} ({row_data.get('Age', 'N/A')} yrs)  |  **Gender:** {row_data.get('Gender', 'N/A')}")
                        st.write(f"**Contact:** {row_data.get('Contact Number', 'N/A')}  |  **Guardian:** {row_data.get('Parent/Guardian Name', 'N/A')}")
                        st.write(f"**Address:** {row_data.get('Address', 'N/A')}")
                        st.write(f"**FB:** {row_data.get('Facebook Profile', 'N/A')}  |  **Registered:** {row_data.get('Registration Date', 'N/A')}")

        st.write("---")
        st.subheader("Master List")

        st.dataframe(
            df_clean,
            use_container_width=True
        )

        st.write("---")
        csv_data = df_clean.to_csv(index=False).encode("utf-8")
        st.download_button(
            label="Download Full List as Excel/CSV file",
            data=csv_data,
            file_name=f"registered_members_{today_ph().strftime('%m_%d_%Y')}.csv",
            mime="text/csv",
        )
    else:
        st.info("No members registered yet.")


def show_attendance_logs():
    st.subheader("Attendance Logs")
    try:
        df_att = attendance_long(read_sheet("attendance"))
    except Exception as e:
        st.error(f"Could not read the attendance tab: {e!r}")
        return

    if not df_att.empty:
        col_name, col_date = st.columns(2)
        with col_name:
            search_att = st.text_input("Search by name:")
        with col_date:
            day = st.selectbox(
                "Date:",
                sorted(df_att["Date"].dropna().unique(), reverse=True),
                index=None,
                placeholder="All dates",
                format_func=lambda d: d.strftime("%b %d, %Y"),
            )

        if search_att:
            df_att = df_att[df_att["Full Name"].str.contains(search_att.strip(), case=False, na=False, regex=False)]
        if day:
            # Show the full history of everyone who attended that day
            present = df_att[df_att["Date"] == day]["Full Name"].map(name_key)
            df_att = df_att[df_att["Full Name"].map(name_key).isin(present)]

        df_att = attendance_wide(df_att)
        st.caption(f"{len(df_att)} people")
        st.dataframe(df_att, hide_index=True, use_container_width=True)
        att_csv_data = df_att.to_csv(index=False).encode("utf-8")
        st.download_button(
            label="Download Attendance Logs as CSV",
            data=att_csv_data,
            file_name=f"attendance_logs_{today_ph().strftime('%m_%d_%Y')}.csv",
            mime="text/csv",
        )
    else:
        st.info("No attendance logs recorded yet.")


def show_summary():
    st.subheader("Attendance Summary")
    try:
        df = attendance_long(read_sheet("attendance"))
    except Exception as e:
        st.error(f"Could not read the attendance tab: {e!r}")
        return

    df = df.dropna(subset=["Date"])
    if df.empty:
        st.info("No attendance logs recorded yet.")
        return
    df["Key"] = df["Full Name"].map(name_key)
    df = df.drop_duplicates(["Key", "Date"])
    first_visit = df.groupby("Key")["Date"].min()

    day = st.selectbox(
        "Fellowship day:",
        sorted(df["Date"].unique(), reverse=True),
        format_func=lambda d: d.strftime("%b %d, %Y"),
        key="summary_day",
    )
    present = df[df["Date"] == day]
    col1, col2 = st.columns(2)
    col1.metric("Present", len(present))
    # First-time visitors: on their first check-in, and registered as a visitor
    try:
        members = read_sheet()
        visitors = set(members[members["Membership Status"] == "First-Time Visitor"]["Full Name"].map(name_key))
        new_here = present[(present["Key"].map(first_visit) == day) & present["Key"].isin(visitors)]
        col2.metric("First-time visitors", len(new_here))
        if not new_here.empty:
            st.dataframe(new_here[["Full Name", "Church"]], hide_index=True, use_container_width=True)
    except Exception as e:
        st.error(f"Could not count first-time visitors: {e!r}")
    st.dataframe(
        present.groupby("Church").size().reset_index(name="Present"),
        hide_index=True, use_container_width=True,
    )

    st.write("**Headcount per day**")
    totals = df.groupby("Date").size().reset_index(name="Present").sort_values("Date", ascending=False)
    st.dataframe(totals, hide_index=True, use_container_width=True)

    st.subheader("Absent for 3 weeks or more")
    last = df.sort_values("Date").groupby("Key").tail(1)
    days_away = last["Date"].map(lambda d: (today_ph() - d).days)
    absent = last.assign(**{"Days Away": days_away})
    absent = absent[absent["Days Away"] >= 21].sort_values("Days Away")
    if absent.empty:
        st.info("No one has been away that long.")
    else:
        st.dataframe(
            absent[["Full Name", "Church", "Date", "Days Away"]].rename(columns={"Date": "Last Attended"}),
            hide_index=True, use_container_width=True,
        )


with tab_register:
    show_registration()

with tab_attendance:
    show_attendance()

# All other pictures in the folder appear as a gallery, 3 per row
gallery = sorted(
    p for p in IMAGES.glob("*")
    if p.suffix.lower() in {".jpg", ".jpeg", ".png"} and p.name not in {"banner.jpg", "logo.png", "theme.jpg"}
)
with st.container(key="gallery"):
    for start in range(0, len(gallery), 3):
        for column, picture in zip(st.columns(3), gallery[start:start + 3]):
            column.image(str(picture))

# Contact Number box: digits only, dashes added while typing
components.html(
    """
<script>
const doc = window.parent.document;
if (!doc.getElementById("phone-format")) {
  const script = doc.createElement("script");
  script.id = "phone-format";
  script.textContent = `
    (() => {
      const box = 'input[aria-label="Contact Number:"]';
      const setValue = Object.getOwnPropertyDescriptor(HTMLInputElement.prototype, "value").set;
      document.addEventListener("focusin", e => {
        if (e.target.matches(box)) e.target.inputMode = "numeric";
      });
      document.addEventListener("input", e => {
        if (!e.target.matches(box)) return;
        let d = e.target.value.replace(/[^0-9]/g, "");
        // Whatever the first two digits are, they become 09
        if (d.startsWith("63") && d.length === 12) d = "0" + d.slice(2);
        else if (d.length === 1) d = "0";
        else if (d) d = "09" + d.slice(2);
        d = d.slice(0, 11);
        const text = [d.slice(0, 4), d.slice(4, 7), d.slice(7)].filter(Boolean).join("-");
        if (text !== e.target.value) setValue.call(e.target, text);
      }, true);
    })();`;
  doc.head.appendChild(script);
}
</script>
""",
    height=0,
)

# Admin Panel
st.sidebar.title("Admin Panel")
admin_password = st.sidebar.text_input(
    "Enter Password:", type="password", key="final_sidebar_admin_password"
)

# Admin Panel Access Verification
if admin_password:
    if admin_password == st.secrets["ADMIN_PASSWORD"]:
        st.sidebar.success("Correct Password!")
        with st.container(key="admin"):
            st.write("---")
            st.subheader("Admin Dashboard")

            admin_tab1, admin_tab2, admin_tab3 = st.tabs(["Database Records", "Attendance Logs", "Summary"])
            with admin_tab1:
                show_records()
            with admin_tab2:
                show_attendance_logs()
            with admin_tab3:
                show_summary()

    else:
        st.sidebar.error("Wrong Password")

st.markdown(
    f'<div class="footer">{logo_html}<b>Taytay Methodist Youth Fellowship</b><br>See you at fellowship!<br><a href="https://www.facebook.com/taytaymethodistyouth" target="_blank" style="color:#ffffff;font-weight:700;">Follow our page for updates and announcements</a></div>',
    unsafe_allow_html=True,
)
