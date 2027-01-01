from datetime import date, datetime
import base64
import json
from pathlib import Path
import urllib.request
from zoneinfo import ZoneInfo
import pandas as pd
import streamlit as st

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
        data=json.dumps(payload).encode("utf-8"),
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


def get_clean_url(url_string):
    if "/edit" in url_string:
        return url_string.split("/edit")[0] + "/export?format=csv"
    return url_string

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
        f'<img src="data:image/jpeg;base64,{theme_data}" alt="Our 2027 theme: Jesus IRL"></div>'
    )

# Brown color scheme, the same in light and dark mode
nav_bg = "#efe2cc"
text_color = "#4a2c1a"

st.markdown(
    f"""
<style>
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
</style>
<div class="nav">
<div class="brand">{logo_html}<span>Taytay Methodist Church</span></div>
<div><a href="#home" target="_self">Home</a><a href="#theme" target="_self">Theme</a><a href="#verse" target="_self">Verse</a><a href="#join" target="_self">Join</a></div>
</div>
<div id="home">{photo_html}</div>
<div class="welcome">
<div class="big">Hello, Kabataang Metodista!</div>
<a href="#join" target="_self">Register or check in</a>
</div>
<div class="verse" id="verse">“{verse}”<span>{reference}</span></div>
<div id="join"></div>
""",
    unsafe_allow_html=True,
)

# All other pictures in the folder appear as a gallery, 3 per row
gallery = sorted(
    p for p in IMAGES.glob("*")
    if p.suffix.lower() in {".jpg", ".jpeg", ".png"} and p.name not in {"banner.jpg", "logo.png", "theme.jpg"}
)
with st.container(key="gallery"):
    for start in range(0, len(gallery), 3):
        for column, picture in zip(st.columns(3), gallery[start:start + 3]):
            column.image(str(picture))

tab_register, tab_attendance = st.tabs(
    ["Registration Form", "Attendance Check-In"]
)

def show_registration():
    st.subheader("Registration Form")

    with st.form("registration_form", clear_on_submit=True):
        col1, col2 = st.columns(2)

        with col1:
            full_name = st.text_input("Full Name:", placeholder="e.g., John Doe")
            birthday = st.date_input(
                "Birthday:",
                value=date(2000, 1, 1),
                min_value=date(1900, 1, 1),
                max_value=today_ph(),
                format="MM/DD/YYYY",
            )

            gender = st.selectbox(
                "Gender:",
                ["Male", "Female", "Other"],
                index=None,
                placeholder="Select Gender",
            )
            membership_status = st.selectbox(
                "Membership Status:",
                ["Active Member", "First-Time Visitor"],
                index=None,
                placeholder="Select Status",
            )
            church = st.selectbox(
                "Church:",
                CHURCHES_LIST,
                index=None,
                placeholder="Select Church",
            )

            profile_image = st.file_uploader("Upload Profile Picture:", type=["jpg", "jpeg", "png"])

        with col2:
            parent_name = st.text_input(
                "Parent's / Guardian's Name:", placeholder="e.g., Mary Doe"
            )
            fb_profile = st.text_input(
                "Facebook Profile Link or Name:",
                placeholder="e.g., facebook.com/johndoe",
            )

            contact_number = st.text_input(
                "Contact Number:",
                placeholder="09123456789",
                max_chars=11,
            )

            address = st.text_area(
                "Complete Address:",
                height=100,
                placeholder="e.g., 123 Street Name, Barangay, City",
            )

        submit_button = st.form_submit_button("Save Registration Details")

        if submit_button:
            clean_contact = "".join(filter(str.isdigit, contact_number))

            if full_name.strip() == "":
                st.error("Please enter your **Full Name**.")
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
            else:
                today = today_ph()
                computed_age = (
                    today.year
                    - birthday.year
                    - ((today.month, today.day) < (birthday.month, birthday.day))
                )

                bday_str = birthday.strftime("%m/%d/%Y") if birthday else ""
                current_now = now_ph().strftime("%m/%d/%Y %H:%M:%S")

                formatted_contact = (
                    f"'{clean_contact[:4]}-{clean_contact[4:7]}-{clean_contact[7:]}"
                )

                image_base64 = ""
                image_name = ""
                if profile_image is not None:
                    image_base64 = base64.b64encode(profile_image.read()).decode("utf-8")
                    image_name = profile_image.name

                payload = {
                    "action": "register",
                    "fullName": full_name,
                    "birthday": bday_str,
                    "age": computed_age,
                    "gender": gender,
                    "status": membership_status,
                    "church": church,
                    "parentName": parent_name,
                    "fbProfile": fb_profile,
                    "contactNumber": formatted_contact,
                    "address": address,
                    "registrationDate": current_now,
                    "imageBase64": image_base64,
                    "imageName": image_name,
                }

                try:
                    send_to_sheet(payload)
                    st.success(f"Successfully registered {full_name}!")
                except Exception:
                    st.error(SAVE_ERROR)


def show_attendance():
    st.subheader("Attendance Check-In")

    with st.form("attendance_form", clear_on_submit=True):
        att_name = st.text_input("Full Name:", placeholder="e.g., John Doe")
        att_church = st.selectbox(
            "Church:",
            CHURCHES_LIST,
            index=None,
            placeholder="Select Church",
        )
        att_date = st.date_input("Attendance Date:", value=today_ph(), format="MM/DD/YYYY")

        submit_attendance = st.form_submit_button("Check-In")

        if submit_attendance:
            if att_name.strip() == "":
                st.error("Please enter your **Full Name**.")
            elif not att_church:
                st.error("Please select your **Church**.")
            else:
                att_date_str = att_date.strftime("%m/%d/%Y")
                current_time_str = now_ph().strftime("%H:%M:%S")
                attendance_value = f"{att_date_str} {current_time_str}"

                payload = {
                    "action": "attendance",
                    "fullName": att_name,
                    "church": att_church,
                    "attendanceDate": attendance_value,
                }

                try:
                    res_data = send_to_sheet(payload)
                    if res_data.get("status") == "duplicate":
                        st.warning(
                            f"**{att_name}** has already checked in for **{att_date_str}**!"
                        )
                    else:
                        st.success(
                            f"Attendance recorded for **{att_name}** from **{att_church}** at **{attendance_value}**!"
                        )
                except Exception:
                    st.error(SAVE_ERROR)


def show_records():
    try:
        raw_url = st.secrets["connections"]["gsheets"]["spreadsheet"]
        csv_url = get_clean_url(raw_url)
        df_clean = pd.read_csv(csv_url)
    except Exception:
        df_clean = pd.DataFrame()

    if not df_clean.empty:
        if "Contact Number" in df_clean.columns:
            df_clean["Contact Number"] = (
                df_clean["Contact Number"]
                .astype(str)
                .str.replace(r"\.0$", "", regex=True)
                .str.replace("'", "", regex=False)
            )

        if "Row No." not in df_clean.columns:
            df_clean.insert(0, "Row No.", range(1, 1 + len(df_clean)))

        member_names = df_clean["Full Name"].tolist() if "Full Name" in df_clean.columns else []

        if member_names:
            col_sel, _ = st.columns([1, 2])
            with col_sel:
                selected_member_name = st.selectbox(
                    "Search member name:",
                    member_names,
                    index=None,
                    placeholder="Select a member..."
                )

            if selected_member_name:
                selected_row = df_clean[df_clean["Full Name"] == selected_member_name]

                if not selected_row.empty:
                    row_data = selected_row.iloc[0]

                    st.write("")
                    col_img, col_info = st.columns([1, 2], gap="small")

                    with col_img:
                        img_url = row_data.get("Profile Picture", None)
                        if pd.notna(img_url) and str(img_url).startswith("http"):
                            st.image(img_url, caption=f"{selected_member_name}", width=340)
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
        st.info("The database is currently loading or empty.")


def show_attendance_logs():
    st.subheader("Attendance Logs")
    try:
        raw_url = st.secrets["connections"]["gsheets"]["spreadsheet"]
        base_csv_url = get_clean_url(raw_url)
        attendance_csv_url = (
            base_csv_url.split("export?format=csv")[0]
            + "export?format=csv&gid=1206935683"
        )
        df_att = pd.read_csv(attendance_csv_url)
    except Exception:
        df_att = pd.DataFrame()

    if not df_att.empty:
        if "Row No." not in df_att.columns:
            df_att.insert(0, "Row No.", range(1, 1 + len(df_att)))

        new_columns = []
        date_count = 0
        for col in df_att.columns:
            if col in ["Row No.", "Full name", "Full Name", "Church", "church"]:
                new_columns.append(col)
            else:
                if date_count == 0:
                    new_columns.append("Date")
                else:
                    new_columns.append(" " * date_count)
                date_count += 1
        df_att.columns = new_columns

        col_s2, _ = st.columns([1, 2])
        with col_s2:
            search_att = st.text_input(
                "Search attendance by name:", value=""
            )

        name_col = "Full name" if "Full name" in df_att.columns else ("Full Name" if "Full Name" in df_att.columns else df_att.columns[1])
        if search_att and name_col in df_att.columns:
            df_att = df_att[
                df_att[name_col]
                .astype(str)
                .str.contains(search_att, case=False, na=False)
            ]

        st.dataframe(df_att, use_container_width=False)
        att_csv_data = df_att.to_csv(index=False).encode("utf-8")
        st.download_button(
            label="Download Attendance Logs as CSV",
            data=att_csv_data,
            file_name=f"attendance_logs_{today_ph().strftime('%m_%d_%Y')}.csv",
            mime="text/csv",
        )
    else:
        st.info("No attendance logs recorded yet.")


with tab_register:
    show_registration()

with tab_attendance:
    show_attendance()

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

            admin_tab1, admin_tab2 = st.tabs(["Database Records", "Attendance Logs"])
            with admin_tab1:
                show_records()
            with admin_tab2:
                show_attendance_logs()

    else:
        st.sidebar.error("Wrong Password")

if theme_html:
    st.markdown(theme_html, unsafe_allow_html=True)
st.markdown(
    '<div class="footer"><b>Taytay Methodist Church</b><br>See you at fellowship!</div>',
    unsafe_allow_html=True,
)
