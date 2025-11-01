from tkinter import *
from tkinter import ttk, messagebox, simpledialog
from PIL import Image, ImageTk
import requests
import mysql.connector

# -------------------------------
# Database Connection Setup
try:
    conn = mysql.connector.connect(
        host="127.0.0.1",
        user="root",
        password="223344",
        database="weather_app01"
    )
    cursor = conn.cursor()
except mysql.connector.Error as err:
    messagebox.showerror("Database Error", f"Could not connect to MySQL:\n{err}")
    exit()

# -------------------------------
# Function: Fetch and Display Weather Data
def fetch_weather():
    city = city_var.get().strip()
    if not city:
        messagebox.showwarning("Input Required", "Please select or enter a city name.")
        return

    try:
        api_key = "4b9b80d849ba67628eda919c9f01cd2b"
        url = f"https://api.openweathermap.org/data/2.5/weather?q={city}&appid={api_key}"
        response = requests.get(url)
        data = response.json()

        if data.get("cod") != 200:
            weather_label.config(text="Error")
            details_label.config(text=data.get("message", "City not found"))
            temp_label.config(text="N/A")
            hum_label.config(text="N/A")
            return

        # Extract details
        weather = data["weather"][0]["main"]
        description = data["weather"][0]["description"].capitalize()
        temperature = round(data["main"]["temp"] - 273.15, 2)
        humidity = data["main"]["humidity"]

        # Update labels
        weather_label.config(text=weather)
        details_label.config(text=description)
        temp_label.config(text=f"{temperature} °C")
        hum_label.config(text=f"{humidity} %")

        # Store record in MySQL
        cursor.execute("""
            INSERT INTO searched_cities (city_name, weather, description, temperature, humidity)
            VALUES (%s, %s, %s, %s, %s)
        """, (city, weather, description, temperature, humidity))
        conn.commit()

    except requests.exceptions.RequestException:
        messagebox.showerror("Network Error", "Unable to connect to the weather API.")
    except mysql.connector.Error as err:
        messagebox.showerror("Database Error", f"Failed to save data:\n{err}")

# -------------------------------
# Function: Save Favorite Part of the Day
def save_fav_part(fav_part):
    city = city_var.get().strip()
    comment = comment_text.get("1.0", END).strip()

    if not city:
        messagebox.showwarning("Input Required", "Please select a city first.")
        return

    note = f"{fav_part}: {comment}" if comment else fav_part

    try:
       
        cursor.execute("""
            UPDATE searched_cities
            SET user_note = %s
            WHERE id = (
                SELECT id FROM (
                    SELECT id FROM searched_cities
                    WHERE city_name = %s
                    ORDER BY id DESC
                    LIMIT 1
                ) AS recent
            )
        """, (note, city))
        conn.commit()

        messagebox.showinfo("Success", f"Your favorite part ({fav_part}) for {city} was added successfully!")
        comment_text.delete("1.0", END)
    except mysql.connector.Error as err:
        messagebox.showerror("Database Error", f"Error saving comment:\n{err}")

# -------------------------------
# View History & Favorites
def show_records(title, query, bg_color):
    try:
        cursor.execute(query)
        rows = cursor.fetchall()
        if not rows:
            messagebox.showinfo(title, f"No {title.lower()} found.")
            return

        top = Toplevel(win)
        top.title(title)
        top.geometry("600x350")
        top.config(bg=bg_color)

        Label(top, text=title, font=("Arial", 14, "bold"), bg=bg_color).pack(pady=10)
        text = Text(top, font=("Arial", 11), bg="white")
        text.pack(fill=BOTH, expand=True, padx=10, pady=10)

        for row in rows:
            text.insert(END, " | ".join(f"{val}" for val in row) + "\n\n")
        text.config(state=DISABLED)
    except mysql.connector.Error as err:
        messagebox.showerror("Database Error", f"Error retrieving {title.lower()}:\n{err}")

def view_weather_history():
    query = """
        SELECT city_name, weather, temperature, humidity, search_time
        FROM searched_cities ORDER BY id DESC LIMIT 10
    """
    show_records("Weather History", query, "#fdf5d3")

def view_favorite_parts():
    query = """
        SELECT city_name, user_note, search_time
        FROM searched_cities WHERE user_note IS NOT NULL
        ORDER BY id DESC LIMIT 10
    """
    show_records("Favorite Parts of the Day", query, "#e9f7ef")

# -------------------------------
# UI Layout
win = Tk()
win.title("Weather App")
win.geometry("650x500")
win.config(bg="#f7bdd0")

# -------------------------------
# Header
try:
    logo = Image.open("logo.png").resize((40, 40))
    logo_img = ImageTk.PhotoImage(logo)
except Exception:
    logo_img = None

header = Frame(win, bg="#fce4ec")
header.place(relx=0.5, y=35, anchor=CENTER, width=300, height=50)

if logo_img:
    Label(header, image=logo_img, bg="#fce4ec").pack(side=LEFT, padx=8)
Label(header, text="Weather App", font=("Arial", 20, "bold"), bg="#fce4ec").pack(side=LEFT)

# -------------------------------
# City Selector
city_var = StringVar()
states = [
    "Andhra Pradesh", "Arunachal Pradesh", "Assam", "Bihar", "Chhattisgarh", "Goa",
    "Gujarat", "Haryana", "Himachal Pradesh", "Jharkhand", "Karnataka", "Kerala",
    "Madhya Pradesh", "Maharashtra", "Manipur", "Meghalaya", "Mizoram", "Nagaland",
    "Odisha", "Punjab", "Rajasthan", "Sikkim", "Tamil Nadu", "Telangana", "Tripura",
    "Uttar Pradesh", "Uttarakhand", "West Bengal", "Delhi", "Puducherry"
]
city_box = ttk.Combobox(win, values=states, textvariable=city_var, font=("Arial", 11))
city_box.place(relx=0.5, y=100, anchor=CENTER, width=250, height=30)

# -------------------------------
# Hover effect
def add_hover_effect(button, normal_bg, hover_bg):
    def on_enter(e): button.config(bg=hover_bg)
    def on_leave(e): button.config(bg=normal_bg)
    button.bind("<Enter>", on_enter)
    button.bind("<Leave>", on_leave)

check_btn = Button(win, text="Check Weather", font=("Arial", 10, "bold"),
                   command=fetch_weather, bg="#fce4ec", relief="flat", bd=2)
check_btn.place(relx=0.5, y=140, anchor=CENTER, width=140, height=30)
add_hover_effect(check_btn, "#fce4ec", "#f9a8d4")

# -------------------------------
# Weather Info (tightened horizontal gap)
y_base, gap = 180, 30  # starting y position and vertical spacing
labels = ["Weather", "Details", "Temperature", "Humidity"]
vars = []

for i, text in enumerate(labels):
    # Left labels
    Label(
        win,
        text=text + ":",
        font=("Arial", 10, "bold"),
        bg="#f4bed0",
        anchor=E
    ).place(x=180, y=y_base + gap * i, width=100, height=25)

    # Right-side output (closer to label)
    lbl = Label(
        win,
        text="",
        font=("Arial", 10),
        bg="#f4bed0",
        anchor=W
    )
    lbl.place(x=290, y=y_base + gap * i, width=120, height=25)
    vars.append(lbl)

weather_label, details_label, temp_label, hum_label = vars


# -------------------------------
# Favorite Part Section 
Label(win, text="Add a short note (optional):", font=("Arial", 10, "bold"), bg="#f7bdd0").place(
    relx=0.5, y=y_base + gap * 5.0, anchor=CENTER
)
comment_text = Text(win, font=("Arial", 10), height=2, width=45)
comment_text.place(relx=0.5, y=y_base + gap * 6.0, anchor=CENTER)

# Save button with dropdown
fav_menu = Menu(win, tearoff=0)
for part in ["Morning", "Afternoon", "Evening", "Night"]:
    fav_menu.add_command(label=part, command=lambda p=part: save_fav_part(p))

save_btn = Button(win, text="Save", font=("Arial", 10, "bold"), bg="#fce4ec",
                  relief="flat", bd=2)
save_btn.place(relx=0.5, y=y_base + gap * 7.3, anchor=CENTER, width=90, height=28)
add_hover_effect(save_btn, "#fce4ec", "#f9a8d4")

def show_fav_menu(event=None):
    fav_menu.tk_popup(save_btn.winfo_rootx(), save_btn.winfo_rooty() + 30)

save_btn.bind("<Button-1>", show_fav_menu)

# -------------------------------
# History / Favorites Dropdown
def on_option_select(event):
    selected = view_option.get()
    if selected == "View Weather History":
        view_weather_history()
    elif selected == "View Favorite Parts":
        view_favorite_parts()

view_option = ttk.Combobox(win, values=["View Weather History", "View Favorite Parts"], font=("Arial", 10))
view_option.place(relx=0.5, y=y_base + gap * 8.6, anchor=CENTER, width=220, height=28)
view_option.bind("<<ComboboxSelected>>", on_option_select)

# -------------------------------
# Run
win.mainloop()
cursor.close()
conn.close()