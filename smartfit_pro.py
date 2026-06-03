import customtkinter as ctk
from tkinter import messagebox
import sqlite3
import pandas as pd
import matplotlib.pyplot as plt
from datetime import datetime, date

# ==========================================
# MODERN UI SETUP
# ==========================================
ctk.set_appearance_mode("dark")
ctk.set_default_color_theme("green")

# ==========================================
# DATABASE MANAGEMENT
# ==========================================
class DatabaseManager:
    def __init__(self, db_name="smartfit_coach.db"):
        self.db_name = db_name
        self.create_tables()

    def connect(self):
        return sqlite3.connect(self.db_name)

    def create_tables(self):
        try:
            conn = self.connect()
            cursor = conn.cursor()
            # Table for Gym & Weight History
            cursor.execute('''
                CREATE TABLE IF NOT EXISTS workouts (*77\===================u
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    date TEXT,
                    weight REAL,
                    exercise_type TEXT,
                    duration INTEGER,
                    calories REAL
                )
            ''')
            # Table for User Profile & Plan
            cursor.execute('''
                CREATE TABLE IF NOT EXISTS profile (
                    id INTEGER PRIMARY KEY,
                    gender TEXT,
                    age INTEGER,
                    height REAL,
                    weight REAL,
                    goal TEXT,
                    target_calories INTEGER,
                    bmi REAL
                )
            ''')
            # Table for Diet Tracking
            cursor.execute('''
                CREATE TABLE IF NOT EXISTS meals (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    date TEXT,
                    food_name TEXT,
                    calories INTEGER,
                    protein REAL
                )
            ''')
            conn.commit()
            conn.close()
        except Exception as e:
            print(f"Database Error: {e}")

    def save_profile(self, gender, age, height, weight, goal, target_cal, bmi):
        try:
            conn = self.connect()
            cursor = conn.cursor()
            cursor.execute("DELETE FROM profile") # Keep only 1 user profile
            cursor.execute('''
                INSERT INTO profile (id, gender, age, height, weight, goal, target_calories, bmi)
                VALUES (1, ?, ?, ?, ?, ?, ?, ?)
            ''', (gender, age, height, weight, goal, target_cal, bmi))
            conn.commit()
            conn.close()
            return True
        except Exception as e:
            print(f"Profile Save Error: {e}")
            return False

    def get_profile(self):
        conn = self.connect()
        cursor = conn.cursor()
        cursor.execute("SELECT * FROM profile WHERE id=1")
        row = cursor.fetchone()
        conn.close()
        return row
    
    def update_profile_weight_and_targets(self, new_weight, new_bmi, new_target_cal):
        """Dynamically updates the user's plan as they gain or lose weight"""
        try:
            conn = self.connect()
            cursor = conn.cursor()
            cursor.execute('''
                UPDATE profile 
                SET weight = ?, bmi = ?, target_calories = ?
                WHERE id = 1
            ''', (new_weight, new_bmi, new_target_cal))
            conn.commit()
            conn.close()
            return True
        except Exception as e:
            print(f"Update Profile Error: {e}")
            return False

    def insert_workout(self, date_str, weight, exercise_type, duration, calories):
        try:
            conn = self.connect()
            cursor = conn.cursor()
            cursor.execute('''
                INSERT INTO workouts (date, weight, exercise_type, duration, calories)
                VALUES (?, ?, ?, ?, ?)
            ''', (date_str, weight, exercise_type, duration, calories))
            conn.commit()
            conn.close()
            return True
        except Exception as e:
            return False

    def insert_meal(self, date_str, food_name, calories, protein):
        try:
            conn = self.connect()
            cursor = conn.cursor()
            cursor.execute('''
                INSERT INTO meals (date, food_name, calories, protein)
                VALUES (?, ?, ?, ?)
            ''', (date_str, food_name, calories, protein))
            conn.commit()
            conn.close()
            return True
        except Exception as e:
            return False

    def fetch_all_workouts(self):
        conn = self.connect()
        df = pd.read_sql_query("SELECT * FROM workouts", conn)
        conn.close()
        return df

    def get_todays_nutrition(self, today_date_str):
        conn = self.connect()
        cursor = conn.cursor()
        cursor.execute('''
            SELECT SUM(calories), SUM(protein) FROM meals 
            WHERE date LIKE ?
        ''', (f"{today_date_str}%",))
        result = cursor.fetchone()
        conn.close()
        return result[0] or 0, result[1] or 0.0

    def get_todays_burned_calories(self, today_date_str):
        conn = self.connect()
        cursor = conn.cursor()
        cursor.execute('''
            SELECT SUM(calories) FROM workouts 
            WHERE date LIKE ?
        ''', (f"{today_date_str}%",))
        result = cursor.fetchone()
        conn.close()
        return result[0] or 0.0

# ==========================================
# MAIN APPLICATION
# ==========================================
class SmartFitApp(ctk.CTk):
    def __init__(self):
        super().__init__()

        self.title("SmartFit: Auto-Adapting Coach")
        self.geometry("600x750")
        self.resizable(False, False)

        self.db = DatabaseManager()
        self.profile = self.db.get_profile()

        # Advanced MET values for Gym Splits
        self.met_values = {
            "Chest & Triceps": 3.5,
            "Back & Biceps": 4.0,
            "Legs & Core": 5.0,  
            "Shoulders & Arms": 3.5,
            "Full Body HIIT": 8.0,
            "Active Rest (Walking)": 3.8
        }

        # FOOD DATABASE: Per 100 grams
        self.food_db = {
            "Chicken Breast": {"cal": 165, "prot": 31.0},
            "White Rice (Cooked)": {"cal": 130, "prot": 2.7},
            "Oats (Raw)": {"cal": 389, "prot": 16.9},
            "Whole Egg": {"cal": 143, "prot": 12.6}, 
            "Banana": {"cal": 89, "prot": 1.1},
            "Broccoli": {"cal": 34, "prot": 2.8},
            "Almonds": {"cal": 579, "prot": 21.1},
            "Whey Protein": {"cal": 379, "prot": 75.0}, 
            "Paneer": {"cal": 265, "prot": 18.0},
            "Lentils / Dal": {"cal": 116, "prot": 9.0},
            "Peanut Butter": {"cal": 588, "prot": 25.0},
            "Roti / Chapati": {"cal": 297, "prot": 9.0}
        }

        # Dynamic StringVars for Auto-Updating UI
        self.var_bmi = ctk.StringVar()
        self.var_target_cal = ctk.StringVar()
        self.var_target_protein = ctk.StringVar()
        self.var_timeline = ctk.StringVar()
        self.var_burned_today = ctk.StringVar(value="Total Burned Today: 0 kcal")

        # Store absolute targets for progress bars
        self.current_target_cal = 2000
        self.current_target_prot = 100

        if self.profile is None:
            self.show_onboarding_screen()
        else:
            self.refresh_profile_data()
            self.show_dashboard_screen()

    # --- Core Engine Logic ---
    def calculate_health_metrics(self, gender, age, height, weight, goal):
        """Unified formula engine for calculating BMR, BMI, and TDEE"""
        bmi = round(weight / ((height/100) ** 2), 1)

        # Mifflin-St Jeor Equation
        if gender == "Male":
            bmr = (10 * weight) + (6.25 * height) - (5 * age) + 5
        else:
            bmr = (10 * weight) + (6.25 * height) - (5 * age) - 161

        # Use Sedentary Baseline (1.2). Active calories are added dynamically by the user later!
        tdee_base = bmr * 1.2   #  total daily energy expenditure

        if goal == "Lose Fat":
            target_cal = int(tdee_base - 500)
        elif goal == "Build Muscle":
            target_cal = int(tdee_base + 400) # Caloric surplus
        else:
            target_cal = int(tdee_base)
            
        return bmi, target_cal

    def estimate_timeline(self, weight, height, bmi):
        """Calculates achievable timeline to reach healthy BMI"""
        target_weight_low = 18.5 * ((height/100)**2)
        target_weight_high = 24.9 * ((height/100)**2)
        
        if bmi < 18.5:
            diff = target_weight_low - weight
            weeks = diff / 0.5 # Assume 0.5kg safe gain per week
            return f"Underweight. Estimated {round(weeks)} weeks to gain {round(diff,1)}kg for a healthy BMI."
        elif bmi > 24.9:
            diff = weight - target_weight_high
            weeks = diff / 0.5 # Assume 0.5kg safe loss per week
            return f"Overweight. Estimated {round(weeks)} weeks to lose {round(diff,1)}kg for a healthy BMI."
        else:
            return "Healthy BMI! Goal is to build muscle / maintain."

    def refresh_profile_data(self):
        """Fetches DB and updates all dynamic variables on the UI"""
        self.profile = self.db.get_profile()
        _, gender, age, height, weight, goal, target_cal, bmi = self.profile
        
        target_protein = round(weight * 2.0) # Standard 2.0g per kg of bodyweight
        timeline = self.estimate_timeline(weight, height, bmi)

        self.current_target_cal = target_cal
        self.current_target_prot = target_protein

        self.var_bmi.set(f"Current BMI: {bmi}")
        self.var_target_cal.set(f"{target_cal} kcal")
        self.var_target_protein.set(f"{target_protein}g")
        self.var_timeline.set(timeline)
        
        if hasattr(self, 'cal_progressbar'):
            self.update_diet_progress()
            self.update_activity_progress()

    def update_diet_progress(self):
        """Updates the Energy Balance and visual progress bars based on today's logged food & workouts"""
        today_str = date.today().strftime("%Y-%m-%d")
        cal_consumed, prot_consumed = self.db.get_todays_nutrition(today_str)
        cal_burned = self.db.get_todays_burned_calories(today_str)
        goal = self.profile[5]
        
        # ENERGY BALANCE EQUATION: Base Target + Burned - Eaten
        adjusted_target_cal = self.current_target_cal + cal_burned
        remaining_cal = adjusted_target_cal - cal_consumed
        
        # Update Balance Dashboard labels
        self.balance_lbl.configure(text=f"Base: {self.current_target_cal} kcal  |  Burned: {int(cal_burned)} kcal  |  Eaten: {int(cal_consumed)} kcal")
        self.remaining_lbl.configure(text=f"Remaining to Eat: {int(remaining_cal)} kcal")

        # Smart Path Warnings based on the Goal
        if remaining_cal > 0:
            if goal == "Build Muscle":
                advice = f"You are in a deficit! Eat {int(remaining_cal)} more kcal to hit your muscle gain surplus."
                color = "#F59E0B" # Orange warning
            else:
                advice = f"On track! You can still eat {int(remaining_cal)} kcal today."
                color = "#10B981" # Green
        else:
            if goal == "Lose Fat":
                advice = f"Over limit by {abs(int(remaining_cal))} kcal! Try going for a walk to burn it off."
                color = "#EF4444" # Red warning
            else:
                advice = "Target hit! Great job fueling your body."
                color = "#10B981"
        self.advice_lbl.configure(text=advice, text_color=color)

        # Calculate Fractions for Progress Bar (0.0 to 1.0)
        cal_frac = min(cal_consumed / adjusted_target_cal, 1.0) if adjusted_target_cal > 0 else 0
        prot_frac = min(prot_consumed / self.current_target_prot, 1.0) if self.current_target_prot > 0 else 0

        # Update Text Labels & Bars
        self.cal_progress_lbl.configure(text=f"Calories: {int(cal_consumed)} / {int(adjusted_target_cal)} kcal")
        self.prot_progress_lbl.configure(text=f"Protein: {round(prot_consumed, 1)} / {self.current_target_prot} g")
        self.cal_progressbar.set(cal_frac)
        self.prot_progressbar.set(prot_frac)

    def update_activity_progress(self):
        """Updates the total burned calories text dynamically"""
        today_str = date.today().strftime("%Y-%m-%d")
        total_burned = self.db.get_todays_burned_calories(today_str)
        self.var_burned_today.set(f"Total Burned Today: {round(total_burned, 1)} kcal")

    # ---------------------------------------------------------
    # SCREEN 1: ONBOARDING
    # ---------------------------------------------------------
    def show_onboarding_screen(self):
        self.onboard_frame = ctk.CTkFrame(self, corner_radius=20)
        self.onboard_frame.pack(pady=40, padx=40, fill="both", expand=True)

        ctk.CTkLabel(self.onboard_frame, text="SmartFit Initialization", font=ctk.CTkFont(size=26, weight="bold")).pack(pady=(20, 10))

        self.gender_var = ctk.StringVar(value="Male")
        gender_frame = ctk.CTkFrame(self.onboard_frame, fg_color="transparent")
        gender_frame.pack(pady=5)
        ctk.CTkRadioButton(gender_frame, text="Male", variable=self.gender_var, value="Male").pack(side="left", padx=10)
        ctk.CTkRadioButton(gender_frame, text="Female", variable=self.gender_var, value="Female").pack(side="left", padx=10)

        self.age_entry = ctk.CTkEntry(self.onboard_frame, placeholder_text="Age (years)", width=250)
        self.age_entry.pack(pady=10)
        self.height_entry = ctk.CTkEntry(self.onboard_frame, placeholder_text="Height (cm)", width=250)
        self.height_entry.pack(pady=10)
        self.weight_entry = ctk.CTkEntry(self.onboard_frame, placeholder_text="Current Weight (kg)", width=250)
        self.weight_entry.pack(pady=10)

        self.goal_var = ctk.StringVar(value="Lose Fat")
        ctk.CTkOptionMenu(self.onboard_frame, values=["Lose Fat", "Maintain Weight", "Build Muscle"], variable=self.goal_var, width=250).pack(pady=10)

        ctk.CTkButton(self.onboard_frame, text="Generate Smart Plan", command=self.generate_plan, width=250, height=45, font=ctk.CTkFont(weight="bold")).pack(pady=30)

    def generate_plan(self):
        try:
            age = int(self.age_entry.get())
            height = float(self.height_entry.get())
            weight = float(self.weight_entry.get())
            gender = self.gender_var.get()
            goal = self.goal_var.get()

            bmi, target_cal = self.calculate_health_metrics(gender, age, height, weight, goal)
            timeline = self.estimate_timeline(weight, height, bmi)

            self.db.save_profile(gender, age, height, weight, goal, target_cal, bmi)
            
            messagebox.showinfo("Plan Generated!", f"Your plan is ready.\n\n{timeline}")
            
            self.refresh_profile_data()
            self.onboard_frame.destroy()
            self.show_dashboard_screen()

        except ValueError:
            messagebox.showerror("Input Error", "Please enter valid numerical data.")

    # ---------------------------------------------------------
    # SCREEN 2: MAIN DASHBOARD TABS
    # ---------------------------------------------------------
    def show_dashboard_screen(self):
        self.tabview = ctk.CTkTabview(self, width=540, height=650, corner_radius=15)
        self.tabview.pack(pady=20, padx=20)

        self.tabview.add("My Coach Plan")
        self.tabview.add("Log Diet")
        self.tabview.add("Log Activity")
        self.tabview.add("Analytics")

        self.build_plan_tab()
        self.build_diet_tab()
        self.build_gym_tab()
        self.build_analytics_tab()

    def build_plan_tab(self):
        tab = self.tabview.tab("My Coach Plan")
        goal = self.profile[5]
        
        # Dynamic Headers
        ctk.CTkLabel(tab, textvariable=self.var_bmi, font=ctk.CTkFont(size=22, weight="bold"), text_color="#10B981").pack(pady=(20, 5))
        ctk.CTkLabel(tab, textvariable=self.var_timeline, text_color="#F59E0B", wraplength=450).pack(pady=(0, 20))
        
        # Macro Target Cards
        macro_frame = ctk.CTkFrame(tab, fg_color="transparent")
        macro_frame.pack(fill="x", padx=20)
        
        cal_card = ctk.CTkFrame(macro_frame, fg_color="#1E293B", corner_radius=10)
        cal_card.pack(side="left", expand=True, fill="both", padx=5)
        ctk.CTkLabel(cal_card, text="Base Sedentary Calories").pack(pady=(10, 0))
        ctk.CTkLabel(cal_card, textvariable=self.var_target_cal, font=ctk.CTkFont(size=20, weight="bold"), text_color="#3B82F6").pack(pady=(0, 10))

        prot_card = ctk.CTkFrame(macro_frame, fg_color="#1E293B", corner_radius=10)
        prot_card.pack(side="right", expand=True, fill="both", padx=5)
        ctk.CTkLabel(prot_card, text="Target Protein").pack(pady=(10, 0))
        ctk.CTkLabel(prot_card, textvariable=self.var_target_protein, font=ctk.CTkFont(size=20, weight="bold"), text_color="#EC4899").pack(pady=(0, 10))

        if goal == "Build Muscle":
            plan = "DAY 1: Chest & Triceps (Hypertrophy)\nDAY 2: Back & Biceps (Heavy Pull)\nDAY 3: Rest\nDAY 4: Legs & Core\nDAY 5: Shoulders & Arms\nDAY 6: Full Body\nDAY 7: Rest"
        elif goal == "Lose Fat":
            plan = "DAY 1: Full Body HIIT\nDAY 2: Active Rest (Walking)\nDAY 3: Legs & Core\nDAY 4: Chest & Back (Supersets)\nDAY 5: Active Rest\nDAY 6: Shoulders & Arms\nDAY 7: Rest"
        else:
            plan = "DAY 1: Push (Chest/Shoulders/Tris)\nDAY 2: Pull (Back/Biceps)\nDAY 3: Legs & Core\nDAY 4: Rest\nDAY 5: Full Body\nDAY 6: Active Rest\nDAY 7: Rest"

        plan_frame = ctk.CTkFrame(tab, fg_color="#121212", corner_radius=10)
        plan_frame.pack(fill="both", expand=True, padx=20, pady=20)
        ctk.CTkLabel(plan_frame, text=f"Gym Split (Auto-adapts to {goal})", font=ctk.CTkFont(weight="bold")).pack(pady=10)
        ctk.CTkLabel(plan_frame, text=plan, justify="left", font=ctk.CTkFont(size=14)).pack(pady=5, padx=10)

    def build_diet_tab(self):
        tab = self.tabview.tab("Log Diet")

        # --- ENERGY BALANCE DASHBOARD ---
        self.energy_frame = ctk.CTkFrame(tab, fg_color="#1E293B", corner_radius=10)
        self.energy_frame.pack(fill="x", padx=10, pady=(10, 5))

        ctk.CTkLabel(self.energy_frame, text="Energy Balance Status", font=ctk.CTkFont(weight="bold")).pack(pady=(10, 0))
        
        self.balance_lbl = ctk.CTkLabel(self.energy_frame, text="Base: 0 | Burned: 0 | Eaten: 0", font=ctk.CTkFont(size=14))
        self.balance_lbl.pack(pady=(5, 5))

        self.remaining_lbl = ctk.CTkLabel(self.energy_frame, text="Remaining to Eat: 0 kcal", font=ctk.CTkFont(size=22, weight="bold"), text_color="#3B82F6")
        self.remaining_lbl.pack(pady=5)

        self.advice_lbl = ctk.CTkLabel(self.energy_frame, text="Status: ...", font=ctk.CTkFont(size=14))
        self.advice_lbl.pack(pady=(0, 10))

        # --- PROGRESS BARS ---
        self.cal_progress_lbl = ctk.CTkLabel(tab, text="Calories: 0 / 0 kcal", font=ctk.CTkFont(weight="bold"), text_color="#3B82F6")
        self.cal_progress_lbl.pack(pady=(5, 0))
        self.cal_progressbar = ctk.CTkProgressBar(tab, width=300, height=10, progress_color="#3B82F6")
        self.cal_progressbar.pack(pady=(5, 5))
        self.cal_progressbar.set(0) # Starts at 0%

        self.prot_progress_lbl = ctk.CTkLabel(tab, text="Protein: 0 / 0 g", font=ctk.CTkFont(weight="bold"), text_color="#EC4899")
        self.prot_progress_lbl.pack(pady=(5, 0))
        self.prot_progressbar = ctk.CTkProgressBar(tab, width=300, height=10, progress_color="#EC4899")
        self.prot_progressbar.pack(pady=(5, 10))
        self.prot_progressbar.set(0) # Starts at 0%

        # --- AUTO LOGGING INPUTS ---
        ctk.CTkLabel(tab, text="Select Food (from Database):").pack()
        self.diet_food = ctk.StringVar(value="Chicken Breast")
        ctk.CTkComboBox(tab, values=list(self.food_db.keys()), variable=self.diet_food, width=300).pack(pady=(0, 10))

        ctk.CTkLabel(tab, text="Total Weight Consumed (in grams):").pack()
        self.diet_qty = ctk.StringVar()
        ctk.CTkEntry(tab, textvariable=self.diet_qty, placeholder_text="e.g. 100", width=300).pack(pady=(0, 10))

        ctk.CTkButton(tab, text="Auto-Calculate & Log Meal", command=self.save_meal, width=300, height=40, fg_color="#EC4899", hover_color="#BE185D", font=ctk.CTkFont(weight="bold")).pack(pady=10)

        # Initialize the progress bars on startup
        self.update_diet_progress()

    def save_meal(self):
        try:
            food = self.diet_food.get()
            qty = float(self.diet_qty.get())

            if qty <= 0: raise ValueError

            # Auto-calculate based on internal database (per 100g multiplier)
            cals = int((qty / 100) * self.food_db[food]['cal'])
            protein = round((qty / 100) * self.food_db[food]['prot'], 1)

            date_today = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
            if self.db.insert_meal(date_today, food, cals, protein):
                self.diet_qty.set("")
                self.update_diet_progress()
                messagebox.showinfo("Meal Logged", f"Added {qty}g of {food}.\n\nAutomatically calculated:\nCalories: +{cals} kcal\nProtein: +{protein}g")
        except ValueError:
            messagebox.showwarning("Input Error", "Please provide a valid numeric weight in grams.")
        except KeyError:
            messagebox.showerror("Database Error", "Food item not found in the database.")

    def build_gym_tab(self):
        tab = self.tabview.tab("Log Activity")

        ctk.CTkLabel(tab, text="Daily Activity Log", font=ctk.CTkFont(size=22, weight="bold")).pack(pady=(10, 5))
        
        # --- TOTAL BURNED TODAY (Gym + Steps) ---
        ctk.CTkLabel(tab, textvariable=self.var_burned_today, font=ctk.CTkFont(size=18, weight="bold"), text_color="#F59E0B").pack(pady=(0, 15))

        # --- WEIGHT UPDATER ---
        weight_frame = ctk.CTkFrame(tab, fg_color="transparent")
        weight_frame.pack(fill="x", padx=20, pady=5)
        self.track_weight = ctk.StringVar(value=str(self.profile[4]))
        ctk.CTkLabel(weight_frame, text="Current Weight (kg):", font=ctk.CTkFont(weight="bold")).pack(side="left")
        ctk.CTkEntry(weight_frame, textvariable=self.track_weight, width=120).pack(side="right")

        # --- SECTION 1: GYM SESSION ---
        gym_frame = ctk.CTkFrame(tab, fg_color="#121212", corner_radius=10)
        gym_frame.pack(fill="x", padx=20, pady=10)
        
        ctk.CTkLabel(gym_frame, text="1. Log Gym Session", font=ctk.CTkFont(weight="bold"), text_color="#3B82F6").pack(pady=5)
        self.track_exercise = ctk.StringVar(value="Chest & Triceps")
        ctk.CTkOptionMenu(gym_frame, values=list(self.met_values.keys()), variable=self.track_exercise, width=250).pack(pady=5)
        
        self.track_duration = ctk.StringVar()
        ctk.CTkEntry(gym_frame, textvariable=self.track_duration, placeholder_text="Duration (mins)", width=250).pack(pady=5)
        
        ctk.CTkButton(gym_frame, text="Log Gym", command=self.save_gym_log, width=250, fg_color="#3B82F6", hover_color="#2563EB").pack(pady=10)

        # --- SECTION 2: DAILY WALKING / STEPS ---
        step_frame = ctk.CTkFrame(tab, fg_color="#121212", corner_radius=10)
        step_frame.pack(fill="x", padx=20, pady=10)
        
        ctk.CTkLabel(step_frame, text="2. Log Daily Walking", font=ctk.CTkFont(weight="bold"), text_color="#10B981").pack(pady=5)
        
        self.track_steps = ctk.StringVar()
        ctk.CTkEntry(step_frame, textvariable=self.track_steps, placeholder_text="Total Steps Walked (e.g., 8000)", width=250).pack(pady=5)
        
        ctk.CTkButton(step_frame, text="Log Steps", command=self.save_steps_log, width=250, fg_color="#10B981", hover_color="#059669").pack(pady=10)

        # Initialize the burned text
        self.update_activity_progress()

    def update_weight_if_changed(self):
        new_weight = float(self.track_weight.get())
        _, gender, age, height, old_weight, goal, _, _ = self.profile
        if new_weight != old_weight:
            new_bmi, new_target = self.calculate_health_metrics(gender, age, height, new_weight, goal)
            self.db.update_profile_weight_and_targets(new_weight, new_bmi, new_target)
            self.refresh_profile_data() 
            messagebox.showinfo("Body Re-Calibrated", f"Weight update detected!\nYour daily calorie target has adjusted to {new_target} kcal based on your new weight.")
        return new_weight

    def save_gym_log(self):
        try:
            new_weight = self.update_weight_if_changed()
            duration = int(self.track_duration.get())
            exercise = self.track_exercise.get()
            
            # Calculate gym burn
            met = self.met_values.get(exercise, 4.0)
            calories_burned = round(duration * (met * new_weight * 3.5) / 200, 2)
            
            date_today = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

            if self.db.insert_workout(date_today, new_weight, exercise, duration, calories_burned):
                messagebox.showinfo("Gym Logged", f"You burned ~{calories_burned} kcal hitting {exercise}.")
                self.track_duration.set("")
                self.update_activity_progress() # Update the total burned UI
                self.update_diet_progress() # Update diet tab remaining calories
        except ValueError:
            messagebox.showwarning("Input Error", "Please enter a valid numerical duration.")

    def save_steps_log(self):
        try:
            new_weight = self.update_weight_if_changed()
            steps = int(self.track_steps.get())
            
            if steps <= 0: raise ValueError
            
            # Step Calorie Formula: Steps * Weight(kg) * 0.0005
            calories_burned = round(steps * new_weight * 0.0005, 2)
            
            date_today = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
            
            # Log as a specialized workout
            if self.db.insert_workout(date_today, new_weight, "Daily Steps", 0, calories_burned):
                messagebox.showinfo("Steps Logged", f"Great job hitting {steps} steps!\nYou burned ~{calories_burned} kcal walking today.")
                self.track_steps.set("")
                self.update_activity_progress() # Update the total burned UI
                self.update_diet_progress() # Update diet tab remaining calories
        except ValueError:
            messagebox.showwarning("Input Error", "Please enter a valid number of steps.")

    def build_analytics_tab(self):
        tab = self.tabview.tab("Analytics")
        ctk.CTkLabel(tab, text="Progress Analytics", font=ctk.CTkFont(size=22, weight="bold")).pack(pady=40)
        ctk.CTkButton(tab, text="View Body Transformation", command=self.show_graphs, width=250, height=50, fg_color="#3B82F6", hover_color="#2563EB", font=ctk.CTkFont(weight="bold")).pack(pady=20)

    def show_graphs(self):
        df = self.db.fetch_all_workouts()
        if df.empty:
            messagebox.showinfo("No Data", "Log some gym sessions to see progress!")
            return

        df['date'] = pd.to_datetime(df['date']).dt.date
        plt.style.use('dark_background')
        fig, ax1 = plt.subplots(figsize=(8, 5))
        fig.patch.set_facecolor('#0A0A0A')

        weight_trend = df.groupby('date')['weight'].mean()
        ax1.plot(weight_trend.index, weight_trend.values, marker='o', color='#10B981', linewidth=2)
        ax1.set_title('Body Transformation Timeline', color='white')
        ax1.set_ylabel('Weight (kg)')
        ax1.grid(color='#262626', linestyle='--')
        
        plt.tight_layout()
        plt.show()

if __name__ == "__main__":
    app = SmartFitApp()
    app.mainloop()